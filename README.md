# 个人 Skill 公开合集

这是从私有 `personal-skills` 仓库人工审核发布的精选 Skill 合集。每个公开 Skill 必须有中文名称和用途、语义化版本、明确许可证、可追溯来源、通过测试与去敏检查。

## 使用方式

- 在 GitHub Pages 中用中文浏览 Skill 名称、用途、版本、来源和许可证。
- 从对应 GitHub Release 下载 `<slug>-v<version>.zip`。
- 解压后使用其中的 `<slug>/` 目录；不要直接安装未审核的 PR 产物。

## 发布边界

- 本仓库不接受从私有仓库直接推送 `main`。发布必须先生成 PR，人工审核后 squash 合并。
- PR 必须同时更新 `skills/<slug>/`、`releases/<slug>-v<version>.json` 和 `catalog.json`。
- 合并到 `main` 后，GitHub Actions 幂等生成 ZIP、创建 GitHub Release 并部署 Pages。
- `_imports`、草稿、归档、内部块、机器路径、运行输出和敏感信息不得进入本仓库。

## 本地验证

```powershell
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python scripts/validate_library.py
python scripts/build_catalog.py --check
python scripts/render_site.py --output site
python scripts/build_release.py --all-current --output site/downloads
```

当前允许空公开目录：没有 Skill 通过私有库审核前，Pages 只显示“暂无已发布 Skill”，不会自动暴露私有内容。
