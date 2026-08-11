#!/usr/bin/env python3
"""Shared validation, catalog, site, and ZIP logic for the public Skill collection."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import zipfile
from pathlib import Path
from typing import Any

import yaml


REQUIRED_FILES = ("SKILL.md", "README.md", "skill.yaml", "SOURCE.md", "agents/openai.yaml")
REDISTRIBUTABLE_LICENSES = {
    "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "MPL-2.0",
    "GPL-3.0", "AGPL-3.0", "CC-BY-4.0", "CC-BY-SA-4.0", "Unlicense",
}
SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?$")
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SENSITIVE_PATTERNS = (
    re.compile(r"(?i)(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)\s*[:=]\s*\S+"),
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----"),
    re.compile(r"(?i)[A-Z]:\\Users\\[^\\\s]+"),
)
TEXT_EXTENSIONS = {
    ".md", ".txt", ".yaml", ".yml", ".json", ".py", ".ps1", ".js", ".mjs",
    ".ts", ".tsx", ".css", ".html", ".csv", ".toml", ".ini", ".sh",
}
IGNORED_PARTS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".git", "outputs", "logs"}


def _load_yaml(path: Path) -> dict[str, Any]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"invalid YAML object: {path}")
    return payload


def _release_manifest(repo: Path, slug: str, version: str) -> dict[str, Any]:
    path = repo / "releases" / f"{slug}-v{version}.json"
    if not path.is_file():
        raise ValueError(f"missing release manifest: {path.relative_to(repo)}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("slug") != slug or payload.get("version") != version:
        raise ValueError(f"release manifest identity mismatch: {path.relative_to(repo)}")
    if not str(payload.get("release_notes") or "").strip():
        raise ValueError(f"release manifest requires release_notes: {path.relative_to(repo)}")
    return payload


def _skill_files(root: Path):
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if path.is_symlink():
            raise ValueError(f"public Skill may not contain symlinks: {relative}")
        if not path.is_file() or any(part in IGNORED_PARTS for part in relative.parts):
            continue
        if path.suffix.lower() == ".pyc":
            continue
        yield path


def _check_sensitive(path: Path) -> None:
    if path.suffix.lower() not in TEXT_EXTENSIONS and path.name not in {"SKILL.md", "README.md", "SOURCE.md"}:
        return
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"text file is not UTF-8: {path}") from error
    for pattern in SENSITIVE_PATTERNS:
        if pattern.search(text):
            raise ValueError(f"sensitive content detected in {path}")


def validate_skill(repo: Path, root: Path) -> dict[str, Any]:
    for relative in REQUIRED_FILES:
        if not (root / relative).is_file():
            raise ValueError(f"missing required public Skill file: {root.name}/{relative}")
    metadata = _load_yaml(root / "skill.yaml")
    slug = str(metadata.get("slug") or "")
    if slug != root.name or not SLUG.fullmatch(slug):
        raise ValueError(f"invalid or mismatched slug: {root}")
    if metadata.get("lifecycle") != "stable":
        raise ValueError(f"public Skill lifecycle must be stable: {slug}")
    if metadata.get("visibility") != "public":
        raise ValueError(f"public Skill visibility must be public: {slug}")
    version = str(metadata.get("version") or "")
    if not SEMVER.fullmatch(version):
        raise ValueError(f"public Skill version must be semantic: {slug}")
    license_name = str(metadata.get("license") or "")
    if license_name not in REDISTRIBUTABLE_LICENSES:
        raise ValueError(f"public Skill license is not redistributable: {slug}: {license_name}")
    if not any((root / name).is_file() for name in ("LICENSE", "LICENSE.md", "COPYING")):
        raise ValueError(f"public Skill package requires a license file: {slug}")
    ownership = str(metadata.get("ownership") or "")
    upstream = metadata.get("upstream") or {}
    if ownership.startswith("third-party") and not upstream.get("repository"):
        raise ValueError(f"public third-party Skill requires upstream repository: {slug}")
    if upstream.get("repository") and not str(upstream["repository"]).startswith("https://github.com/"):
        raise ValueError(f"public upstream repository must use https://github.com/: {slug}")
    skill_text = (root / "SKILL.md").read_text(encoding="utf-8")
    if not re.search(rf"(?m)^name:\s*{re.escape(slug)}\s*$", skill_text):
        raise ValueError(f"SKILL.md name must match slug: {slug}")
    readme = (root / "README.md").read_text(encoding="utf-8")
    if not readme.startswith(f"# {metadata.get('display_name_zh')}\n"):
        raise ValueError(f"README Chinese title mismatch: {slug}")
    openai = _load_yaml(root / "agents" / "openai.yaml").get("interface") or {}
    if openai.get("display_name") != metadata.get("display_name_zh"):
        raise ValueError(f"agents/openai.yaml display name mismatch: {slug}")
    if openai.get("short_description") != metadata.get("summary_zh"):
        raise ValueError(f"agents/openai.yaml summary mismatch: {slug}")
    _release_manifest(repo, slug, version)
    for path in _skill_files(root):
        _check_sensitive(path)
    return metadata


def validate_repository(repo: Path) -> list[tuple[Path, dict[str, Any]]]:
    skills_root = repo / "skills"
    if not skills_root.is_dir():
        raise ValueError("public repository requires skills/")
    validated = []
    seen = set()
    for root in sorted(skills_root.iterdir(), key=lambda path: path.name):
        if not root.is_dir():
            continue
        metadata = validate_skill(repo, root)
        slug = metadata["slug"]
        if slug in seen:
            raise ValueError(f"duplicate public Skill slug: {slug}")
        seen.add(slug)
        validated.append((root, metadata))
    return validated


def build_catalog(repo: Path, *, repository: str) -> dict[str, Any]:
    skills = []
    for root, metadata in validate_repository(repo):
        slug = metadata["slug"]
        version = metadata["version"]
        upstream = metadata.get("upstream") or {}
        readme = (root / "README.md").read_text(encoding="utf-8")
        skills.append(
            {
                "id": f"stable:{slug}",
                "type": "skill",
                "zone": "正式",
                "lifecycle": "stable",
                "path": f"skills/{slug}",
                "slug": slug,
                "title": metadata["display_name_zh"],
                "summary": metadata["summary_zh"],
                "status": "正式发布",
                "visibility": "public",
                "ownership": metadata["ownership"],
                "license": metadata["license"],
                "domains": metadata.get("domains") or [],
                "categories": metadata.get("tags") or [],
                "tags": metadata.get("tags") or [],
                "updated": str(metadata["updated"]),
                "version": version,
                "source_url": upstream.get("repository"),
                "download_url": f"https://github.com/{repository}/releases/download/{slug}-v{version}/{slug}-v{version}.zip",
                "readme": readme,
            }
        )
    return {
        "schema_version": 1,
        "audience": "public",
        "generated_at": None,
        "summary": {"total": len(skills)},
        "skills": skills,
        "resources": skills,
    }


def catalog_text(catalog: dict[str, Any]) -> str:
    return json.dumps(catalog, ensure_ascii=False, indent=2) + "\n"


def build_release_zip(repo: Path, slug: str, version: str, output: Path) -> Path:
    root = repo / "skills" / slug
    metadata = validate_skill(repo, root)
    if metadata["version"] != version:
        raise ValueError(f"requested release version does not match skill.yaml: {slug}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in _skill_files(root):
            relative = Path(slug) / path.relative_to(root)
            info = zipfile.ZipInfo(relative.as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return output


DEFAULT_INDEX = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>个人 Skill 公开目录</title><link rel="stylesheet" href="styles.css"></head>
<body><main><header><p>PERSONAL SKILLS</p><h1>个人 Skill 公开目录</h1><p>经过来源、许可证、测试与去敏审核后公开的精选 Skill。</p></header><section id="catalog" class="grid"></section></main><script src="app.js"></script></body></html>
"""
DEFAULT_CSS = """body{margin:0;background:#f6f2e9;color:#20201d;font:16px/1.6 system-ui,sans-serif}main{max-width:1100px;margin:auto;padding:64px 24px}header{border-bottom:1px solid #c9c0ad;padding-bottom:32px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:18px;margin-top:32px}.card{background:#fffdf7;border:1px solid #d8cfbd;border-radius:16px;padding:22px}.meta{color:#756b59}.links{display:flex;gap:14px}a{color:#875c24}.empty{padding:32px;border:1px dashed #b8ad98;border-radius:16px}\n"""
DEFAULT_APP = """fetch('./catalog.json').then(r=>r.json()).then(c=>{const e=document.querySelector('#catalog');e.replaceChildren();if(!c.skills.length){const p=document.createElement('p');p.className='empty';p.textContent='暂时没有已审核发布的公开 Skill。';e.append(p);return;}for(const s of c.skills){const a=document.createElement('article');a.className='card';for(const [tag,text,cls] of [['p',s.domains.join(' / ')+' · v'+s.version,'meta'],['h2',s.title,''],['code',s.slug,''],['p',s.summary,''],['p','许可证：'+s.license,'meta']]){const n=document.createElement(tag);n.textContent=text;n.className=cls;a.append(n)}const links=document.createElement('div');links.className='links';for(const [url,label] of [[s.source_url,'查看来源'],[s.download_url,'下载 ZIP']]){if(!url)continue;const link=document.createElement('a');link.href=url;link.textContent=label;links.append(link)}a.append(links);e.append(a)}}).catch(()=>document.querySelector('#catalog').textContent='目录加载失败。');\n"""


def render_site(repo: Path, output: Path, catalog: dict[str, Any]) -> Path:
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    source = repo / "site-src"
    files = {"index.html": DEFAULT_INDEX, "styles.css": DEFAULT_CSS, "app.js": DEFAULT_APP}
    for name, fallback in files.items():
        source_path = source / name
        (output / name).write_text(source_path.read_text(encoding="utf-8") if source_path.is_file() else fallback, encoding="utf-8")
    (output / "catalog.json").write_text(catalog_text(catalog), encoding="utf-8")
    return output
