"""Entry point: python -m radar [run|render|serve]"""

import sys

from . import pipeline


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "run":
        pipeline.run()
    elif cmd == "render":
        pipeline.render_only()
    elif cmd == "serve":
        port = int(sys.argv[2]) if len(sys.argv) > 2 else 8792
        pipeline.serve(port)
    else:
        print("Usage: python -m radar [run|render|serve [port]]")


if __name__ == "__main__":
    main()
