"""Run the BQRP end-to-end non-normative toy prototype demonstration.

Usage from the repository root:

    PYTHONPATH=src python3 examples/demo.py

The fixed salt in the demo is public test data. Real commitments require a
fresh cryptographically random 32-byte salt kept secret until claim time.
"""

from bqrp.cli import run_demo


def main() -> int:
    print(run_demo())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
