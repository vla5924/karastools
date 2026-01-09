import argparse
import logging
import sys

import tabulate

from karastools.gdebus import TransNavi


def parse_args():
    parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("-s", "--stop", required=True, type=int, help="Stop ID")
    parser.add_argument("-r", "--route", help="Route number")
    parser.add_argument("-l",
                        "--log-level",
                        choices=["critical", "error", "warning", "info", "debug"],
                        default="critical")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    logging.basicConfig(level=args.log_level.upper())
    client = TransNavi()
    client.start_session()
    mr_entries = client.get_stop_arrive(args.stop)
    if args.route:
        mr_entries = [entry for entry in mr_entries if entry.mr_num == args.route]
    fields = {
        "mr_num": "Route number",
        "tc_arrivetime": "Arrives at",
        "firststation_title_en": "From",
        "laststation_title_en": "To",
    }
    tab_headers = [*fields.values()]
    tab_data = [[getattr(entry, attr, "") for attr in fields.keys()] for entry in mr_entries]
    print(tabulate.tabulate(tab_data, tab_headers))
    return 0


if __name__ == "__main__":
    sys.exit(main())
