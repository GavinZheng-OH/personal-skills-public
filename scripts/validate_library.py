#!/usr/bin/env python3
from pathlib import Path

from public_library import validate_repository


repo = Path(__file__).resolve().parents[1]
skills = validate_repository(repo)
print(f"PASS: validated {len(skills)} public Skills")
