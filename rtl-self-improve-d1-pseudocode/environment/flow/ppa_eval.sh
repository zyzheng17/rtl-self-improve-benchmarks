#!/bin/bash
# Forward the Verilog file path to the PPA flow.
exec python3 /app/flow/ppa_flow.py "$@"
