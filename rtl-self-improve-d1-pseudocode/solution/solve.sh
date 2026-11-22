#!/bin/bash
# Oracle pseudocode.
python3 - <<'PYTHON'
import json
from pathlib import Path
from shutil import copyfile

reference_file = "/solution/ref_rtl/int_sqrt2.v"
submission_file = "/app/work/int_sqrt2.v"

ppa = measure_ppa(reference_file)
copyfile(reference_file, submission_file)
report = {"area": ppa.area, "delay": ppa.delay_ns, "power": ppa.power_uw}
Path("/app/output/report.json").write_text(json.dumps(report, indent=2))
PYTHON
