#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from public_library import build_catalog, catalog_text


REPO = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=REPO)
    parser.add_argument("--repository", default="GavinZheng-OH/personal-skills-public")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    output = args.output or args.repo / "catalog.json"
    content = catalog_text(build_catalog(args.repo, repository=args.repository))
    if args.check:
        if not output.is_file() or output.read_text(encoding="utf-8") != content:
            raise SystemExit(f"public catalog is stale: {output}")
    else:
        output.write_text(content, encoding="utf-8")
    print(f"PASS: public catalog {'is current' if args.check else 'generated'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
