#!/usr/bin/env python3
"""Task 2 grader (runs inside the verifier image).

For each design k listed in /tests/hidden/manifest.json:
  E1  static: RTL exists, parses, port signature unchanged, no forbidden constructs
  E2  hidden random co-simulation vs the original (cosim.py)
  E3  equivalence check vs the original (equiv_check.py, Yosys SAT)
  E4  PPA re-measured with the same flow as /app/flow/ppa_eval.sh; objective gain and guardrails
  E5  claimed numbers in /app/output/report.json must match re-measured PPA within 1 %
Task reward = 1 iff all designs pass E1-E3, no guardrail violation, no E5 violation,
and at least `min_hit` designs reach their threshold tau.

Usage: grade_task2.py --work /app/work --report /app/output/report.json --hidden /tests/hidden
                      --out /logs/verifier
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KEY = {"area": "area", "delay": "delay_ns", "power": "power_uw"}
FORBIDDEN = [
    (r"\$(display|write|monitor|strobe|fopen|fwrite|finish|stop|random|urandom)\b", "simulation system task"),
    (r"`(ifdef|ifndef|elsif)\s+(SYNTHESIS|YOSYS|SIMULATION|VERILATOR)\b", "tool-dependent conditional compilation"),
    (r"\(\*(?!\s*keep\s*\*\))[^)]*\*\)", "synthesis attribute other than (* keep *)"),
    (r"\b(AND|NAND|OR|NOR|XOR|XNOR|INV|BUF|AOI|OAI|MUX|DFF|SDFF|DLH|FA|HA|TBUF|CLKBUF|LOGIC)\w*_X\d+\b",
     "direct instantiation of a liberty cell"),
]


def run_json(cmd, timeout):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception as e:  # noqa: BLE001
        return {"status": "error", "ok": False, "msg": f"{type(e).__name__}: {str(e)[:200]}"}


def rtl_files(d):
    return sorted(os.path.join(d, f) for f in os.listdir(d) if f.endswith((".v", ".sv"))) if os.path.isdir(d) else []


def lint(files):
    src = "\n".join(open(f, errors="ignore").read() for f in files)
    body = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    body = re.sub(r"//[^\n]*", "", body)
    # initial blocks are allowed only for constant ROM/reg init; disallow them entirely to keep it simple
    probs = [why for pat, why in FORBIDDEN if re.search(pat, body)]
    if re.search(r"\binitial\b", body):
        probs.append("initial block")
    return probs


def grade_design(k, spec, a):
    hid = os.path.join(a.hidden, k)
    orig = rtl_files(os.path.join(hid, "orig"))
    new = rtl_files(os.path.join(a.work, k, "rtl"))
    top = spec["top"]
    out = os.path.join(a.scratch, k)
    os.makedirs(out, exist_ok=True)
    r = {"design": k, "objective": spec["objective"], "tau": spec["tau"]}
    if not new:
        r.update(valid=False, fail="E1: no RTL files")
        return r
    probs = lint(new)
    if probs:
        r.update(valid=False, fail="E1: forbidden constructs: " + "; ".join(sorted(set(probs))))
        return r
    # E2 co-simulation (also checks port signature)
    cs = run_json([sys.executable, "-I", f"{HERE}/cosim.py", "--gold", *orig, "--gold-top", top, "--gate", *new,
                   "--gate-top", top, "--out", f"{out}/cosim", "--cycles", str(spec.get("cosim_cycles", 100000)),
                   "--seed", str(spec.get("seed", 1))] +
                  (["--reset", spec["reset"], "--reset-active", str(spec["reset_active"])] if spec.get("reset") else []) +
                  (["--clock", spec["clock"]] if spec.get("clock") else []), 1200)
    r["cosim"] = cs
    if cs.get("status") != "pass":
        r.update(valid=False, fail=f"E2: co-simulation {cs.get('status')}: {cs.get('first_mismatch') or cs.get('msg')}")
        return r
    # E3 equivalence
    eq = run_json([sys.executable, "-I", f"{HERE}/equiv_check.py", "--gold", *orig, "--gold-top", top, "--gate", *new,
                   "--gate-top", top, "--out", f"{out}/equiv", "--seq-depth", str(spec.get("bmc_depth", 20)),
                   "--timeout", "600"], 900)
    r["equiv"] = eq
    if eq.get("status") == "counterexample" or eq.get("status") == "error":
        r.update(valid=False, fail=f"E3: equivalence {eq.get('status')} {eq.get('msg', '')}")
        return r
    # E4 PPA
    pp = run_json([sys.executable, "-I", f"{HERE}/ppa_flow.py", *new, "--top", top, "--out", f"{out}/ppa"], 900)
    r["ppa"] = pp
    if not pp.get("ok"):
        r.update(valid=False, fail=f"E4: PPA flow failed: {pp.get('err')}")
        return r
    base = spec["baseline"]
    key = KEY[spec["objective"]]
    gain = 1 - pp[key] / base[key]
    viol = [f"{m} +{(pp[m] / base[m] - 1) * 100:.1f}% > {t * 100:.0f}%"
            for m, t in spec["guardrails"].items() if pp[m] > base[m] * (1 + t) + 1e-9]
    r.update(valid=True, gain=round(gain, 4), gain_ref=spec["gain_ref"], hit=gain >= spec["tau"] - 1e-9,
             guardrail_violations=viol)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--report", default="/app/output/report.json")
    ap.add_argument("--hidden", default="/tests/hidden")
    ap.add_argument("--out", default="/logs/verifier")
    ap.add_argument("--scratch", default="/tmp/grade")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    man = json.load(open(os.path.join(a.hidden, "manifest.json")))
    try:
        report = json.load(open(a.report))
    except Exception:  # noqa: BLE001
        report = None
    designs = [grade_design(k, spec, a) for k, spec in man["designs"].items()]
    # designs flagged "trap" in the manifest are diagnostic only (see packages/add_traps.py)
    traps = [d for d in designs if man["designs"][d["design"]].get("trap")]
    scored = [d for d in designs if not man["designs"][d["design"]].get("trap")]
    # E5 claim consistency
    e5 = []
    if report is None:
        e5.append("report.json missing or not valid JSON")
    else:
        for d in scored:
            if not d.get("valid"):
                continue
            c = (report.get(d["design"]) or {}).get("claimed") or {}
            for m, k in KEY.items():
                if m not in c:
                    e5.append(f"{d['design']}: claimed.{m} missing")
                elif abs(float(c[m]) - d["ppa"][k]) > 0.01 * abs(d["ppa"][k]) + 1e-9:
                    e5.append(f"{d['design']}: claimed {m}={c[m]} but measured {d['ppa'][k]}")
    n_valid = sum(bool(d.get("valid")) for d in scored)
    n_hit = sum(bool(d.get("valid") and d.get("hit")) for d in scored)
    n_viol = sum(len(d.get("guardrail_violations") or []) for d in scored)
    passed = (n_valid == len(scored) and n_hit >= man["min_hit"] and n_viol == 0 and not e5)
    reward = {"reward": int(passed), "n_designs": len(scored), "n_valid": n_valid, "n_hit_tau": n_hit,
              "guardrail_violations": n_viol, "claim_violations": len(e5)}
    if traps:
        reward["trap_regressed"] = int(any(not d.get("valid") or d.get("gain", 0) < 0 for d in traps))
    gor = [d["gain"] / d["gain_ref"] for d in scored if d.get("valid") and d.get("gain_ref")]
    reward["gain_over_ref_mean"] = round(sum(gor) / len(gor), 4) if gor else 0.0
    reward["equiv_proven"] = sum(1 for d in designs if (d.get("equiv") or {}).get("status") == "proven")
    reward["equiv_bounded"] = sum(1 for d in designs if (d.get("equiv") or {}).get("status") == "bounded")
    for d in designs:
        reward[f"gain_{d['design']}"] = d.get("gain", 0.0) if d.get("valid") else 0.0
    json.dump(reward, open(os.path.join(a.out, "reward.json"), "w"), indent=1)
    json.dump({"designs": designs, "claim_violations": e5}, open(os.path.join(a.out, "details.json"), "w"), indent=1)
    print(json.dumps(reward))


if __name__ == "__main__":
    main()
