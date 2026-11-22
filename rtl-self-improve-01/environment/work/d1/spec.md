# d1

- Top module: `int_sqrt2` (do not rename it; keep every port name, width and direction)
- Clock: none (combinational)
- Reset: none detected; the design has no reset port
- Objective: reduce **cell area**
- Threshold tau: reduce it by at least **32.0%** relative to the baseline below
- Guardrails: delay must not increase by more than 5%
- Baseline (original RTL, measured with `/app/flow/ppa_eval.sh d1`):
  area = 620.844 um^2, delay = 3.1983 ns, power = 267.244 uW
- Source family: Pluto

Behaviour that must be preserved: starting from all registers = 0 with reset asserted in the
first cycle, every output must match the original RTL in every cycle for any input sequence,
including reset being asserted again at any later cycle. Combinational designs must be
combinationally equivalent. Latency (number of cycles from input to output) may not change.
