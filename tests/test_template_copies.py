"""The files copied from luminare-dev/oss-template must stay byte-for-byte copies (one source of truth).

Run: python -m unittest discover -s tests -v

To update them: copy the files again from the template, then set SOURCE_COMMIT and the hashes
below. When a checkout of the template sits next to this repository (../oss-template), the copies
are also compared with the files of SOURCE_COMMIT there.
"""

from __future__ import annotations

import hashlib
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT.parent / "oss-template"
SOURCE_COMMIT = "770cb78ef236ad3ba77eb95850a13cd52804eed9"  # luminare-dev/oss-template#11, 2026-12-06
COPIES = {
    "scripts/forbidden_words.py": "affa3b2ea64bea3d5ec9148b2ac35aa90f763b9d904dec136a9004095a654b40",
    "scripts/set_byline.py": "7655a30b5d00ccdb88fa468e97055ffac8dcf74fa4c6c3f0695eb0af8787f0e1",
    "scripts/check_workflows.py": "3c0a075411d2f0e0143ab130be638d3de7ba3dedc2ce64af19d7f3afb664b247",
    "scripts/check_pr_title.py": "a20da7141a68c291c1c023fab0cd1fb077b718132beae5d69db187bd7322a71d",
    ".github/workflows/pr-title.yml": "9deabe304d43c7be9432e86665b7e266a62570eac97e4d551049ed69ba2d8c81",
    ".github/workflows/reusable-ci.yml": "9fe5b3220984ed97e7a0d25de48415d75d96938d87474e5a422c1132c3c4fc27",
    ".github/workflows/reusable-gitleaks.yml": "d227fde582d014a0ff91bb35078c70b6351f57ee267d960ae54e6501ddb54dbb",
    ".gitleaks.toml": "0e9a0915d0bc2636c6b59f8d0c8631fb64def2d9224f7c99b9e4709dc7d62d72",
}


def _template_file(rel: str) -> bytes | None:
    try:
        out = subprocess.run(["git", "-C", str(TEMPLATE), "show", f"{SOURCE_COMMIT}:{rel}"],
                             capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return out.stdout


class TestTemplateCopies(unittest.TestCase):
    def test_copies_match_the_pinned_hashes(self):
        for rel, want in COPIES.items():
            got = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
            self.assertEqual(got, want, f"{rel} differs from the template copy; copy it again instead of editing it")

    @unittest.skipUnless((TEMPLATE / ".git").exists(), "no ../oss-template checkout next to this repository")
    def test_copies_match_the_source_commit(self):
        if _template_file("README.md") is None:
            self.skipTest(f"../oss-template does not contain commit {SOURCE_COMMIT[:12]}")
        for rel in COPIES:
            self.assertEqual((ROOT / rel).read_bytes(), _template_file(rel), rel)

    @unittest.skipUnless((TEMPLATE / ".git").exists(), "no ../oss-template checkout next to this repository")
    def test_ci_caller_differs_from_the_template_only_in_the_test_command(self):
        template_ci = _template_file(".github/workflows/ci.yml")
        if template_ci is None:
            self.skipTest(f"../oss-template does not contain commit {SOURCE_COMMIT[:12]}")
        ours = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8").splitlines()
        extra = [i for i, line in enumerate(ours) if line.startswith("# From luminare-dev/oss-template")]
        start = ours.index("    with:")
        extra += range(start, start + 3)  # "with:", its comment and "test-command:"
        stripped = [line for i, line in enumerate(ours) if i not in extra]
        self.assertEqual(stripped, template_ci.decode("utf-8").splitlines())

    def test_ci_caller_keeps_the_job_ids_of_the_required_checks(self):
        # rulesets/main.json requires "ci / lint-test", "secrets / gitleaks" and "pr / pr-title".
        ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        pr = (ROOT / ".github/workflows/pr-title.yml").read_text(encoding="utf-8")
        self.assertRegex(ci, r"(?m)^  ci:\n    uses: \./\.github/workflows/reusable-ci\.yml$")
        self.assertRegex(ci, r"(?m)^  secrets:\n    uses: \./\.github/workflows/reusable-gitleaks\.yml$")
        self.assertRegex(pr, r"(?m)^  pr:\n    uses: \./\.github/workflows/reusable-ci\.yml$")


if __name__ == "__main__":
    unittest.main()
