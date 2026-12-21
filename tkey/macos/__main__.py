import argparse
import sys

from . import menubar, tap
from .session import Session


def parse_args(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", choices=("vni", "telex"), default="vni")
    parser.add_argument("--new-style", action="store_true")
    parser.add_argument("--no-menubar", action="store_true")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    session = Session(method=args.method, new_style=args.new_style)
    try:
        if args.no_menubar:
            tap.run(session)
        else:
            try:
                menubar.run(session)
            except ImportError as error:
                if error.name != "rumps":
                    raise
                tap.run(session)
    except RuntimeError as error:
        print(error, file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
