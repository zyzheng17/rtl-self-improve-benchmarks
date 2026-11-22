# Pseudocode for combinational equivalence using Yosys SAT.

def prove_equivalence(original_file, candidate_file):
    original = elaborate_rtl(original_file, top="int_sqrt2")
    candidate = elaborate_rtl(candidate_file, top="int_sqrt2")

    miter = build_equivalence_miter(original, candidate)
    result = run_yosys_sat(miter, prove_asserts=True)
    return result == "proven"


if __name__ == "__main__":
    original_file, candidate_file = read_command_line()
    raise SystemExit(0 if prove_equivalence(original_file, candidate_file) else 1)
