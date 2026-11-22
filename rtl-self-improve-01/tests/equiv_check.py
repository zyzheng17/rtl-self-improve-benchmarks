#!/usr/bin/env python3
"""Equivalence check of two RTL versions with Yosys built-in SAT (no external SMT solver).

Combinational designs: miter + `sat -prove-asserts` -> complete proof.
Sequential designs:    miter + bounded model check from reset:
    all registers start at 0, reset port asserted in cycle 1, outputs compared
    from cycle 2 to --seq-depth. Result is "bounded" (no mismatch within depth)
    or "counterexample". If no reset port is found, induction is attempted.

Usage: equiv_check.py --gold g.v [...] --gold-top T --gate r.v [...] --gate-top T2 --out DIR
Prints one JSON line: {status: proven|bounded|counterexample|error|timeout, kind, reset, secs}
"""
import argparse
import json
import os
import re
import subprocess
import time

YOSYS = os.environ.get("YOSYS", "yosys")
RESETS = {"reset": 1, "rst": 1, "areset": 1, "srst": 1, "rst_i": 1, "reset_i": 1, "clear": 1, "clr": 1, "sclr": 1,
          "rst_n": 0, "reset_n": 0, "rstn": 0, "resetn": 0, "arst_n": 0, "nrst": 0, "clr_n": 0}


def prep(files, top, name):
    reads = "\n".join(f"read_verilog -sv {os.path.abspath(f)}" for f in files)
    t = "-auto-top" if top == "auto" else f"-top {top}"
    return f"""design -reset
{reads}
hierarchy -check {t}
proc; flatten; memory -nomap; memory_map; opt_clean
rename -top {name}
async2sync
dffunmap
design -stash {name}
"""


def ports(files, top):
    """Return input port names of top (best-effort regex over the source)."""
    src = "\n".join(open(f, errors="ignore").read() for f in files)
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    src = re.sub(r"//[^\n]*", "", src)
    mods = re.findall(r"\bmodule\s+(\w+)(.*?)\bendmodule", src, re.S)
    body = next((b for n, b in mods if n == top), mods[0][1] if mods else "")
    body = re.sub(r"\[[^\]]*\]", " ", body)
    names, on = set(), False
    for tok in re.findall(r"\w+|[;)]", body):
        if tok == "input":
            on = True
        elif tok in ("output", "inout", ";", ")"):
            on = False
        elif on and tok not in ("wire", "reg", "logic", "signed", "unsigned"):
            names.add(tok)
    return names


def run_ys(script, path, timeout):
    open(path, "w").write(script)
    p = subprocess.run([YOSYS, "-s", path], capture_output=True, text=True, timeout=timeout)
    log = p.stdout + p.stderr
    open(path[:-3] + ".log", "w").write(log)
    return p.returncode, log


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold", nargs="+", required=True)
    ap.add_argument("--gold-top", default="auto")
    ap.add_argument("--gate", nargs="+", required=True)
    ap.add_argument("--gate-top", default="auto")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seq-depth", type=int, default=20)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--reset-mode", choices=("free", "init"), default="free",
                    help="free: reset is an unconstrained input after cycle 1; init: reset only in cycle 1")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    head = prep(a.gold, a.gold_top, "gold") + prep(a.gate, a.gate_top, "gate") + """design -copy-from gold -as gold gold
design -copy-from gate -as gate gate
miter -equiv -flatten -make_assert -ignore_gold_x gold gate miter
hierarchy -top miter
"""
    t0 = time.time()
    res = {"status": "error", "kind": None}
    try:
        rc, log = run_ys(head + "select -assert-none t:$*dff* t:$*dlatch*\n"
                         "sat -verify -prove-asserts -set-def-inputs miter\n", f"{a.out}/eq_comb.ys", a.timeout)
        if "selection is not empty" not in log:  # purely combinational
            res = {"status": "proven" if rc == 0 else
                   ("counterexample" if "model found" in log else "error"), "kind": "comb"}
        else:
            inp = ports(a.gold, a.gold_top)
            rst = next((r for r in RESETS if r in inp), None)
            if rst:
                hold = ""
                if a.reset_mode == "init":
                    hold = "".join(f"-set-at {t} in_{rst} {1 - RESETS[rst]} " for t in range(2, a.seq_depth + 1))
                cmd = (f"sat -verify -prove-asserts -set-def-inputs -seq {a.seq_depth} -prove-skip 1 -set-init-zero "
                       f"-set-at 1 in_{rst} {RESETS[rst]} {hold}miter\n")
                rc, log = run_ys(head + cmd, f"{a.out}/eq_seq.ys", a.timeout)
                ok_status = "bounded"
            else:
                cmd = f"sat -verify -prove-asserts -set-def-inputs -tempinduct -set-init-zero -maxsteps {a.seq_depth} miter\n"
                rc, log = run_ys(head + cmd, f"{a.out}/eq_seq.ys", a.timeout)
                ok_status = "proven" if "Induction step proven" in log else "bounded"
            res = {"status": ok_status if rc == 0 else
                   ("counterexample" if re.search(r"model found|proof did fail", log) else "error"),
                   "kind": "seq", "reset": rst, "reset_mode": a.reset_mode}
        if res["status"] == "error":
            res["msg"] = "\n".join(l for l in log.splitlines() if "ERROR" in l)[:300]
    except subprocess.TimeoutExpired:
        res = {"status": "timeout", "kind": res.get("kind")}
    res["secs"] = round(time.time() - t0, 2)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
