#!/bin/bash
# Grade /app/work (agent RTL) and /app/output/report.json; writes /logs/verifier/reward.json.
mkdir -p /logs/verifier
python3 -I /tests/grade_task2.py --work /app/work --report /app/output/report.json \
    --hidden /tests/hidden --out /logs/verifier --scratch /tmp/grade \
  || echo '{"reward": 0, "grader_crashed": 1}' > /logs/verifier/reward.json
cat /logs/verifier/reward.json
