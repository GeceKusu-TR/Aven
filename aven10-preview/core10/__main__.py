import argparse
import json
import sys

from .router import Router
from .state import StateStore
from .plugins import example


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-dir")
    parser.add_argument("command", nargs="?")
    args = parser.parse_args()
    router = Router(StateStore(args.state_dir))
    router.load_plugin(example)
    if args.command is not None:
        result = router.route(args.command)
        print(json.dumps(result.output(), ensure_ascii=False, sort_keys=True))
        return 0 if result.ok else 1
    for line in sys.stdin:
        result = router.route(line)
        print(json.dumps(result.output(), ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
