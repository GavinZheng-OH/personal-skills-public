#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

from public_library import validate_repository


REPO = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-path", type=Path, default=REPO)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--assets", type=Path, required=True)
    args = parser.parse_args()
    created = 0
    for _, metadata in validate_repository(args.repo_path):
        slug, version = metadata["slug"], metadata["version"]
        tag = f"{slug}-v{version}"
        exists = subprocess.run(
            ["gh", "release", "view", tag, "--repo", args.repository],
            capture_output=True,
            text=True,
        ).returncode == 0
        if exists:
            continue
        manifest = json.loads((args.repo_path / "releases" / f"{tag}.json").read_text(encoding="utf-8"))
        asset = args.assets / f"{tag}.zip"
        subprocess.run(
            [
                "gh", "release", "create", tag, str(asset), "--repo", args.repository,
                "--title", f"{metadata['display_name_zh']} v{version}",
                "--notes", manifest["release_notes"],
            ],
            check=True,
        )
        created += 1
    print(f"PASS: created {created} new GitHub Releases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
