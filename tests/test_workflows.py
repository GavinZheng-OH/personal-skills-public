from __future__ import annotations

import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]


class WorkflowTests(unittest.TestCase):
    def test_pages_client_does_not_interpolate_catalog_fields_as_html(self):
        client = (REPO / "site-src" / "app.js").read_text(encoding="utf-8")
        self.assertIn("textContent", client)
        self.assertNotIn("skill.title}", client)
        self.assertNotIn("skill.summary}", client)

    def test_pull_requests_validate_catalog_and_public_contract(self):
        workflow = (REPO / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
        self.assertIn("pull_request:", workflow)
        self.assertIn("validate_library.py", workflow)
        self.assertIn("build_catalog.py --check", workflow)
        self.assertIn("python -m unittest", workflow)
        self.assertIn("cache-dependency-path: requirements-dev.txt", workflow)

    def test_main_merge_deploys_pages_and_idempotent_releases(self):
        workflow = (REPO / ".github" / "workflows" / "release-pages.yml").read_text(encoding="utf-8")
        self.assertIn("branches: [main]", workflow)
        self.assertIn("pages: write", workflow)
        self.assertIn("id-token: write", workflow)
        self.assertIn("build_release.py --all-current", workflow)
        self.assertIn("publish_releases.py", workflow)
        self.assertIn("actions/configure-pages@v6", workflow)
        self.assertIn("actions/deploy-pages", workflow)
        self.assertIn("cache-dependency-path: requirements-dev.txt", workflow)


if __name__ == "__main__":
    unittest.main()
