#!/bin/bash
# Forward the original and candidate Verilog files to the equivalence checker.
exec python3 /app/flow/equiv_check.py "$@"
