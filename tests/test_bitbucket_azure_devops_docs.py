"""The Bitbucket and Azure DevOps page, checked against the CLI.

Extracts every ./relnote line from docs/bitbucket-azure-devops.html and
parses it with the real argument parser. Runs the tag-range command
from that page in a temporary repository. Also checks the sitemap,
llms.txt, the index, and the CI page.
"""

from __future__ import annotations

import html
import io
import os
import re
import shlex
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from relnote import __version__
from relnote.__main__ import build_parser, main
from tests.test_output import _git

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "docs" / "bitbucket-azure-devops.html"
DOCS = ROOT / "docs"
CANONICAL = "https://loki-inu.github.io/relnote/bitbucket-azure-devops.html"
TITLE = "Release notes in Bitbucket Pipelines and Azure DevOps Pipelines — relnote"
DESCRIPTION = (
    "Run relnote v0.3.8 when a tag is pushed in Bitbucket Pipelines or "
    "Azure DevOps Pipelines. Download the zipapp, check SHA256SUMS, "
    "fetch full history and tags, and write RELEASE_NOTES.md with "
    "--until set to that tag. Publish the file as a pipeline artifact. "
    "Optionally upload it with the Bitbucket Downloads API or the "
    "GitHubRelease task."
)


def _blocks() -> list[str]:
    text = PAGE.read_text(encoding="utf-8")
    return [html.unescape(b) for b in re.findall(r"<pre><code>(.*?)</code></pre>", text, re.S)]


def _relnote_lines() -> list[str]:
    lines: list[str] = []
    for block in _blocks():
        for raw in block.splitlines():
            line = raw.strip()
            if line.startswith("- "):
                line = line[2:].strip()
            if line.startswith("./relnote"):
                lines.append(line)
    return lines


class BitbucketAzureDevOpsPageTests(unittest.TestCase):
    def test_page_exists_and_metadata_matches(self) -> None:
        text = PAGE.read_text(encoding="utf-8")
        self.assertIn(f"<title>{TITLE}</title>", text)
        self.assertIn("<h1>Release notes in Bitbucket Pipelines and Azure DevOps Pipelines</h1>", text)
        self.assertIn(f'<link rel="canonical" href="{CANONICAL}">', text)
        self.assertIn(f'<meta property="og:url" content="{CANONICAL}">', text)
        self.assertIn(f'<meta property="og:title" content="{TITLE}">', text)
        self.assertIn(f'<meta name="twitter:title" content="{TITLE}">', text)
        self.assertIn(f'<meta name="description" content="{DESCRIPTION}">', text)
        self.assertIn(f'<meta property="og:description" content="{DESCRIPTION}">', text)
        self.assertIn(f'<meta name="twitter:description" content="{DESCRIPTION}">', text)
        self.assertIn('"@type": "HowTo"', text)
        self.assertIn('"@type": "BreadcrumbList"', text)
        self.assertIn('href="./"', text)
        self.assertIn(f'"softwareVersion": "{__version__}"', text)
        self.assertEqual(__version__, "0.3.8")
        self.assertIn(f"releases/download/v{__version__}/relnote", text)
        self.assertIn(f"releases/download/v{__version__}/SHA256SUMS", text)

    def test_examples_use_documented_pipeline_mechanisms(self) -> None:
        blocks = _blocks()
        self.assertGreaterEqual(len(blocks), 3)
        bitbucket, downloads, azure, github_release = blocks
        self.assertIn("pipelines:", bitbucket)
        self.assertIn("tags:", bitbucket)
        self.assertIn("'v*':", bitbucket)
        self.assertIn("depth: full", bitbucket)
        self.assertIn("image: python:3.12", bitbucket)
        self.assertIn("artifacts:", bitbucket)
        self.assertIn("- RELEASE_NOTES.md", bitbucket)
        self.assertIn('./relnote --until "$BITBUCKET_TAG" --output RELEASE_NOTES.md --quiet', bitbucket)
        self.assertIn("files=@", downloads)
        self.assertIn("/downloads", downloads)
        self.assertIn("Authorization: Bearer ${DOWNLOADS_TOKEN}", downloads)
        self.assertIn("BITBUCKET_WORKSPACE", downloads)
        self.assertIn("BITBUCKET_REPO_SLUG", downloads)
        self.assertIn("pr: none", azure)
        self.assertIn("fetchDepth: 0", azure)
        self.assertIn("fetchTags: true", azure)
        self.assertIn("UsePythonVersion@0", azure)
        self.assertIn("versionSpec: '3.12'", azure)
        self.assertIn('./relnote --until "$BUILD_SOURCEBRANCHNAME" --output RELEASE_NOTES.md --quiet', azure)
        self.assertIn("publish: $(System.DefaultWorkingDirectory)/RELEASE_NOTES.md", azure)
        self.assertIn("artifact: RELEASE_NOTES", azure)
        self.assertIn("GitHubRelease@1", github_release)
        self.assertIn("releaseNotesSource: filePath", github_release)
        self.assertIn("releaseNotesFilePath: $(System.DefaultWorkingDirectory)/RELEASE_NOTES.md", github_release)
        self.assertIn("addChangeLog: false", github_release)
        self.assertIn("isDraft: true", github_release)
        self.assertIn("tagSource: gitTag", github_release)

    def test_no_ai_or_bot_wording(self) -> None:
        text = PAGE.read_text(encoding="utf-8").lower()
        for banned in (
            "chatgpt",
            "as an ai",
            "language model",
            "written by ai",
            "generated by ai",
            "ai-generated",
            "automated authorship",
        ):
            self.assertNotIn(banned, text)
        self.assertIsNone(re.search(r"\bbots?\b", text))
        self.assertIsNone(re.search(r"\bai\b", text))

    def test_linked_from_sitemap_llms_index_and_ci(self) -> None:
        for name in ("sitemap.xml", "llms.txt", "index.html", "ci.html"):
            text = (DOCS / name).read_text(encoding="utf-8")
            self.assertIn("bitbucket-azure-devops.html", text, name)
        sitemap = (DOCS / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn(f"<loc>{CANONICAL}</loc>", sitemap)
        llms = (DOCS / "llms.txt").read_text(encoding="utf-8")
        self.assertIn(CANONICAL, llms)
        start = llms.lower().find("## bitbucket pipelines and azure devops")
        end = llms.lower().find("## gitea and forgejo")
        self.assertGreater(start, 0)
        self.assertGreater(end, start)
        section = llms.lower()[start:end]
        self.assertIsNone(re.search(r"\bbots?\b", section))
        self.assertIsNone(re.search(r"\bai\b", section))
        self.assertNotIn("automated authorship", section)

    def test_commands_match_the_cli(self) -> None:
        parser = build_parser()
        lines = _relnote_lines()
        self.assertCountEqual(
            lines,
            [
                "./relnote --version",
                './relnote --until "$BITBUCKET_TAG" --output RELEASE_NOTES.md --quiet',
                "./relnote --version",
                './relnote --until "$BUILD_SOURCEBRANCHNAME" --output RELEASE_NOTES.md --quiet',
            ],
        )
        for line in lines:
            argv = shlex.split(line)[1:]
            if argv == ["--version"]:
                with redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as caught:
                    parser.parse_args(argv)
                self.assertEqual(caught.exception.code, 0)
                continue
            args = parser.parse_args(argv)
            self.assertEqual(args.output, "RELEASE_NOTES.md")
            self.assertTrue(args.quiet)
            self.assertIn(args.until, ("$BITBUCKET_TAG", "$BUILD_SOURCEBRANCHNAME"))
            self.assertFalse(args.no_bots)

    def test_tag_range_command_writes_release_notes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _git(["init", "--initial-branch=main"], repo)
            _git(["config", "user.name", "Ada Lovelace"], repo)
            _git(["config", "user.email", "ada@example.com"], repo)
            (repo / "README").write_text("hello\n", encoding="utf-8")
            _git(["add", "README"], repo)
            _git(["commit", "-m", "feat: add readme"], repo)
            _git(["tag", "v1.2.0"], repo)
            (repo / "README").write_text("hello\n\nmore\n", encoding="utf-8")
            _git(["add", "README"], repo)
            _git(["commit", "-m", "fix: keep the readme"], repo)
            _git(["tag", "v1.3.0"], repo)
            previous = Path.cwd()
            os.chdir(repo)
            out = io.StringIO()
            err = io.StringIO()
            try:
                with redirect_stdout(out), redirect_stderr(err):
                    code = main(
                        ["--until", "v1.3.0", "--output", "RELEASE_NOTES.md", "--quiet"]
                    )
            finally:
                os.chdir(previous)
            self.assertEqual(code, 0, err.getvalue())
            self.assertEqual(out.getvalue(), "")
            notes = (repo / "RELEASE_NOTES.md").read_text(encoding="utf-8")
            self.assertIn("keep the readme", notes)
            self.assertNotIn("add readme", notes)
            self.assertIn("`v1.2.0` → `v1.3.0`", notes)
