# d3

- Top module: `multiplier_sel` (do not rename it; keep every port name, width and direction)
- Clock: `clk`
- Reset: none detected; the design has no reset port
- Objective: reduce **total power**
- Threshold tau: reduce it by at least **21.3%** relative to the baseline below
- Guardrails: area must not increase by more than 10%, delay must not increase by more than 5%
- Baseline (original RTL, measured with `/app/flow/ppa_eval.sh d3`):
  area = 956.004 um^2, delay = 1.0532 ns, power = 417.293 uW
- Source family: Pluto

Behaviour that must be preserved: starting from all registers = 0 with reset asserted in the
first cycle, every output must match the original RTL in every cycle for any input sequence,
including reset being asserted again at any later cycle. Combinational designs must be
combinationally equivalent. Latency (number of cycles from input to output) may not change.
