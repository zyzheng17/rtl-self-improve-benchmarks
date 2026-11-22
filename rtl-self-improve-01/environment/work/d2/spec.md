# d2

- Top module: `rtllm_freq_divbyfrac` (do not rename it; keep every port name, width and direction)
- Clock: `clk`
- Reset: `rst_n` (active-low)
- Objective: reduce **total power**
- Threshold tau: reduce it by at least **9.5%** relative to the baseline below
- Guardrails: area must not increase by more than 10%, delay must not increase by more than 5%
- Baseline (original RTL, measured with `/app/flow/ppa_eval.sh d2`):
  area = 50.008 um^2, delay = 0.7566 ns, power = 39.738 uW
- Source family: Pluto

Behaviour that must be preserved: starting from all registers = 0 with reset asserted in the
first cycle, every output must match the original RTL in every cycle for any input sequence,
including reset being asserted again at any later cycle. Combinational designs must be
combinationally equivalent. Latency (number of cycles from input to output) may not change.
