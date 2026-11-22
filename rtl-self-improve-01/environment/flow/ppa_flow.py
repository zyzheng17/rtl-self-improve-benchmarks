#!/usr/bin/env python3
"""Pilot PPA flow: Yosys (synth + ABC, Nangate45) -> OpenSTA (delay, power).

Usage: ppa_flow.py <rtl.v> [<rtl2.v> ...] --top TOP --out DIR [--clk-ps 1000] [--abc-d]
Prints one JSON line: {top, area, delay_ns, power_uw, n_cells, seq, ok, err}
"""
import argparse
import json
import os
import re
import subprocess
import sys

YOSYS = os.environ.get("YOSYS", "yosys")
STA = os.environ.get("STA", "sta")
LIB = os.environ.get("LIB", "/opt/eda/lib/nangate45/Nangate45_typ.lib")
CLK_NAMES = ("clk", "clock", "CLK", "i_clk", "clk_i")


def run(cmd, cwd, timeout, log):
    with open(log, "w") as f:
        p = subprocess.run(cmd, cwd=cwd, stdout=f, stderr=subprocess.STDOUT, timeout=timeout)
    return p.returncode, open(log, errors="ignore").read()


def synth(rtls, top, out, clk_ps, abc_d, timeout):
    reads = "\n".join(f"read_verilog -sv {os.path.abspath(r)}" for r in rtls)
    abc = f"abc -D {clk_ps} -liberty {LIB}" if abc_d else f"abc -liberty {LIB}"
    hier = (f"hierarchy -check -auto-top\nsynth -flatten -auto-top" if top == "auto"
            else f"hierarchy -check -top {top}\nsynth -flatten -top {top}")
    ys = f"""{reads}
{hier}
dfflibmap -liberty {LIB}
{abc}
opt_clean -purge
setundef -zero
hilomap -hicell LOGIC1_X1 Z -locell LOGIC0_X1 Z
splitnets -ports
opt_clean
tee -o {out}/stat.txt stat -liberty {LIB}
write_verilog -noattr -noexpr {out}/netlist.v
"""
    open(f"{out}/synth.ys", "w").write(ys)
    rc, log = run([YOSYS, "-q", "-s", f"{out}/synth.ys"], out, timeout, f"{out}/yosys.log")
    if rc != 0:
        tail = [l for l in log.splitlines() if "ERROR" in l][:2]
        raise RuntimeError("yosys: " + (" | ".join(tail) or log[-300:]))
    st = open(f"{out}/stat.txt").read()
    if top == "auto":
        top = re.search(r"^module\s+\\?(\S+?)\s*\(", open(f"{out}/netlist.v").read(), re.M).group(1)
    area = float(re.findall(r"Chip area for (?:top )?module.*?:\s*([0-9.]+)", st)[-1])
    cells = re.findall(r"Number of cells:?\s+(\d+)", st)
    if not cells:
        cells = re.findall(r"^\s+(\d+)\s+[0-9.]+\s+cells\s*$", st, re.M)
    n_cells = int(cells[-1]) if cells else -1
    seq = bool(re.search(r"\b(DFF|SDFF|DLH|DLL)\w*_X\d", st))
    return area, n_cells, seq, top


def clock_port(netlist, top):
    txt = open(netlist).read()
    m = re.search(rf"module\s+\\?{re.escape(top)}\b(.*?)\);", txt, re.S)
    ports = re.findall(r"[\w\\$\[\]]+", m.group(1)) if m else []
    for c in CLK_NAMES:
        if c in ports:
            return c
    return None


def sta(out, top, clk_ps, seq, timeout):
    net = f"{out}/netlist.v"
    clk = clock_port(net, top) if seq else None
    period = clk_ps / 1000.0
    if clk:
        cons = f"""create_clock -name clk -period {period} [get_ports {clk}]
set_input_delay 0 -clock clk [delete_from_list [all_inputs] [get_ports {clk}]]
set_output_delay 0 -clock clk [all_outputs]"""
    else:
        cons = f"""create_clock -name vclk -period {period}
set_input_delay 0 -clock vclk [all_inputs]
set_output_delay 0 -clock vclk [all_outputs]"""
    tcl = f"""read_liberty {LIB}
read_verilog {net}
link_design {top}
{cons}
set_load 0.002 [all_outputs]
set_power_activity -global -activity 0.1
set ps [lindex [find_timing_paths -path_delay max -group_path_count 1 -sort_by_slack] 0]
if {{$ps eq ""}} {{ puts "SLACK NA" }} else {{ puts "SLACK [get_property $ps slack]" }}
set ws [sta::worst_slack -max]
puts "WS $ws"
report_power -digits 6
exit
"""
    open(f"{out}/sta.tcl", "w").write(tcl)
    rc, log = run([STA, "-no_splash", "-exit", f"{out}/sta.tcl"], out, timeout, f"{out}/sta.log")
    m = re.search(r"^WS\s+(\S+)", log, re.M)
    if not m:
        raise RuntimeError("sta: " + log[-300:])
    ws = float(m.group(1))
    # sta reports time in ns for Nangate45 (lib time_unit = 1ns)
    delay = period - ws
    pm = re.search(r"^Total\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)", log, re.M)
    power_w = float(pm.group(4)) if pm else float("nan")
    return delay, power_w * 1e6, bool(clk)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rtl", nargs="+")
    ap.add_argument("--top", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--clk-ps", type=int, default=1000)
    ap.add_argument("--abc-d", action="store_true", help="pass -D clk_ps to ABC (delay-constrained mapping)")
    ap.add_argument("--timeout", type=int, default=600)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    res = {"top": a.top, "ok": False}
    try:
        area, n_cells, seq, top = synth(a.rtl, a.top, a.out, a.clk_ps, a.abc_d, a.timeout)
        res.update(top=top, area=area, n_cells=n_cells, seq=seq)
        delay, power_uw, clocked = sta(a.out, top, a.clk_ps, seq, a.timeout)
        res.update(delay_ns=round(delay, 4), power_uw=round(power_uw, 3), clocked=clocked, ok=True)
    except Exception as e:  # noqa: BLE001 - pilot: record and continue
        res["err"] = str(e)[:400]
    print(json.dumps(res))
    sys.exit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
