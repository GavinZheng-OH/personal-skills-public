#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from public_library import build_release_zip, validate_repository


REPO = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=REPO)
    parser.add_argument("--slug")
    parser.add_argument("--version")
    parser.add_argument("--all-current", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.all_current:
        targets = [(metadata["slug"], metadata["version"]) for _, metadata in validate_repository(args.repo)]
    elif args.slug and args.version:
        targets = [(args.slug, args.version)]
    else:
        parser.error("use --all-current or both --slug and --version")
    for slug, version in targets:
        build_release_zip(args.repo, slug, version, args.output / f"{slug}-v{version}.zip")
    print(f"PASS: built {len(targets)} release ZIP files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
