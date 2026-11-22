#!/usr/bin/env python3
"""Random co-simulation of two RTL versions with Icarus Verilog.

Generates a testbench that drives both designs with the same constrained-random inputs
(reset asserted for the first 2 cycles, then re-asserted with probability --reset-prob per
cycle) and compares every output after each rising edge (sequential) or after each input
change (combinational). Port list is taken from Yosys' JSON dump of the gold design.

Usage: cosim.py --gold g.v [...] --gold-top T --gate r.v [...] --gate-top T --out DIR
                [--cycles 100000] [--seed 1] [--reset NAME --reset-active 0|1] [--clock NAME]
Prints one JSON line: {status: pass|mismatch|error, cycles, first_mismatch, msg}
"""
import argparse
import json
import os
import random
import re
import subprocess

YOSYS = os.environ.get("YOSYS", "yosys")
IVERILOG = os.environ.get("IVERILOG", "iverilog")
VVP = os.environ.get("VVP", "vvp")


def flatten(files, top, newname, out):
    """Elaborate, flatten and rename the top so gold and gate can coexist in one simulation.
    Returns (flat_verilog_path, ports)."""
    t = "-auto-top" if top == "auto" else f"-top {top}"
    reads = "; ".join(f"read_verilog -sv {os.path.abspath(f)}" for f in files)
    js, vf = f"{out}/{newname}.json", f"{out}/{newname}.v"
    p = subprocess.run([YOSYS, "-q", "-p", f"{reads}; hierarchy -check {t}; proc; flatten; opt_clean; "
                        f"rename -top {newname}; write_json {js}; write_verilog -noattr {vf}"],
                       capture_output=True, text=True, timeout=300)
    if p.returncode != 0:
        raise RuntimeError("yosys: " + (p.stderr or p.stdout)[-300:])
    mod = json.load(open(js))["modules"][newname]
    ports = [(n, d["direction"], len(d["bits"])) for n, d in mod["ports"].items()]
    return vf, ports


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold", nargs="+", required=True)
    ap.add_argument("--gold-top", default="auto")
    ap.add_argument("--gate", nargs="+", required=True)
    ap.add_argument("--gate-top", default="auto")
    ap.add_argument("--out", required=True)
    ap.add_argument("--cycles", type=int, default=100000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--clock")
    ap.add_argument("--reset")
    ap.add_argument("--reset-active", type=int, default=1)
    ap.add_argument("--reset-prob", type=float, default=0.002)
    ap.add_argument("--timeout", type=int, default=900)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    res = {"status": "error"}
    try:
        gv, gports = flatten(a.gold, a.gold_top, "gold_top", a.out)
        tv, tports = flatten(a.gate, a.gate_top, "gate_top", a.out)
        if sorted(gports) != sorted(tports):
            print(json.dumps({"status": "error", "msg": "port mismatch"}))
            return
        clk = a.clock if a.clock else next((n for n, d, w in gports if d == "input" and w == 1 and
                                            re.fullmatch(r"(i_)?cl(oc)?k(_i)?", n, re.I)), None)
        ins = [(n, w) for n, d, w in gports if d == "input" and n != clk]
        outs = [(n, w) for n, d, w in gports if d == "output"]
        rnd = random.Random(a.seed)
        L = ["`timescale 1ns/1ps", "module cosim_tb;"]
        for n, w in ins + ([(clk, 1)] if clk else []):
            L.append(f"  reg [{w-1}:0] {n};")
        for n, w in outs:
            L += [f"  wire [{w-1}:0] g_{n};", f"  wire [{w-1}:0] t_{n};"]
        conn = lambda pre: ", ".join([f".{n}({n})" for n, _ in ins] + ([f".{clk}({clk})"] if clk else []) +
                                     [f".{n}({pre}{n})" for n, _ in outs])
        L.append(f"  gold_top u_gold({conn('g_')});")
        L.append(f"  gate_top u_gate({conn('t_')});")
        L += ["  integer cyc, seed, errs;", "  initial begin", f"    seed = {rnd.randrange(1, 2**31)}; errs = 0;"]
        if clk:
            L.append(f"    {clk} = 0;")
        rst = a.reset
        act = a.reset_active
        for n, w in ins:
            L.append(f"    {n} = {act if n == rst else 0};")
        L.append(f"    for (cyc = 0; cyc < {a.cycles}; cyc = cyc + 1) begin")
        for n, w in ins:
            if n == rst:
                L.append(f"      if (cyc < 2) {n} = {act}; else {n} = (($urandom(seed) % 100000) < "
                         f"{int(a.reset_prob * 100000)}) ? {act} : {1 - act};")
            else:
                # mix uniform random with corner values (all-0 / all-1 / small)
                L.append(f"      case ($urandom(seed) % 8) 0: {n} = 0; 1: {n} = {{{w}{{1'b1}}}}; "
                         f"2: {n} = $urandom(seed) % 4; default: {n} = {{" +
                         ",".join(["$urandom(seed)"] * ((w + 31) // 32)) + f"}}; endcase")
        if clk:
            L += [f"      #1 {clk} = 1;", "      #1;"]
        else:
            L.append("      #1;")
        start = 2 if (clk and rst) else 0
        for n, w in outs:
            # compare only where the original's output is fully defined (no X/Z): same rule as
            # `miter -ignore_gold_x` in the equivalence check
            L.append(f"      if (cyc >= {start} && ((^g_{n}) !== 1'bx) && g_{n} !== t_{n}) begin errs = errs + 1; "
                     f"if (errs == 1) $display(\"MISMATCH cyc=%0d port={n} gold=%h gate=%h\", cyc, g_{n}, t_{n}); end")
        if clk:
            L.append(f"      #1 {clk} = 0;")
        L += ["    end", "    $display(\"DONE errs=%0d\", errs);", "    $finish;", "  end", "endmodule"]
        tb = f"{a.out}/cosim_tb.v"
        open(tb, "w").write("\n".join(L) + "\n")
        exe = f"{a.out}/cosim.vvp"
        p = subprocess.run([IVERILOG, "-g2012", "-o", exe, tb, gv, tv],
                           capture_output=True, text=True, timeout=300)
        if p.returncode != 0:
            print(json.dumps({"status": "error", "msg": "iverilog: " + p.stderr[-300:]}))
            return
        p = subprocess.run([VVP, "-n", exe], capture_output=True, text=True, timeout=a.timeout)
        m = re.search(r"DONE errs=(\d+)", p.stdout)
        mm = re.search(r"MISMATCH .*", p.stdout)
        if not m:
            res = {"status": "error", "msg": "vvp: " + (p.stdout + p.stderr)[-300:]}
        else:
            res = {"status": "pass" if m.group(1) == "0" else "mismatch", "cycles": a.cycles,
                   "errors": int(m.group(1)), "first_mismatch": mm.group(0) if mm else None}
    except subprocess.TimeoutExpired:
        res = {"status": "timeout"}
    except Exception as e:  # noqa: BLE001
        res = {"status": "error", "msg": str(e)[:300]}
    print(json.dumps(res))


if __name__ == "__main__":
    main()
