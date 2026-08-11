from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import yaml


REPO = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO / "scripts" / "public_library.py"


def load_module():
    spec = importlib.util.spec_from_file_location("public_library", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def create_skill(repo: Path, *, visibility="public", license_name="MIT", summary="解决一个公开问题。") -> Path:
    slug = "example-skill"
    root = repo / "skills" / slug
    (root / "agents").mkdir(parents=True)
    metadata = {
        "schema_version": 1,
        "slug": slug,
        "display_name_zh": "公开示例 Skill",
        "summary_zh": summary,
        "version": "1.2.3",
        "lifecycle": "stable",
        "visibility": visibility,
        "ownership": "third-party-adapted",
        "domains": ["示例"],
        "tags": ["测试"],
        "license": license_name,
        "updated": "2026-08-11",
        "upstream": {
            "repository": "https://github.com/octo/example",
            "subpath": "skills/example-skill",
            "imported_revision": "abc123",
            "imported_tree_hash": "tree123",
            "last_checked_revision": "abc123",
            "last_checked_tree_hash": "tree123",
        },
    }
    (root / "skill.yaml").write_text(yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False), encoding="utf-8")
    (root / "SKILL.md").write_text("---\nname: example-skill\ndescription: 公开示例。\n---\n\n# Rules\n", encoding="utf-8")
    (root / "README.md").write_text("# 公开示例 Skill\n\n解决一个公开问题。\n", encoding="utf-8")
    (root / "SOURCE.md").write_text("# 来源\n\nhttps://github.com/octo/example\n", encoding="utf-8")
    (root / "LICENSE").write_text("MIT License\n", encoding="utf-8")
    (root / "agents" / "openai.yaml").write_text(
        f"interface:\n  display_name: 公开示例 Skill\n  short_description: {summary}\n",
        encoding="utf-8",
    )
    releases = repo / "releases"
    releases.mkdir(parents=True, exist_ok=True)
    (releases / "example-skill-v1.2.3.json").write_text(
        json.dumps({"slug": slug, "version": "1.2.3", "release_notes": "首次公开。"}, ensure_ascii=False),
        encoding="utf-8",
    )
    return root


class PublicLibraryTests(unittest.TestCase):
    def test_builds_chinese_catalog_with_versioned_download(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            repo = Path(temporary_directory)
            create_skill(repo)
            catalog = module.build_catalog(repo, repository="octo/public-skills")

        self.assertEqual(catalog["audience"], "public")
        self.assertEqual(catalog["summary"]["total"], 1)
        skill = catalog["skills"][0]
        self.assertEqual(skill["title"], "公开示例 Skill")
        self.assertEqual(skill["version"], "1.2.3")
        self.assertEqual(skill["source_url"], "https://github.com/octo/example")
        self.assertEqual(
            skill["download_url"],
            "https://github.com/octo/public-skills/releases/download/example-skill-v1.2.3/example-skill-v1.2.3.zip",
        )

    def test_rejects_private_unknown_license_and_sensitive_content(self):
        module = load_module()
        for visibility, license_name, summary, expected in (
            ("private", "MIT", "正常说明", "visibility"),
            ("public", "unknown", "正常说明", "license"),
            ("public", "MIT", "token=ghp_abcdefghijklmnopqrstuvwxyz123456", "sensitive"),
        ):
            with self.subTest(expected=expected), tempfile.TemporaryDirectory() as temporary_directory:
                repo = Path(temporary_directory)
                create_skill(repo, visibility=visibility, license_name=license_name, summary=summary)
                with self.assertRaisesRegex(ValueError, expected):
                    module.validate_repository(repo)

    def test_release_zip_has_slug_root_and_excludes_runtime_files(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            repo = Path(temporary_directory)
            skill = create_skill(repo)
            (skill / "__pycache__").mkdir()
            (skill / "__pycache__" / "cache.pyc").write_bytes(b"cache")
            output = repo / "site" / "downloads" / "example-skill-v1.2.3.zip"
            module.build_release_zip(repo, "example-skill", "1.2.3", output)
            with zipfile.ZipFile(output) as archive:
                names = archive.namelist()

        self.assertIn("example-skill/SKILL.md", names)
        self.assertIn("example-skill/README.md", names)
        self.assertFalse(any("__pycache__" in name or name.endswith(".pyc") for name in names))

    def test_requires_distributable_license_text_in_the_skill_package(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            repo = Path(temporary_directory)
            skill = create_skill(repo)
            (skill / "LICENSE").unlink()
            with self.assertRaisesRegex(ValueError, "license file"):
                module.validate_repository(repo)

    def test_empty_repository_renders_valid_empty_catalog_and_site(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            repo = Path(temporary_directory)
            (repo / "skills").mkdir()
            catalog = module.build_catalog(repo, repository="octo/public-skills")
            output = repo / "site"
            module.render_site(repo, output, catalog)

            saved = json.loads((output / "catalog.json").read_text(encoding="utf-8"))
            index = (output / "index.html").read_text(encoding="utf-8")

        self.assertEqual(saved["summary"]["total"], 0)
        self.assertIn("个人 Skill 公开目录", index)


if __name__ == "__main__":
    unittest.main()
