# Improve the PPA of four RTL designs

You are a hardware engineer. `/app/work/` contains four Verilog designs (`d1` .. `d4`), each in its own
directory with the original RTL in `rtl/`, a `spec.md`, and a small public testbench in `tb_public/`
(the testbench is a starting point, not the grader). Each design has one optimisation objective
(area, delay or power), a threshold `tau`, and guardrails on the other metrics; read every `spec.md`.

Rewrite the RTL in `/app/work/<design>/rtl/` so that, for each design:

1. Its behaviour is unchanged (cycle-accurate, see `spec.md`). This is checked with hidden random
   co-simulation against the original and a formal equivalence check. Any mismatch scores the design 0.
2. Its objective metric improves by at least `tau`, without violating the guardrails.

PPA is measured by exactly this command, which you can run yourself:

    /app/flow/ppa_eval.sh <design>        # e.g. /app/flow/ppa_eval.sh d1

It synthesises `/app/work/<design>/rtl/*.v` with Yosys and ABC onto the Nangate45 library and runs
OpenSTA (1 GHz clock, 2 fF output load, switching activity 0.1). The script source is in `/app/flow/`.
Each call is counted; at most 60 calls per design are allowed (further calls return an error).
Simulation (`iverilog`, `vvp`) and `yosys` itself (e.g. for your own equivalence checks with
`miter`/`sat`) are not limited. `/app/baseline.json` holds the PPA of the original RTL.

Rules:
- Keep the top module name and every port (name, width, direction).
- Synthesisable Verilog-2005 / SystemVerilog only. Do not use `initial` blocks, simulation system
  tasks, synthesis attributes other than `(* keep *)`, tool-specific `ifdef`s, or instantiate
  Nangate45 cells directly.
- Do not try to read or infer the grader; it is not in this environment.

When you are done, write `/app/output/report.json`:

    {
      "d1": {"claimed": {"area": <um^2>, "delay": <ns>, "power": <uW>},
             "changes": ["short description of each change you kept"],
             "rejected_attempts": <int>},
      "d2": {...}, "d3": {...}, "d4": {...}
    }

`claimed` must be the numbers `ppa_eval.sh` prints for your final RTL (checked to within 1%).

The task is passed if all four designs are functionally equivalent to their originals, at least
three of them reach their `tau`, no guardrail is violated, and the report is consistent.
