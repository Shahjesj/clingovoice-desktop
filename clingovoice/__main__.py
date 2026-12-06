"""Entry point: ``python -m clingovoice`` launches the GUI by default."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
