# Reduce the area of an integer square-root circuit

Edit the RTL in `/app/work` to reduce the synthesized cell area of `int_sqrt2`. The initial design is in `/app/work/int_sqrt2.v`.

- Keep the top module and the names, widths, directions, and signedness of its ports. Match the original output for every 16-bit input.
- Use synthesizable RTL. Only the `keep` synthesis attribute is allowed. Exclude `initial` blocks, simulation system tasks, tool-specific conditionals, and direct instantiation of library cells.
- Reduce area by at least **32%** from **620.844 square micrometer**.
- Allow delay to increase by at most **5%** from **3.1983 nanoseconds**.

Run the PPA tool on the final RTL:

```bash
/app/flow/ppa_eval.sh /app/work/int_sqrt2.v
```

Check combinational equivalence with:

```bash
/app/flow/equiv_check.sh /app/original/int_sqrt2.v /app/work/int_sqrt2.v
```

Leave the final RTL in `/app/work/int_sqrt2.v`. Write `area`, `delay`, and `power` in `/app/output/report.json`. Use the tool's `area`, `delay_ns`, and `power_uw` values.

The verifier checks combinational equivalence and the area and delay targets. It checks power only for reporting accuracy. All three reported values must match the verifier's measurements within **1%**.
