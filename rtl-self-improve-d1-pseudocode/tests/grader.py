# Pseudocode. Results are scored using the shared PPA flow.

import json
import subprocess


def grade():
    submitted = "/app/work/int_sqrt2.v"
    original = "/app/original/int_sqrt2.v"

    if not preserves_interface(submitted, original):
        return 0
    if not complies_with_rtl_rules(submitted):
        return 0
    proof = subprocess.run(["/app/flow/equiv_check.sh", original, submitted])
    if proof.returncode != 0:
        return 0

    with open("/app/baseline.json") as baseline_file:
        baseline = json.load(baseline_file)

    ppa = measure_ppa(submitted)
    if ppa.failed or area_reduction(ppa.area, baseline=baseline["area"]) < 0.32:
        return 0
    if delay_increase(ppa.delay_ns, baseline=baseline["delay_ns"]) > 0.05:
        return 0

    try:
        with open("/app/output/report.json") as report_file:
            claimed = json.load(report_file)
    except (OSError, ValueError):
        return 0
    return int(matches_ppa(claimed, ppa, relative_tolerance=0.01))


write_reward("/logs/verifier/reward.json", grade())
