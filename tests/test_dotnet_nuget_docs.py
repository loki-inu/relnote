"""The .NET / NuGet walkthrough on docs/dotnet-nuget.html.

Builds the page's Demo.csproj in a scratch repository, runs examples/release.sh
the way the page does, and compares the script output, version diff,
CHANGELOG.md section, PackageReleaseNotes.txt, and Release body with the
page. dotnet pack, nuspec releaseNotes, and the version-property cases run
when a .NET SDK 10 or newer is on PATH.
"""

from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
import zipfile
from pathlib import Path

from relnote import __version__
from relnote.__main__ import build_parser

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "docs" / "dotnet-nuget.html"
DOCS = ROOT / "docs"
SCRIPT = ROOT / "examples" / "release.sh"
CANONICAL = "https://loki-inu.github.io/relnote/dotnet-nuget.html"
TITLE = "Release a .NET NuGet package from conventional commits — relnote"
HASH = re.compile(r"\(`[0-9a-f]{7,}`\)")
DATE = re.compile(r"\] - \d{4}-\d{2}-\d{2}")
DESCRIPTION = (
    "Changelog and GitHub release notes for a .NET project. Bump the Version "
    "element, write PackageReleaseNotes from the changelog, tag v1.2.3, and "
    "pack with dotnet pack. The workflow uses actions/setup-dotnet and notes from git."
)
OTHER_FLAGS = {
    "--oneline",
    "--follow-tags",
    "--verify-tag",
    "--notes-file",
    "--source",
    "--api-key",
}


def _blocks() -> list[str]:
    text = html.unescape(PAGE.read_text(encoding="utf-8"))
    return [html.unescape(b) for b in re.findall(r"<pre><code>(.*?)</code></pre>", text, re.S)]


def _block_contains(snippet: str) -> str:
    matches = [b for b in _blocks() if snippet in b]
    if len(matches) != 1:
        raise AssertionError(f"{snippet!r} matched {len(matches)} blocks in {PAGE.name}")
    return matches[0]


def _mask(text: str) -> str:
    return DATE.sub("] - DATE", HASH.sub("(`HASH`)", text)).strip()


def _exec_arg(block: str) -> str:
    marker = "--exec '"
    start = block.index(marker) + len(marker)
    end = block.rindex("'")
    return block[start:end]


def _tag_check_script(workflow_start: str, step_name: str, next_step: str) -> str:
    workflow = _block_contains(workflow_start)
    tail = workflow.split(step_name, 1)[1]
    script = tail.split("        run: |\n", 1)[1].split(next_step, 1)[0]
    return textwrap.dedent(script)


def _changed_lines(repo: Path, path: str, env: dict[str, str]) -> list[str]:
    diff = subprocess.run(
        ["git", "diff", "-U0", "HEAD~1", "--", path],
        cwd=repo, env=env, capture_output=True, text=True, check=True).stdout
    return [line for line in diff.splitlines()
            if line[:1] in "+-" and not line.startswith(("+++", "---"))]


def _dotnet_major() -> int | None:
    dotnet = shutil.which("dotnet")
    if dotnet is None:
        return None
    result = subprocess.run(
        [dotnet, "--version"], capture_output=True, text=True, check=False)
    match = re.match(r"(\d+)\.", result.stdout.strip())
    if result.returncode != 0 or match is None:
        return None
    return int(match.group(1))


def _history(snippet: str) -> list[str]:
    return _block_contains(snippet).splitlines()[1:]


class DotnetNugetPageStaticTests(unittest.TestCase):
    def test_page_exists(self) -> None:
        self.assertTrue(PAGE.is_file(), f"missing {PAGE}")

    def test_canonical_title_and_description(self) -> None:
        text = PAGE.read_text(encoding="utf-8")
        self.assertIn(f"<title>{TITLE}</title>", text)
        self.assertIn(f'<link rel="canonical" href="{CANONICAL}">', text)
        self.assertIn(f'<meta property="og:url" content="{CANONICAL}">', text)
        self.assertIn(f'<meta property="og:title" content="{TITLE}">', text)
        self.assertIn(f'<meta name="twitter:title" content="{TITLE}">', text)
        self.assertIn(f'<meta name="description" content="{DESCRIPTION}">', text)
        self.assertIn(f'<meta property="og:description" content="{DESCRIPTION}">', text)
        self.assertIn(f'<meta name="twitter:description" content="{DESCRIPTION}">', text)
        self.assertIn('"@type": "HowTo"', text)
        self.assertIn('"@type": "FAQPage"', text)
        self.assertIn('"@type": "BreadcrumbList"', text)
        visible = html.unescape(text)
        for href in (
            'href="./"',
            'href="changelog.html"',
            'href="github-action.html"',
            'href="ci.html"',
            'href="next-version.html"',
            'href="windows.html"',
            'href="bitbucket-azure-devops.html"',
            'href="monorepo.html"',
            'href="java-maven-gradle.html"',
            'href="npm-package.html"',
        ):
            self.assertIn(href, visible)
        self.assertIn("actions/setup-dotnet@v6", visible)
        self.assertIn("actions/checkout@v7", visible)
        self.assertIn('dotnet-version: "10.0.405"', visible)
        self.assertIn("fetch-depth: 0", visible)
        self.assertIn("packages.lock.json", visible)
        self.assertIn("MSB4184", visible)
        self.assertIn("Demo.1.2.0-beta.nupkg", visible)
        self.assertIn("Demo.9.9.9.nupkg", visible)
        self.assertIn("Demo.3.4.5.nupkg", visible)
        self.assertIn("Demo.4.5.6.nupkg", visible)
        self.assertIn("Your package was pushed.", visible)
        self.assertIn("NUGET_API_KEY", visible)
        self.assertIn("https://api.nuget.org/v3/index.json", visible)
        self.assertIn("https://learn.microsoft.com/en-us/nuget/nuget-org/trusted-publishing", visible)
        self.assertIn("missing a readme", visible)
        self.assertIn("working tree has uncommitted changes", visible)
        self.assertIn("no version line found in Demo.csproj", visible)
        lowered = visible.lower()
        for banned in (
            "chatgpt",
            "as an ai",
            "language model",
            "written by ai",
            "generated by ai",
            "ai-generated",
        ):
            self.assertNotIn(banned, lowered)
        self.assertIsNone(re.search(r"\bbot\b", lowered))

    def test_linked_from_sitemap_llms_index_and_ecosystem_pages(self) -> None:
        for name in (
            "sitemap.xml",
            "llms.txt",
            "index.html",
            "npm-package.html",
            "python-package.html",
            "rust-crate.html",
            "go-module.html",
            "ruby-gem.html",
            "java-maven-gradle.html",
        ):
            text = (DOCS / name).read_text(encoding="utf-8")
            self.assertIn("dotnet-nuget.html", text, name)
        sitemap = (DOCS / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn(f"<loc>{CANONICAL}</loc>", sitemap)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("dotnet-nuget.html", readme)
        llms = (DOCS / "llms.txt").read_text(encoding="utf-8")
        self.assertIn(CANONICAL, llms)

    def test_version_matches_package(self) -> None:
        text = PAGE.read_text(encoding="utf-8")
        self.assertIn(f"loki-inu/relnote/v{__version__}/examples/release.sh", text)
        self.assertIn(f"loki-inu/relnote@v{__version__}", text)
        self.assertNotIn("loki-inu/relnote@v0.3.10", text)

    def test_flags_are_real(self) -> None:
        text = html.unescape(PAGE.read_text(encoding="utf-8"))
        visible = re.sub(r"<style>.*?</style>", "", text, flags=re.S)
        visible = re.sub(r"<script type=\"application/ld\+json\">.*?</script>", "", visible, flags=re.S)
        flags = set(re.findall(r"--[a-zA-Z][a-zA-Z0-9-]*", visible))
        relnote = set()
        for action in build_parser()._actions:
            relnote.update(action.option_strings)
        help_text = subprocess.run(
            ["bash", str(SCRIPT), "--help"],
            capture_output=True, text=True, check=True).stdout
        script = SCRIPT.read_text(encoding="utf-8")
        for flag in ("--next-version", "--changelog", "--changelog-title", "--quiet"):
            self.assertIn(flag, script)
            self.assertIn(flag, text)
        for flag in sorted(flags):
            self.assertTrue(
                flag in relnote or flag in help_text or flag in OTHER_FLAGS,
                flag,
            )
        workflow = _block_contains("name: NuGet release")
        self.assertIn("fetch-depth: 0", workflow)
        self.assertIn("actions/setup-dotnet@v6", workflow)
        self.assertIn("actions/checkout@v7", workflow)
        self.assertIn(f"uses: loki-inu/relnote@v{__version__}", workflow)
        self.assertIn("--notes-file", workflow)
        self.assertIn("--verify-tag", workflow)
        self.assertNotIn("id-token:", workflow)
        self.assertLess(workflow.index("dotnet pack -c Release"), workflow.index("gh release create"))
        self.assertLess(workflow.index("Tag matches Demo.csproj"), workflow.index("dotnet pack -c Release"))


class _RepoMixin:
    def _env(self, **extra: str) -> dict[str, str]:
        return {
            **os.environ,
            "RELNOTE": f"{sys.executable} -m relnote",
            "PYTHONPATH": str(ROOT),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": str(self.gitconfig),
            "GIT_AUTHOR_NAME": "Demo",
            "GIT_AUTHOR_EMAIL": "demo@example.com",
            "GIT_COMMITTER_NAME": "Demo",
            "GIT_COMMITTER_EMAIL": "demo@example.com",
            "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
            "DOTNET_NOLOGO": "1",
            **extra,
        }

    def _git(self, args: list[str], repo: Path | None = None) -> None:
        result = subprocess.run(
            ["git", "-c", "commit.gpgsign=false", *args],
            cwd=repo or self.repo,
            env=self._env(),
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            raise AssertionError(
                f"git {args} failed ({result.returncode}): {result.stderr or result.stdout}"
            )

    def _init(self, files: dict[str, str], subjects_newest_first: list[str]) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.repo = base / "repo"
        self.repo.mkdir()
        self.gitconfig = base / "gitconfig"
        self.gitconfig.write_text("", encoding="utf-8")
        self._git(["init", "--initial-branch=main"])
        self._git(["remote", "add", "origin", "https://github.com/you/demo.git"])
        for name, contents in files.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(contents, encoding="utf-8", newline="\n")
        self._git(["add", "."])
        self._git(["commit", "-m", "feat: first release"])
        self._git(["tag", "-a", "v1.2.0", "-m", "v1.2.0"])
        for subject in reversed(subjects_newest_first):
            self._git(["commit", "--allow-empty", "-m", subject])

    def _cleanup(self) -> None:
        self._tmp.cleanup()

    def _run_release(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(SCRIPT), *args],
            cwd=self.repo, env=self._env(), capture_output=True, text=True, check=False)


def _project_files() -> dict[str, str]:
    return {
        "Demo.csproj": _block_contains("<PackageId>Demo</PackageId>") + "\n",
        "PackageReleaseNotes.txt": "previous notes\n",
    }


@unittest.skipIf(shutil.which("bash") is None, "bash needed")
class DotnetReleaseScriptTests(_RepoMixin, unittest.TestCase):
    def setUp(self) -> None:
        self._init(
            _project_files(),
            _history("git log --oneline v1.2.0..HEAD\nfeat: add a health endpoint"),
        )

    def tearDown(self) -> None:
        self._cleanup()

    def test_bump_file_rejects_csproj(self) -> None:
        result = self._run_release("--bump-file", "Demo.csproj")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        shown = _block_contains("no version line found in Demo.csproj")
        self.assertEqual(
            (result.stdout.strip() + "\n" + result.stderr.strip()),
            shown.strip(),
        )
        self.assertIn("<Version>1.2.0</Version>", (self.repo / "Demo.csproj").read_text(encoding="utf-8"))
        self.assertFalse((self.repo / "CHANGELOG.md").exists())
        status = subprocess.run(
            ["git", "status", "--porcelain"], cwd=self.repo, env=self._env(),
            capture_output=True, text=True, check=True).stdout
        self.assertEqual(status, "")

    def test_dry_run_changes_nothing(self) -> None:
        block = _block_contains("bash release.sh --exec 'python3")
        result = self._run_release("--dry-run", "--exec", _exec_arg(block))
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertIn("next: v1.3.0", result.stdout)
        self.assertIn("exec: python3 - ", result.stdout)
        self.assertIn("<Version>1.2.0</Version>", (self.repo / "Demo.csproj").read_text(encoding="utf-8"))
        self.assertEqual((self.repo / "PackageReleaseNotes.txt").read_text(encoding="utf-8"), "previous notes\n")
        self.assertFalse((self.repo / "CHANGELOG.md").exists())

    def test_release_output_diff_changelog_and_notes_match_page(self) -> None:
        (self.repo / "bin").mkdir()
        (self.repo / "bin" / "extra").write_text("x", encoding="utf-8")
        block = _block_contains("bash release.sh --exec 'python3")
        result = self._run_release("--exec", _exec_arg(block))
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(result.stdout.strip(), _block_contains("exec: python3 - ").strip())
        self.assertEqual(
            _changed_lines(self.repo, "Demo.csproj", self._env()),
            _block_contains("-    <Version>1.2.0</Version>").splitlines(),
        )
        text = (self.repo / "CHANGELOG.md").read_text(encoding="utf-8")
        section = text[text.index("## [v1.3.0]"):]
        self.assertEqual(
            _mask(section),
            _mask(_block_contains(
                "document dotnet pack (`7d2de51`) — Demo\n\n**Full changelog:**"
            )),
        )
        notes_file = (self.repo / "PackageReleaseNotes.txt").read_text(encoding="utf-8")
        self.assertEqual(notes_file.strip(), section.strip())
        self.assertTrue(notes_file.endswith("\n"))
        self.assertFalse(notes_file.endswith("\n\n"))
        self.assertNotIn("chore(release)", section)
        notes = subprocess.run(
            [sys.executable, "-m", "relnote"],
            cwd=self.repo, env=self._env(), capture_output=True, text=True, check=False)
        self.assertEqual(notes.returncode, 0, notes.stderr)
        self.assertEqual(
            _mask(notes.stdout),
            _mask(_block_contains("document dotnet pack (`7d2de51`) — Demo\n\n---")),
        )
        self.assertNotIn("chore(release)", notes.stdout)
        tracked = subprocess.run(
            ["git", "ls-files"], cwd=self.repo, env=self._env(),
            capture_output=True, text=True, check=True).stdout.splitlines()
        self.assertNotIn("bin/extra", tracked)
        status = subprocess.run(
            ["git", "status", "--porcelain"], cwd=self.repo, env=self._env(),
            capture_output=True, text=True, check=True).stdout
        self.assertIn("?? bin/", status)

    def test_dirty_tree_is_refused(self) -> None:
        path = self.repo / "Demo.csproj"
        path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        result = self._run_release()
        self.assertEqual(result.returncode, 1)
        self.assertIn(
            "working tree has uncommitted changes; commit or stash them first",
            result.stderr,
        )

    def test_tag_check_step(self) -> None:
        block = _block_contains("bash release.sh --exec 'python3")
        self.assertEqual(self._run_release("--exec", _exec_arg(block)).returncode, 0)
        script = _tag_check_script(
            "name: NuGet release",
            "- name: Tag matches Demo.csproj",
            "      - run: dotnet pack -c Release",
        )

        def check(ref: str) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                ["bash", "-e", "-c", script],
                cwd=self.repo,
                env=self._env(GITHUB_REF_NAME=ref),
                capture_output=True,
                text=True,
                check=False,
            )

        ok = check("v1.3.0")
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        stale = check("v1.4.0")
        self.assertEqual(stale.returncode, 1)
        self.assertIn("::error::tag v1.4.0 but Demo.csproj says 1.3.0", stale.stdout)

        prefixed = self.repo / "Demo.csproj"
        prefixed.write_text(
            prefixed.read_text(encoding="utf-8").replace(
                "<Version>1.3.0</Version>",
                "<VersionPrefix>1.3.0</VersionPrefix>",
            ),
            encoding="utf-8",
        )
        missed = check("v1.3.0")
        self.assertEqual(missed.returncode, 1, missed.stdout + missed.stderr)
        self.assertNotIn("says 1.3.0", missed.stdout)


def _pack(directory: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = {
        **os.environ,
        "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
        "DOTNET_NOLOGO": "1",
    }
    return subprocess.run(
        ["dotnet", "pack", "-c", "Release", "--nologo", "-o", str(directory / "out"), *args],
        cwd=directory, env=env, capture_output=True, text=True, check=False)


def _nupkg_names(directory: Path) -> list[str]:
    return sorted(path.name for path in (directory / "out").glob("*.nupkg"))


def _write_project(directory: Path, inner: str, props: str | None = None) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "Demo.csproj").write_text(
        "<Project Sdk=\"Microsoft.NET.Sdk\">\n"
        "  <PropertyGroup>\n"
        "    <TargetFramework>net10.0</TargetFramework>\n"
        f"{inner}"
        "    <PackageId>Demo</PackageId>\n"
        "  </PropertyGroup>\n"
        "</Project>\n",
        encoding="utf-8",
        newline="\n",
    )
    if props is not None:
        (directory / "Directory.Build.props").write_text(props, encoding="utf-8", newline="\n")


@unittest.skipIf(_dotnet_major() is None or _dotnet_major() < 10, ".NET SDK 10+ needed")
class DotnetPackTests(_RepoMixin, unittest.TestCase):
    def setUp(self) -> None:
        self._init(
            _project_files(),
            _history("git log --oneline v1.2.0..HEAD\nfeat: add a health endpoint"),
        )

    def tearDown(self) -> None:
        self._cleanup()

    def _release(self) -> None:
        block = _block_contains("bash release.sh --exec 'python3")
        result = self._run_release("--exec", _exec_arg(block))
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)

    def test_pack_nuspec_matches_the_changelog_section(self) -> None:
        self._release()
        result = subprocess.run(
            ["dotnet", "pack", "-c", "Release"],
            cwd=self.repo, env=self._env(), capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        combined = result.stdout + result.stderr
        self.assertIn("The package Demo.1.3.0 is missing a readme.", combined)
        self.assertIn("Successfully created package", combined)
        nupkg = self.repo / "bin" / "Release" / "Demo.1.3.0.nupkg"
        self.assertTrue(nupkg.is_file(), combined)
        self.assertTrue((self.repo / "bin" / "Release" / "net10.0" / "Demo.dll").is_file())
        with zipfile.ZipFile(nupkg) as package:
            nuspec = package.read("Demo.nuspec").decode("utf-8")
        self.assertIn("<id>Demo</id>", nuspec)
        self.assertIn("<version>1.3.0</version>", nuspec)
        self.assertIn("<authors>Demo</authors>", nuspec)
        self.assertIn("<description>A small example package</description>", nuspec)
        self.assertIn('<repository type="git"', nuspec)
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, env=self._env(),
            capture_output=True, text=True, check=True).stdout.strip()
        self.assertIn(f'commit="{head}"', nuspec)
        match = re.search(r"<releaseNotes>(.*)</releaseNotes>", nuspec, re.S)
        self.assertIsNotNone(match)
        section = (self.repo / "PackageReleaseNotes.txt").read_text(encoding="utf-8")
        self.assertEqual(match.group(1).strip(), section.strip())
        bare = subprocess.run(
            ["dotnet", "test", "-c", "Release"],
            cwd=self.repo, env=self._env(), capture_output=True, text=True, check=False)
        self.assertEqual(bare.returncode, 0, bare.stdout + bare.stderr)
        self.assertNotIn("Passed!", bare.stdout + bare.stderr)

    def test_missing_notes_file_fails(self) -> None:
        self._release()
        (self.repo / "PackageReleaseNotes.txt").unlink()
        result = subprocess.run(
            ["dotnet", "pack", "-c", "Release"],
            cwd=self.repo, env=self._env(), capture_output=True, text=True, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("MSB4184", result.stdout + result.stderr)
        self.assertIn("Could not find file", result.stdout + result.stderr)
        self.assertIn("PackageReleaseNotes.txt", result.stdout + result.stderr)

    def test_version_properties_match_the_page(self) -> None:
        cases = {
            "prefix": (
                "    <VersionPrefix>1.2.0</VersionPrefix>\n",
                ["Demo.1.2.0.nupkg"],
            ),
            "suffix": (
                "    <VersionPrefix>1.2.0</VersionPrefix>\n"
                "    <VersionSuffix>beta</VersionSuffix>\n",
                ["Demo.1.2.0-beta.nupkg"],
            ),
            "version-wins": (
                "    <VersionPrefix>9.9.9</VersionPrefix>\n"
                "    <Version>1.2.0</Version>\n",
                ["Demo.1.2.0.nupkg"],
            ),
            "package-version": (
                "    <Version>1.2.0</Version>\n"
                "    <PackageVersion>9.9.9</PackageVersion>\n",
                ["Demo.9.9.9.nupkg"],
            ),
        }
        root = Path(self._tmp.name)
        for name, (inner, expected) in cases.items():
            directory = root / name
            _write_project(directory, inner)
            result = _pack(directory, str(directory / "Demo.csproj"))
            self.assertEqual(result.returncode, 0, name + result.stdout + result.stderr)
            self.assertEqual(_nupkg_names(directory), expected, name)
        package_version = root / "package-version"
        probed = subprocess.run(
            ["dotnet", "msbuild", "Demo.csproj", "-getProperty:Version", "-nologo"],
            cwd=package_version, capture_output=True, text=True, check=False)
        self.assertEqual(probed.returncode, 0, probed.stdout + probed.stderr)
        self.assertEqual(probed.stdout.strip(), "1.2.0")

        props = root / "props"
        _write_project(
            props,
            "",
            "<Project>\n  <PropertyGroup>\n    <Version>1.2.0</Version>\n"
            "  </PropertyGroup>\n</Project>\n",
        )
        result = _pack(props, str(props / "Demo.csproj"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(_nupkg_names(props), ["Demo.1.2.0.nupkg"])

        override = root / "override"
        _write_project(
            override,
            "    <Version>3.4.5</Version>\n",
            "<Project>\n  <PropertyGroup>\n    <Version>1.2.0</Version>\n"
            "  </PropertyGroup>\n</Project>\n",
        )
        result = _pack(override, str(override / "Demo.csproj"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(_nupkg_names(override), ["Demo.3.4.5.nupkg"])

        default_config = root / "default-config"
        _write_project(default_config, "    <Version>1.2.0</Version>\n")
        result = subprocess.run(
            ["dotnet", "pack"],
            cwd=default_config,
            env={**os.environ, "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1"},
            capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((default_config / "bin" / "Release" / "Demo.1.2.0.nupkg").is_file())

        forced = root / "forced"
        _write_project(forced, "    <Version>1.2.0</Version>\n")
        result = subprocess.run(
            ["dotnet", "pack", "--version", "4.5.6", "-o", str(forced / "out")],
            cwd=forced,
            env={**os.environ, "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1"},
            capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(_nupkg_names(forced), ["Demo.4.5.6.nupkg"])

        omitted = root / "omitted"
        _write_project(omitted, "    <Version>1.2.0</Version>\n")
        result = _pack(omitted, str(omitted / "Demo.csproj"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        nupkg = next((omitted / "out").glob("*.nupkg"))
        with zipfile.ZipFile(nupkg) as package:
            nuspec = package.read("Demo.nuspec").decode("utf-8")
        self.assertIn("<authors>Demo</authors>", nuspec)
        self.assertIn("<description>Package Description</description>", nuspec)

    def test_nuget_push_to_a_folder(self) -> None:
        self._release()
        packed = subprocess.run(
            ["dotnet", "pack", "-c", "Release"],
            cwd=self.repo, env=self._env(), capture_output=True, text=True, check=False)
        self.assertEqual(packed.returncode, 0, packed.stdout + packed.stderr)
        feed = Path(self._tmp.name) / "feed"
        feed.mkdir()
        result = subprocess.run(
            ["dotnet", "nuget", "push", "bin/Release/Demo.1.3.0.nupkg", "--source", str(feed)],
            cwd=self.repo, env=self._env(), capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Your package was pushed.", result.stdout)
        self.assertTrue((feed / "Demo.1.3.0.nupkg").is_file())


if __name__ == "__main__":
    unittest.main()
