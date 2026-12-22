#!/usr/bin/env python3
"""Import the Twiggy dataset (120 restaurants, 3,000 dishes). Safe to re-run.

    cd backend && python ../scripts/import_dataset.py [--dir ../dataset] [--format json|csv]
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.core.db import session_scope  # noqa: E402
from app.services.importer import import_dataset  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dir", default=None, help="dataset directory (default: ./dataset)")
    ap.add_argument("--format", choices=["json", "csv"], default="json")
    args = ap.parse_args()
    with session_scope() as session:
        report = import_dataset(session, args.dir, args.format)
    print(json.dumps(report.as_dict(), indent=2))
    if report.restaurants != 120 or report.dishes != 3000:
        print("WARNING: expected 120 restaurants and 3000 dishes", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
