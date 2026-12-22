#!/usr/bin/env python3
"""Create tables (via Alembic is preferred) and import the dataset in one step for local dev.

    cd backend && alembic upgrade head && python ../scripts/seed_database.py
"""
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
raise SystemExit(subprocess.call([sys.executable, str(here / "import_dataset.py"), *sys.argv[1:]]))
