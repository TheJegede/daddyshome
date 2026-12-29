"""`daddyshome` runs the MCP server, `daddyshome install` sets it up."""

import sys


def main() -> None:
    if sys.argv[1:] == ["install"]:
        from .install import install

        install()
    elif sys.argv[1:]:
        raise SystemExit("Usage: daddyshome [install]")
    else:
        from .server import run

        run()


if __name__ == "__main__":
    main()
