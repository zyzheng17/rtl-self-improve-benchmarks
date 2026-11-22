# Pseudocode. PPA measurement with Yosys, ABC, and OpenSTA.

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory


# Nangate45 example configuration for the task's PPA flow.
PDK = {
    "liberty": "/opt/eda/lib/nangate45/Nangate45_typ.lib",
    "tie_high": "LOGIC1_X1 Z",
    "tie_low": "LOGIC0_X1 Z",
}


def measure_ppa(rtl_file):
    top = "int_sqrt2"

    with TemporaryDirectory() as scratch:
        netlist, area = synthesize_with_yosys_and_abc(
            [rtl_file], top, scratch,
            liberty=PDK["liberty"],
            tie_high=PDK["tie_high"],
            tie_low=PDK["tie_low"],
        )
        delay_ns, power_uw = measure_with_opensta(
            netlist,
            liberty=PDK["liberty"],
            clock_period_ns=1,
            output_load_ff=2,
            switching_activity=0.1,
        )

    return PPA(area, delay_ns, power_uw)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("rtl_file", type=Path)
    args = parser.parse_args()
    if args.rtl_file.suffix != ".v" or not args.rtl_file.is_file():
        parser.error("rtl_file must be an existing .v file")
    print_json(measure_ppa(args.rtl_file))
