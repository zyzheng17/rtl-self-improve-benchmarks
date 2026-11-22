# d4

- Top module: `prob144_conwaylife` (do not rename it; keep every port name, width and direction)
- Clock: `clk`
- Reset: none detected; the design has no reset port
- Objective: reduce **cell area**
- Threshold tau: reduce it by at least **9.7%** relative to the baseline below
- Guardrails: delay must not increase by more than 5%
- Baseline (original RTL, measured with `/app/flow/ppa_eval.sh d4`):
  area = 8258.502 um^2, delay = 0.8678 ns, power = 4243.004 uW
- Source family: Pluto

Behaviour that must be preserved: starting from all registers = 0 with reset asserted in the
first cycle, every output must match the original RTL in every cycle for any input sequence,
including reset being asserted again at any later cycle. Combinational designs must be
combinationally equivalent. Latency (number of cycles from input to output) may not change.
