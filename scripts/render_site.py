#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from public_library import build_catalog, render_site


REPO = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=REPO)
    parser.add_argument("--repository", default="GavinZheng-OH/personal-skills-public")
    parser.add_argument("--output", type=Path, default=REPO / "site")
    args = parser.parse_args()
    catalog = build_catalog(args.repo, repository=args.repository)
    render_site(args.repo, args.output, catalog)
    print(f"PASS: rendered public Pages site with {catalog['summary']['total']} Skills")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
