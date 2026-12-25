"""The Java/Kotlin Maven and Gradle walkthrough on docs/java-maven-gradle.html.

Builds the page's pom.xml, gradle.properties, and build scripts in scratch
repositories, runs examples/release.sh the way the page does, and compares
the script output, version diff, CHANGELOG.md section, and Release body
with the page. Maven goals and the workflow tag checks run when mvn is on
PATH. gradle properties runs when Gradle 8 or newer is on PATH.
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
from pathlib import Path

from relnote import __version__
from relnote.__main__ import build_parser

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "docs" / "java-maven-gradle.html"
DOCS = ROOT / "docs"
SCRIPT = ROOT / "examples" / "release.sh"
CANONICAL = "https://loki-inu.github.io/relnote/java-maven-gradle.html"
TITLE = "Release a Maven or Gradle project from conventional commits — relnote"
HASH = re.compile(r"\(`[0-9a-f]{7,}`\)")
DATE = re.compile(r"\] - \d{4}-\d{2}-\d{2}")
DESCRIPTION = (
    "Changelog and GitHub release notes for a Java or Kotlin project built with "
    "Maven or Gradle. Bump pom.xml or gradle.properties, prepend CHANGELOG.md, "
    "and tag v1.2.3. The workflow uses actions/setup-java and notes from git."
)
OTHER_FLAGS = {"--oneline", "--follow-tags", "--verify-tag", "--notes-file", "--no-daemon"}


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


def _release_sh_lines(stdout: str) -> str:
    kept = []
    for line in stdout.splitlines():
        if not line.strip() or line.startswith("["):
            continue
        kept.append(line)
    return "\n".join(kept)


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


def _gradle_major() -> int | None:
    gradle = shutil.which("gradle")
    if gradle is None:
        return None
    result = subprocess.run(
        [gradle, "--version"], capture_output=True, text=True, check=False)
    match = re.search(r"Gradle (\d+)\.", result.stdout)
    if result.returncode != 0 or match is None:
        return None
    return int(match.group(1))


class JavaMavenGradlePageStaticTests(unittest.TestCase):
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
        self.assertIn('href="./"', visible)
        self.assertIn('href="changelog.html"', visible)
        self.assertIn('href="github-action.html"', visible)
        self.assertIn('href="ci.html"', visible)
        self.assertIn('href="monorepo.html"', visible)
        self.assertIn("actions/setup-java@v6", visible)
        self.assertIn("actions/checkout@v7", visible)
        self.assertIn("distribution: temurin", visible)
        self.assertIn('java-version: "21"', visible)
        self.assertIn("cache: maven", visible)
        self.assertIn("cache: gradle", visible)
        self.assertIn("fetch-depth: 0", visible)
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
        ):
            text = (DOCS / name).read_text(encoding="utf-8")
            self.assertIn("java-maven-gradle.html", text, name)
        sitemap = (DOCS / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn(f"<loc>{CANONICAL}</loc>", sitemap)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("java-maven-gradle.html", readme)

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
        for workflow_name in ("name: Maven release", "name: Gradle release"):
            workflow = _block_contains(workflow_name)
            self.assertIn("fetch-depth: 0", workflow)
            self.assertIn("actions/setup-java@v6", workflow)
            self.assertIn("actions/checkout@v7", workflow)
            self.assertIn(f"uses: loki-inu/relnote@v{__version__}", workflow)
            self.assertIn("--notes-file", workflow)
            self.assertIn("--verify-tag", workflow)
            self.assertNotIn("id-token:", workflow)
        maven = _block_contains("name: Maven release")
        gradle = _block_contains("name: Gradle release")
        self.assertLess(maven.index("mvn -B verify"), maven.index("gh release create"))
        self.assertLess(maven.index("Tag matches pom.xml"), maven.index("mvn -B verify"))
        self.assertLess(gradle.index("./gradlew test --no-daemon"), gradle.index("gh release create"))
        self.assertLess(
            gradle.index("Tag matches gradle.properties"),
            gradle.index("./gradlew test --no-daemon"),
        )


class _RepoMixin:
    def _env(self, **extra: str) -> dict[str, str]:
        return {
            **os.environ,
            "RELNOTE": f"{sys.executable} -m relnote",
            "PYTHONPATH": str(ROOT),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": str(self.gitconfig),
            "GIT_AUTHOR_NAME": "Ada Lovelace",
            "GIT_AUTHOR_EMAIL": "ada@example.com",
            "GIT_COMMITTER_NAME": "Ada Lovelace",
            "GIT_COMMITTER_EMAIL": "ada@example.com",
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


def _history(snippet: str) -> list[str]:
    return _block_contains(snippet).splitlines()[1:]


@unittest.skipIf(shutil.which("bash") is None or shutil.which("mvn") is None,
                 "bash and mvn needed")
class MavenPageTests(_RepoMixin, unittest.TestCase):
    def setUp(self) -> None:
        self._init(
            {"pom.xml": _block_contains("<name>demo</name>") + "\n"},
            _history("git log --oneline v1.2.0..HEAD\ndocs: document mvn verify"),
        )

    def tearDown(self) -> None:
        self._cleanup()

    def test_bump_file_rejects_pom_xml(self) -> None:
        result = self._run_release("--bump-file", "pom.xml")
        self.assertEqual(result.returncode, 1)
        self.assertIn("release.sh: no version line found in pom.xml", result.stderr)
        self.assertIn("<version>1.2.0</version>", (self.repo / "pom.xml").read_text(encoding="utf-8"))
        status = subprocess.run(
            ["git", "status", "--porcelain"], cwd=self.repo, env=self._env(),
            capture_output=True, text=True, check=True).stdout
        self.assertEqual(status, "")

    def test_release_output_diff_changelog_and_notes_match_page(self) -> None:
        block = _block_contains("bash release.sh --exec 'mvn")
        result = self._run_release("--exec", _exec_arg(block))
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertIn("BUILD SUCCESS", result.stdout)
        self.assertEqual(
            _release_sh_lines(result.stdout),
            _block_contains("exec: mvn -B").strip(),
        )
        self.assertEqual(
            _changed_lines(self.repo, "pom.xml", self._env()),
            _block_contains("-  <version>1.2.0</version>").splitlines(),
        )
        self.assertFalse((self.repo / "pom.xml.versionsBackup").exists())
        status = subprocess.run(
            ["git", "status", "--porcelain"], cwd=self.repo, env=self._env(),
            capture_output=True, text=True, check=True).stdout
        self.assertEqual(status, "")
        text = (self.repo / "CHANGELOG.md").read_text(encoding="utf-8")
        section = text[text.index("## [v1.3.0]"):]
        self.assertEqual(
            _mask(section),
            _mask(_block_contains("document mvn verify (`fd5de33`) — Ada Lovelace\n\n**Full changelog:**")),
        )
        self.assertNotIn("chore(release)", section)
        notes = subprocess.run(
            [sys.executable, "-m", "relnote"],
            cwd=self.repo, env=self._env(), capture_output=True, text=True, check=False)
        self.assertEqual(notes.returncode, 0, notes.stderr)
        self.assertEqual(
            _mask(notes.stdout),
            _mask(_block_contains("document mvn verify (`fd5de33`) — Ada Lovelace\n\n---")),
        )
        self.assertNotIn("chore(release)", notes.stdout)
        verified = subprocess.run(
            ["mvn", "-B", "verify"],
            cwd=self.repo, env=self._env(), capture_output=True, text=True, check=False)
        self.assertEqual(verified.returncode, 0, verified.stdout + verified.stderr)

    def test_tag_check_step(self) -> None:
        block = _block_contains("bash release.sh --exec 'mvn")
        self.assertEqual(self._run_release("--exec", _exec_arg(block)).returncode, 0)
        script = _tag_check_script(
            "name: Maven release",
            "- name: Tag matches pom.xml",
            "      - run: mvn -B verify",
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
        self.assertIn("::error::tag v1.4.0 but pom.xml says 1.3.0", stale.stdout)

    def test_backup_pom_is_created_without_the_flag(self) -> None:
        command = _block_contains(
            "versions-maven-plugin:2.23.0:set -DnewVersion=1.3.0"
        ).split()
        bare = [part for part in command if part != "-DgenerateBackupPoms=false"]
        with tempfile.TemporaryDirectory() as tmp:
            pom = Path(tmp) / "pom.xml"
            pom.write_text(_block_contains("<name>demo</name>") + "\n", encoding="utf-8")
            result = subprocess.run(
                bare, cwd=tmp, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue((Path(tmp) / "pom.xml.versionsBackup").is_file())

    def test_revision_property_commands(self) -> None:
        pom = _block_contains("<revision>1.2.0</revision>") + "\n"
        set_cmd = _block_contains(
            "versions-maven-plugin:2.23.0:set -DnewVersion=1.3.0"
        ).split()
        prop_cmd = _block_contains("versions-maven-plugin:2.23.0:set-property").split()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pom.xml"
            path.write_text(pom, encoding="utf-8")
            result = subprocess.run(set_cmd, cwd=tmp, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            text = path.read_text(encoding="utf-8")
            self.assertIn("<version>1.3.0</version>", text)
            self.assertIn("<revision>1.2.0</revision>", text)
            self.assertNotIn("${revision}", text)
            path.write_text(pom, encoding="utf-8")
            result = subprocess.run(prop_cmd, cwd=tmp, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            text = path.read_text(encoding="utf-8")
            self.assertIn("<version>${revision}</version>", text)
            self.assertIn("<revision>1.3.0</revision>", text)
            evaluated = subprocess.run(
                ["mvn", "-q", "-DforceStdout", "help:evaluate", "-Dexpression=project.version"],
                cwd=tmp, capture_output=True, text=True, check=False)
            self.assertEqual(evaluated.returncode, 0, evaluated.stderr)
            self.assertEqual(evaluated.stdout.strip(), "1.3.0")


@unittest.skipIf(shutil.which("bash") is None, "bash needed")
class GradlePageTests(_RepoMixin, unittest.TestCase):
    def setUp(self) -> None:
        self._init(
            {
                "gradle.properties": next(b + "\n" for b in _blocks() if b == "version=1.2.0"),
                "settings.gradle.kts": _block_contains('rootProject.name = "demo"') + "\n",
                "build.gradle.kts": next(
                    b + "\n" for b in _blocks()
                    if b.startswith("plugins {") and 'version = "' not in b
                ),
            },
            _history("git log --oneline v1.2.0..HEAD\ndocs: document the test task"),
        )

    def tearDown(self) -> None:
        self._cleanup()

    def test_bump_file_rejects_gradle_properties(self) -> None:
        result = self._run_release("--bump-file", "gradle.properties")
        self.assertEqual(result.returncode, 1)
        self.assertIn("release.sh: no version line found in gradle.properties", result.stderr)
        self.assertEqual(
            (self.repo / "gradle.properties").read_text(encoding="utf-8").splitlines()[0],
            "version=1.2.0",
        )

    def test_release_output_diff_changelog_and_notes_match_page(self) -> None:
        block = _block_contains("bash release.sh --exec 'python3")
        result = self._run_release("--exec", _exec_arg(block))
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(result.stdout.strip(), _block_contains("exec: python3 - ").strip())
        self.assertEqual(
            _changed_lines(self.repo, "gradle.properties", self._env()),
            _block_contains("-version=1.2.0").splitlines(),
        )
        status = subprocess.run(
            ["git", "status", "--porcelain"], cwd=self.repo, env=self._env(),
            capture_output=True, text=True, check=True).stdout
        self.assertEqual(status, "")
        text = (self.repo / "CHANGELOG.md").read_text(encoding="utf-8")
        section = text[text.index("## [v1.3.0]"):]
        self.assertEqual(
            _mask(section),
            _mask(_block_contains(
                "document the test task (`5f12d25`) — Ada Lovelace\n\n**Full changelog:**"
            )),
        )
        notes = subprocess.run(
            [sys.executable, "-m", "relnote"],
            cwd=self.repo, env=self._env(), capture_output=True, text=True, check=False)
        self.assertEqual(notes.returncode, 0, notes.stderr)
        self.assertEqual(
            _mask(notes.stdout),
            _mask(_block_contains("document the test task (`5f12d25`) — Ada Lovelace\n\n---")),
        )
        self.assertNotIn("chore(release)", notes.stdout)

    def test_tag_check_step(self) -> None:
        block = _block_contains("bash release.sh --exec 'python3")
        self.assertEqual(self._run_release("--exec", _exec_arg(block)).returncode, 0)
        script = _tag_check_script(
            "name: Gradle release",
            "- name: Tag matches gradle.properties",
            "      - run: ./gradlew test --no-daemon",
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
        self.assertIn("::error::tag v1.4.0 but gradle.properties says 1.3.0", stale.stdout)

    @unittest.skipIf(_gradle_major() is None or _gradle_major() < 8, "Gradle 8+ needed")
    def test_gradle_properties_reads_version_unless_the_build_script_sets_it(self) -> None:
        def version_line() -> str:
            result = subprocess.run(
                ["gradle", "properties", "--no-daemon"],
                cwd=self.repo, env=self._env(), capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            lines = [line for line in result.stdout.splitlines() if line.startswith("version:")]
            self.assertEqual(len(lines), 1, result.stdout)
            return lines[0]

        self.assertEqual(version_line(), "version: 1.2.0")
        script = self.repo / "build.gradle.kts"
        script.write_text(script.read_text(encoding="utf-8") + '\nversion = "9.9.9"\n', encoding="utf-8")
        self.assertEqual(version_line(), "version: 9.9.9")


@unittest.skipIf(shutil.which("bash") is None, "bash needed")
class GradleBuildScriptTests(_RepoMixin, unittest.TestCase):
    def setUp(self) -> None:
        self._init(
            {
                "build.gradle.kts": next(
                    b + "\n" for b in _blocks()
                    if b.startswith("plugins {") and 'version = "1.2.0"' in b
                ),
            },
            ["feat: add a health endpoint"],
        )

    def tearDown(self) -> None:
        self._cleanup()

    def test_bump_file_kts_matches_page(self) -> None:
        result = self._run_release("--bump-file", "build.gradle.kts")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), _block_contains("bump: build.gradle.kts ->").strip())
        self.assertEqual(
            _changed_lines(self.repo, "build.gradle.kts", self._env()),
            _block_contains('-version = "1.2.0"').splitlines(),
        )

    def test_double_quoted_groovy_matches_and_single_quotes_do_not(self) -> None:
        groovy = self.repo / "build.gradle"
        groovy.write_text(
            next(b + "\n" for b in _blocks() if b == 'version = "1.2.0"'),
            encoding="utf-8", newline="\n")
        self._git(["add", "build.gradle"])
        self._git(["commit", "-m", "chore: track the groovy build"])
        # That commit is after v1.2.0 along with the feat, so the next tag is still v1.3.0.
        result = self._run_release("--bump-file", "build.gradle")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(result.stdout.strip(), _block_contains("bump: build.gradle ->").strip())
        self.assertEqual(
            _changed_lines(self.repo, "build.gradle", self._env()),
            _block_contains('-version = "1.2.0"').splitlines(),
        )

    def test_single_quotes_are_rejected(self) -> None:
        path = self.repo / "build.gradle"
        path.write_text("version = '1.2.0'\n", encoding="utf-8", newline="\n")
        self._git(["add", "build.gradle"])
        self._git(["commit", "-m", "chore: try single quotes"])
        result = self._run_release("--bump-file", "build.gradle")
        self.assertEqual(result.returncode, 1)
        self.assertIn("release.sh: no version line found in build.gradle", result.stderr)
        self.assertIn("version = '1.2.0'", path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
