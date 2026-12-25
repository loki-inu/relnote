"""The Docker page, checked against the CLI.

Extracts every relnote invocation from docs/docker.html and parses it
with the real argument parser. Runs the notes command and the shallow
clone cases the page describes. Also checks the sitemap, llms.txt, the
index, and the CI page.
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
PAGE = ROOT / "docs" / "docker.html"
DOCS = ROOT / "docs"
CANONICAL = "https://loki-inu.github.io/relnote/docker.html"
TITLE = "Run relnote in Docker / containers — relnote"
DESCRIPTION = (
    "Run the prebuilt ghcr.io/loki-inu/relnote:0.3.9 image (linux/amd64 and "
    "linux/arm64). :latest and :0.3 follow this release; :edge tracks main. "
    "Or run relnote v0.3.9 from python:3.12-slim: install git, "
    "mount the repository, and set git safe.directory when the container user "
    "does not own the checkout. A shallow clone drops the previous tag, so the "
    "range starts at (start) and --next-version prints v0.1.0. Build the optional "
    "Dockerfile locally."
)
GHCR = "ghcr.io/loki-inu/relnote:0.3.9"


def _blocks() -> list[str]:
    text = PAGE.read_text(encoding="utf-8")
    return [html.unescape(b) for b in re.findall(r"<pre><code>(.*?)</code></pre>", text, re.S)]


def _invocations() -> list[list[str]]:
    """relnote argv lists from the code blocks, image name stripped."""
    found: list[list[str]] = []
    for block in _blocks():
        for raw in block.splitlines():
            line = raw.strip()
            if line.startswith("- "):
                line = line[2:].strip()
            if line.startswith("./relnote ") or line == "./relnote" or line.startswith("relnote "):
                argv = shlex.split(line)
                found.append(argv[1:])
                continue
            if line.startswith("docker run ") and "relnote-local " in line:
                parts = shlex.split(line)
                idx = parts.index("relnote-local")
                found.append(parts[idx + 1:])
                continue
            if line.startswith("docker run ") and f"{GHCR} " in line:
                parts = shlex.split(line)
                idx = parts.index(GHCR)
                found.append(parts[idx + 1:])
    return found


def _repo(path: Path) -> None:
    _git(["init", "--initial-branch=main"], path)
    _git(["config", "user.name", "Ada Lovelace"], path)
    _git(["config", "user.email", "ada@example.com"], path)
    (path / "README").write_text("hello\n", encoding="utf-8")
    _git(["add", "README"], path)
    _git(["commit", "-m", "feat: add readme"], path)
    _git(["tag", "v1.2.0"], path)
    (path / "README").write_text("hello\n\nmore\n", encoding="utf-8")
    _git(["add", "README"], path)
    _git(["commit", "-m", "fix: keep the readme"], path)
    _git(["tag", "v1.3.0"], path)


def _run(repo: Path, argv: list[str]) -> tuple[int, str, str]:
    previous = Path.cwd()
    os.chdir(repo)
    out = io.StringIO()
    err = io.StringIO()
    try:
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
    finally:
        os.chdir(previous)
    return code, out.getvalue(), err.getvalue()


class DockerPageTests(unittest.TestCase):
    def test_page_exists_and_metadata_matches(self) -> None:
        text = PAGE.read_text(encoding="utf-8")
        self.assertIn(f"<title>{TITLE}</title>", text)
        self.assertIn("<h1>Run relnote in Docker / containers</h1>", text)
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
        self.assertEqual(__version__, "0.3.9")
        self.assertIn(f"releases/download/v{__version__}/relnote", text)
        self.assertIn(f"releases/download/v{__version__}/SHA256SUMS", text)
        self.assertIn("Prebuilt image (GHCR)", text)
        self.assertIn(GHCR, text)
        self.assertIn("linux/amd64", text)
        self.assertIn("linux/arm64", text)
        self.assertIn("sha-b71d0ea", text)
        self.assertIn("ghcr.io/loki-inu/relnote:latest", text)
        self.assertIn("ghcr.io/loki-inu/relnote:0.3", text)
        self.assertIn("ghcr.io/loki-inu/relnote:edge", text)
        self.assertNotIn("next GitHub Release", text)
        self.assertIn("git config --system --add safe.directory '*'", text)
        self.assertNotIn("There is no published image.", text)
        self.assertNotIn("There is no published relnote image", text)

    def test_examples_cover_mount_ownership_history_and_ci(self) -> None:
        blocks = _blocks()
        ghcr, one_off, ownership, unshallow, dockerfile, build, as_user, gitlab, azure = blocks
        self.assertIn(f'docker run --rm -v "$PWD":/repo -w /repo {GHCR}', ghcr)
        self.assertIn(f"{GHCR} --version", ghcr)
        self.assertIn(f"{GHCR} --no-bots --output notes.md --quiet", ghcr)
        self.assertIn("python:3.12-slim", one_off)
        self.assertIn('-v "$PWD":/repo', one_off)
        self.assertIn("-w /repo", one_off)
        self.assertIn("apt-get install -y --no-install-recommends git ca-certificates curl", one_off)
        self.assertIn("git config --global --add safe.directory /repo", one_off)
        self.assertIn('grep " relnote$" /tmp/SHA256SUMS | (cd /tmp && sha256sum -c -)', one_off)
        self.assertIn("install -m 755 /tmp/relnote /usr/local/bin/relnote", one_off)
        self.assertIn("detected dubious ownership in repository at '/repo'", ownership)
        self.assertIn("git config --global --add safe.directory /repo", ownership)
        self.assertIn('git rev-parse --is-shallow-repository', unshallow)
        self.assertIn("git fetch --unshallow", unshallow)
        self.assertIn("git fetch --tags --force", unshallow)
        self.assertIn("FROM python:3.12-slim", dockerfile)
        self.assertIn('ENTRYPOINT ["relnote"]', dockerfile)
        self.assertIn("git config --global --add safe.directory /repo", dockerfile)
        self.assertIn("docker build -t relnote-local .", build)
        self.assertIn('--user "$(id -u):$(id -g)"', as_user)
        self.assertIn("image: python:3.12-slim", gitlab)
        self.assertIn("GIT_DEPTH: 0", gitlab)
        self.assertIn('git config --global --add safe.directory "$CI_PROJECT_DIR"', gitlab)
        self.assertIn("container: python:3.12", azure)
        self.assertIn("fetchDepth: 0", azure)
        self.assertIn("fetchTags: true", azure)
        self.assertIn('git config --global --add safe.directory "$(Build.SourcesDirectory)"', azure)
        text = PAGE.read_text(encoding="utf-8")
        self.assertIn("relnote: not a git repository (or any parent)", text)
        self.assertIn("fetch-depth: 0", text)
        self.assertIn("clone.depth: full", text)
        self.assertIn("python:3.12-slim", text)
        self.assertIn("ci.html", text)
        self.assertIn("bitbucket-azure-devops.html", text)
        self.assertIn("github-action.html", text)
        self.assertIn("single-file.html", text)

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
        self.assertIsNone(re.search(r"\bbot\b", text))
        self.assertIsNone(re.search(r"\bai\b", text))
        # The flag is the only place the letters "bots" appear.
        self.assertEqual(text.count("bots"), text.count("--no-bots"))

    def test_linked_from_sitemap_llms_index_and_ci(self) -> None:
        for name in ("sitemap.xml", "llms.txt", "index.html", "ci.html"):
            text = (DOCS / name).read_text(encoding="utf-8")
            self.assertIn("docker.html", text, name)
        sitemap = (DOCS / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn(f"<loc>{CANONICAL}</loc>", sitemap)
        self.assertIn("<lastmod>2026-12-04</lastmod>", sitemap)
        llms = (DOCS / "llms.txt").read_text(encoding="utf-8")
        self.assertIn(CANONICAL, llms)
        start = llms.lower().find("## docker and other containers")
        end = llms.lower().find("## bitbucket pipelines and azure devops")
        self.assertGreater(start, 0)
        self.assertGreater(end, start)
        section = llms.lower()[start:end]
        self.assertIn("safe.directory", section)
        self.assertIn("ghcr.io/loki-inu/relnote:0.3.9", section)
        self.assertIn("ghcr.io/loki-inu/relnote:latest", llms)
        self.assertIn(":0.3", section)
        self.assertIn(":edge", section)
        self.assertIn("linux/amd64", section)
        self.assertIn("linux/arm64", section)
        self.assertNotIn("no published relnote image", section)
        self.assertIsNone(re.search(r"\bbot\b", section))
        self.assertIsNone(re.search(r"\bai\b", section))
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(GHCR, readme)
        self.assertIn("mash relnote", readme)
        self.assertIn("https://mash.pkgx.sh/loki-inu/relnote", readme)
        single = (DOCS / "single-file.html").read_text(encoding="utf-8")
        self.assertIn("mash relnote", single)
        self.assertIn("mash loki-inu/relnote", single)
        self.assertIn("https://mash.pkgx.sh/u/loki-inu/relnote", single)
        ci = (DOCS / "ci.html").read_text(encoding="utf-8")
        self.assertIn(GHCR, ci)
        self.assertIn("docker.html", ci)
        self.assertIn("mash relnote", llms)
        self.assertIn(GHCR, llms)

    def test_commands_match_the_cli(self) -> None:
        parser = build_parser()
        invocations = _invocations()
        self.assertEqual(
            invocations,
            [
                ["--version"],
                ["--no-bots", "--output", "notes.md", "--quiet"],
                ["--version"],
                ["--no-bots", "--output", "notes.md", "--quiet"],
                ["--version"],
                ["--no-bots", "--output", "notes.md", "--quiet"],
                ["--no-bots", "--output", "notes.md", "--quiet"],
                ["--version"],
                ["--no-bots", "--output", "notes.md", "--quiet"],
                ["--version"],
                ["--until", "$BUILD_SOURCEBRANCHNAME", "--output", "RELEASE_NOTES.md", "--quiet"],
            ],
        )
        for argv in invocations:
            if argv == ["--version"]:
                with redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as caught:
                    parser.parse_args(argv)
                self.assertEqual(caught.exception.code, 0)
                continue
            args = parser.parse_args(argv)
            self.assertTrue(args.quiet)
            self.assertTrue(args.no_bots or args.until == "$BUILD_SOURCEBRANCHNAME")
            if args.output == "notes.md":
                self.assertTrue(args.no_bots)
                self.assertEqual(args.until, "HEAD")
            else:
                self.assertEqual(args.output, "RELEASE_NOTES.md")
                self.assertEqual(args.until, "$BUILD_SOURCEBRANCHNAME")
                self.assertFalse(args.no_bots)

    def test_notes_command_writes_the_tagged_range(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _repo(repo)
            code, out, err = _run(repo, ["--no-bots", "--output", "notes.md", "--quiet"])
            self.assertEqual(code, 0, err)
            self.assertEqual(out, "")
            notes = (repo / "notes.md").read_text(encoding="utf-8")
            self.assertIn("keep the readme", notes)
            self.assertNotIn("add readme", notes)
            self.assertIn("`v1.2.0` → `v1.3.0`", notes)

    def test_shallow_clone_matches_the_page(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            origin = Path(tmp) / "origin"
            origin.mkdir()
            _repo(origin)
            tipped = Path(tmp) / "tipped"
            _git(["clone", "--depth", "1", f"file://{origin}", str(tipped)], Path(tmp))
            code, out, err = _run(tipped, [])
            self.assertEqual(code, 0, err)
            self.assertIn("`v1.3.0`", out)
            self.assertIn("(start)", out)
            self.assertNotIn("v1.2.0", out)
            code, out, err = _run(tipped, ["--next-version"])
            self.assertEqual(code, 0, err)
            self.assertEqual(out.strip(), "v0.1.0")

            bare = Path(tmp) / "notags"
            _git(
                ["clone", "--depth", "1", "--no-tags", f"file://{origin}", str(bare)],
                Path(tmp),
            )
            code, out, err = _run(bare, [])
            self.assertEqual(code, 0, err)
            self.assertIn("(start)", out)
            self.assertIn("`HEAD`", out)
            self.assertNotIn("v1.2.0", out)
            self.assertNotIn("v1.3.0", out)
            code, out, err = _run(bare, ["--next-version"])
            self.assertEqual(code, 0, err)
            self.assertEqual(out.strip(), "v0.1.0")
