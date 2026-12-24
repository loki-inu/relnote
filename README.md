# relnote

[![relnote on OSSDrop](https://ossdrop.com/badge/relnote)](https://ossdrop.com/tool/relnote)

Also listed in [awesome-release-management](https://github.com/miguelsalva/awesome-release-management) (Changelog Generators), [awesome-cli-apps-in-a-csv](https://github.com/toolleeo/awesome-cli-apps-in-a-csv) (git), [awesome-efficient-devtools](https://github.com/ejboy/awesome-efficient-devtools) (Fast CLI Tools), [git-extra-commands](https://github.com/unixorn/git-extra-commands) (External Git Utilities), [awesome-docs](https://github.com/testthedocs/awesome-docs) (GitHub Actions), [awesome-cli-tui-software](https://github.com/lgaggini/awesome-cli-tui-software) (git), [awesome-github](https://github.com/fffaraz/awesome-github) (Git), [awesome-utils-dev](https://github.com/pegaltier/awesome-utils-dev/blob/master/utils-coding/utils-git.md) (Git), [awesome-devops](https://github.com/frimik/awesome-devops) (Command Line and Tooling), [awesome-versioning](https://github.com/quad/awesome-versioning) (Tools), [awesome-gh-extensions](https://github.com/myzkey/awesome-gh-extensions) (auto-updated gh CLI extensions, via [gh-relnote](https://github.com/loki-inu/gh-relnote)), [scoop.sh](https://scoop.sh/#/apps?q=relnote&o=false) app search (Windows, via [loki-inu/scoop-bucket](https://github.com/loki-inu/scoop-bucket)), [conda-forge](https://anaconda.org/conda-forge/relnote) ([feedstock](https://github.com/conda-forge/relnote-feedstock); also on [prefix.dev](https://prefix.dev/channels/conda-forge/packages/relnote)), and [pkgx mash](https://mash.pkgx.sh/loki-inu/relnote).

Turn a git range into clean GitHub release notes. [Try it in the browser](https://loki-inu.github.io/relnote/playground.html).

```bash
python3 -m relnote
```

```markdown
## What's changed

### Breaking

- replace JSON store with SQLite (`a11a11a`) — Ada Lovelace, Sam Rivera
  - BREAKING CHANGE: harbor dump --json now writes NDJSON.

### Features

- **cli:** add harbor sync --dry-run (`b22b22b`) — Ada Lovelace
- import Netscape bookmark files (`c33c33c`) — Grace Hopper

### Fixes

- do not drop tags that contain commas (`d44d44d`) — Ada Lovelace
- **parser:** accept single-quoted hrefs (`e55e55e`) — Sam Rivera, Grace Hopper

### Other

- **docs:** document the XBEL importer (`f66f66f`) — Grace Hopper
- **refactor:** split store module from cli (`333cccc`) — Ada Lovelace
- Initial floating-window layout for the TUI (`555eeee`) — Sam Rivera

---

Range: `v0.9.0` → `v1.0.0`.

_3 commit(s) omitted (bots or secret-looking subjects)._
```

Synthetic example from a fake commit list for a fictional CLI called harbor — not taken from any real repository. See [samples/example-output.md](samples/example-output.md).

## Compared to `gh`, git-cliff, and swapnanil/relnotes

relnote is a stdlib Python changelog CLI (and GitHub Action) for offline conventional-commit release notes: no GitHub API, no config file. It groups commits into Features, Fixes, and Breaking.

Keep using `gh release create --generate-notes` when you want GitHub's official, PR-linked notes. Use [git-cliff](https://git-cliff.org/) when you want a full changelog file, Tera templates, and a config. Coming from git-cliff and only need a Release body plus one CHANGELOG section? See the [git-cliff alternative](https://loki-inu.github.io/relnote/git-cliff-alternative.html).

[swapnanil/relnotes](https://github.com/swapnanil/relnotes) is another stdlib Python conventional-commit notes CLI. Pick relnote for the GitHub Action and zero-config CI (`--quiet` / `--output`); pick that CLI if you want an optional `.relnotes.toml` or inferred semver bump.

Docs: https://loki-inu.github.io/relnote/ · Compare: https://loki-inu.github.io/relnote/compare.html · GitLab CI / Jenkins / any CI: https://loki-inu.github.io/relnote/ci.html · Gitea / Forgejo (including Codeberg): https://loki-inu.github.io/relnote/gitea-forgejo.html · pre-commit / git hooks: https://loki-inu.github.io/relnote/pre-commit.html · Monorepo (per-package tags): https://loki-inu.github.io/relnote/monorepo.html · Windows / PowerShell: https://loki-inu.github.io/relnote/windows.html · OSSDrop: https://ossdrop.com/tool/relnote

## Install

Python 3.11+, git on PATH, no third-party packages.

### Single file (no pip, no clone)

Each GitHub Release ships `relnote`, a self-contained Python [zipapp](https://docs.python.org/3/library/zipapp.html). Download it, make it executable, done:

```bash
mkdir -p ~/.local/bin
curl -fsSL -o ~/.local/bin/relnote https://github.com/loki-inu/relnote/releases/latest/download/relnote
chmod +x ~/.local/bin/relnote
relnote --version   # relnote 0.3.8
```

Pin a version with `releases/download/v0.3.8/relnote` instead of `releases/latest/download/relnote`. The same release has `SHA256SUMS` to check the download, and `relnote.pyz` (identical bytes) for `python relnote.pyz` on Windows:

```bash
curl -fsSL -O https://github.com/loki-inu/relnote/releases/download/v0.3.8/SHA256SUMS
grep ' relnote$' SHA256SUMS | sha256sum -c -
```

See [single-file install](https://loki-inu.github.io/relnote/single-file.html) for SHA256 checks, Windows (`relnote.pyz`), and mise. For GitLab CI, Jenkins, or any other CI, see [the CI page](https://loki-inu.github.io/relnote/ci.html). To build the file yourself: `python3 scripts/build_zipapp.py` writes `dist/relnote`, `dist/relnote.pyz`, and `dist/SHA256SUMS`.

With [mise](https://mise.jdx.dev/) the same file installs through the GitHub backend:

```bash
mise use -g 'github:loki-inu/relnote[bin=relnote]'
```

### Docker (GHCR)

Prebuilt multi-arch image (`linux/amd64` and `linux/arm64`) at `ghcr.io/loki-inu/relnote`. Pullable without a registry login. Live tags right now: `edge` (tracks `main`) and `sha-7758566`. Semver tags and `:latest` are published starting on the next GitHub Release. Details, including `safe.directory` and full history: [Docker](https://loki-inu.github.io/relnote/docker.html).

```bash
docker run --rm -v "$PWD":/repo -w /repo ghcr.io/loki-inu/relnote:edge
```

The image entrypoint is `relnote`. Pass flags after the image name (`--version`, `--no-bots --output notes.md --quiet`). With no extra arguments the container prints `relnote --help`.

### pkgx mash

Listed at [mash.pkgx.sh/loki-inu/relnote](https://mash.pkgx.sh/loki-inu/relnote). Needs [mash](https://mash.pkgx.sh) and [pkgx](https://pkgx.sh). mash's docs accept the short name or the namespaced form:

```bash
mash relnote
# or
mash loki-inu/relnote
```

The indexed script downloads the v0.3.8 `relnote.pyz` and checks SHA-256 `49a485a39a7f6642e5677177784d5c24e6fb8734a8f17a33a715b12bb9195a69`. Extra arguments are relnote flags (`mash relnote --version`).

### Other ways

From a checkout of this repository:

```bash
python3 -m relnote --help
```

Or install the `relnote` console script from GitHub ([optional download on itch.io](https://loki-inu.itch.io/relnote)):

```bash
pip install git+https://github.com/loki-inu/relnote.git
relnote --help
```

With Homebrew on macOS or Linux ([loki-inu/homebrew-tap](https://github.com/loki-inu/homebrew-tap)):

```bash
brew install loki-inu/tap/relnote
```

With [pixi](https://pixi.sh) or conda from [conda-forge](https://anaconda.org/conda-forge/relnote) (any OS; pulls in Python and git for you):

```bash
pixi global install relnote
# or
conda install -c conda-forge relnote
```

On Windows with [Scoop](https://scoop.sh) ([loki-inu/scoop-bucket](https://github.com/loki-inu/scoop-bucket); needs Python 3.11+):

```powershell
scoop bucket add loki-inu https://github.com/loki-inu/scoop-bucket
scoop install loki-inu/relnote
```

In PowerShell, write files with `relnote --output notes.md` rather than `>` (Windows PowerShell 5.1 redirects as UTF-16). See [Windows and PowerShell](https://loki-inu.github.io/relnote/windows.html).

If you use the GitHub CLI, install it as a `gh` extension ([gh-relnote](https://github.com/loki-inu/gh-relnote)), which can also create the release:

```bash
gh extension install loki-inu/gh-relnote
gh relnote
gh relnote create v1.3.0 --draft
```

## Why not git log

Conventional commits already have the grouping; relnote just prints a Release body. stdlib-only, no config file. `git log v1.2.0..v1.3.0` is the same range as `relnote --since v1.2.0 --until v1.3.0`, as a flat list. When `HEAD` is the latest tag, `relnote` with no flags covers the previous tag through that tag. Guide: [Generate a changelog from git tags](https://loki-inu.github.io/relnote/changelog-from-git-tags.html).

## What it does

Reads the current repository, from the latest tag (or `--since <ref>`) to `HEAD`, and prints a GitHub Release body:

- **Features** — `feat` / `feat(scope)`
- **Fixes** — `fix` / `fix(scope)`
- **Breaking** — `feat!`, `fix!`, any `type!`, or a `BREAKING CHANGE:` / `BREAKING-CHANGE:` footer
- **Other** — `docs`, `chore`, `refactor`, and anything that is not a conventional commit

Merge commits are omitted by default. So are `chore(release): v1.4.0` commits (the commit that cuts a release, e.g. from `examples/release.sh`), so notes generated on the tag push do not list it under Other; `--include-release-commits` keeps them. `Co-authored-by` trailers are listed; names are not invented. Subjects that look like tokens or keys are dropped, never printed.

## Examples

```bash
# latest tag → HEAD, GitHub markdown
python3 -m relnote

# explicit range
python3 -m relnote --since v1.2.0 --until v1.3.0

# cap length, hide dependabot / renovate / [bot]
python3 -m relnote --since v1.0.0 --max 25 --no-bots

# plain text
python3 -m relnote --format plain --include-merges

# write a file (still prints to stdout)
python3 -m relnote --output /tmp/notes.md

# CI: write a file, no stdout
python3 -m relnote --output notes.md --quiet

# keep CHANGELOG.md up to date (prepends "## [v1.3.0] - YYYY-MM-DD")
python3 -m relnote --since v1.2.0 --changelog CHANGELOG.md --changelog-title v1.3.0

# what should the next tag be? (feat → minor, fix → patch, breaking → major)
python3 -m relnote --next-version          # e.g. v1.4.0

# changelog section titled with the computed version
python3 -m relnote --changelog CHANGELOG.md --changelog-title "$(python3 -m relnote --next-version)"

# monorepo: one package's commits since its own tag (api/v1.2.0 → HEAD)
python3 -m relnote --path packages/api --tag-prefix api/v
python3 -m relnote --path packages/api --tag-prefix api/v --next-version   # api/v1.3.0

# another checkout
python3 relnote/__main__.py --repo /path/to/project
```

Paste stdout into a GitHub Release. If `origin` is a `github.com` remote, the footer includes a compare URL.

## Flags

| Flag | Default | Meaning |
| --- | --- | --- |
| `--since REF` | latest tag, or full history | start of the range |
| `--until REF` | `HEAD` | end of the range |
| `--format github\|plain` | `github` | markdown vs plain text |
| `--max N` | no cap | newest N commits after filters |
| `--exclude-merges` | on | skip merge commits |
| `--include-merges` | off | keep merge commits |
| `--no-bots` | off | drop dependabot, renovate, `[bot]` |
| `--include-release-commits` | off | keep `chore(release): …` commits (left out by default, from v0.3.3) |
| `--path DIR` | whole repo | only commits touching DIR; repeat for several (monorepos) |
| `--tag-prefix PREFIX` | any tag | only tags starting with PREFIX (e.g. `api/v`, `web@`) count for the default `--since` and `--next-version` |
| `--next-version` | off | print the next semver tag instead of notes |
| `--repo PATH` | `.` | git working tree |
| `--output FILE` | off | also write notes to FILE (UTF-8); still print to stdout unless `--quiet` |
| `--changelog FILE` | off | prepend a `## [TITLE] - DATE` section to FILE (created with a `# Changelog` header if missing) |
| `--changelog-title TITLE` | `--until` if not `HEAD`; the tag on `HEAD` if there is one (v0.3.4+); else `Unreleased` | section title for `--changelog` |
| `--date YYYY-MM-DD` | today (UTC) | section date for `--changelog` |
| `--quiet` / `-q` | off | with `--output` or `--changelog`, do not print notes to stdout |
| `--help` | | this explanation |
| `--version` | | print `relnote 0.3.8` |

Exit `1` if the path is not a git repo, a ref does not exist, nothing remains after filters, `--output` / `--changelog` points at a missing parent directory, the changelog already has a section with that title, or `--next-version` finds a base tag that is not `x.y.z`. Exit `2` if `--quiet` is set without `--output` or `--changelog`.

If `--until` (default `HEAD`) is itself tagged, the default range starts at the tag before it, so running relnote right after `git tag v1.4.0` (or in a tag-push workflow) gives that release's notes. From v0.3.4 the range line and compare link then end at that tag (`v1.3.0...v1.4.0`) instead of `HEAD`, so a Release body stays correct after `main` moves on.

### Next version

`--next-version` reads the same range and prints one line: the previous tag bumped by the commits in it. Any breaking change (`type!:` or a `BREAKING CHANGE:` footer) bumps major, any `feat` bumps minor, anything else bumps patch. While the major version is `0`, a breaking change bumps minor. The `v` (and any `--tag-prefix`) is kept; with no previous tag it prints `v0.1.0`. relnote never creates the tag.

### Monorepos

`--path packages/api` keeps only commits that touch that directory (repeat `--path` for more). `--tag-prefix api/v` makes the default range start at the newest `api/v*` tag instead of the newest tag of any package. Together they give per-package notes, changelog sections, and next versions from one repo. Guide with tag conventions and a GitHub Actions matrix: [Release notes for a monorepo](https://loki-inu.github.io/relnote/monorepo.html).

### CHANGELOG.md

`--changelog` writes the same grouped notes into a file shaped like [Keep a Changelog](https://keepachangelog.com/en/1.1.0/): a `## [title] - YYYY-MM-DD` section. The headings are Breaking, Features, Fixes, and Other, not Added, Changed, Deprecated, Removed, Fixed, and Security. There is no flag to rename them. Guide: [Keep a Changelog](https://loki-inu.github.io/relnote/keep-a-changelog.html). A Release body template (Highlights, Breaking changes, Features, Fixes, Upgrade notes) is the [release notes template](https://loki-inu.github.io/relnote/release-notes-template.html). The new section goes above the newest `## ` entry; your header and older entries stay byte-for-byte the same. Running it twice for the same title is refused, so a re-run in CI cannot duplicate a release. From v0.3.5, when `origin` is a `github.com` remote, the squash-merge reference `(#41)` in each changelog bullet becomes a link to that pull request (GitHub autolinks `#41` in a Release body but not in a Markdown file); stdout keeps the short form.

Squash-merging PRs with Conventional Commits titles? Each PR is already one commit like `feat(api): add paging (#41)`, so relnote gives grouped notes with no labels or API: [Release notes from squash-merged PR titles](https://loki-inu.github.io/relnote/squash-merge.html).

### One-command local release (standard-version style)

[`examples/release.sh`](examples/release.sh) does what `npx standard-version` did, with no Node: picks the next version, bumps `package.json` / `pyproject.toml` / `Cargo.toml` (`--bump-file`), prepends `CHANGELOG.md`, commits `chore(release): vX.Y.Z` and creates an annotated tag. `--dry-run`, `--release-as`, `--skip-commit`, `--skip-tag`, `--tag-prefix`, and `--exec CMD` (run a command such as `cargo update --workspace` before the commit; tracked files it changes are committed too). Nothing is pushed. Guide: [standard-version alternative](https://loki-inu.github.io/relnote/standard-version-alternative.html).

Want the release-please result (version bump, CHANGELOG.md, tag, GitHub Release) without a release PR waiting in your PR list? Run the same script from a one-button `workflow_dispatch` job: [release-please alternative without a release PR](https://loki-inu.github.io/relnote/release-please-alternative.html). From v0.3.6, a version `--changelog-title` such as `v1.4.0` on an untagged `HEAD` makes the CHANGELOG.md compare link end at that tag, so `release.sh` no longer writes `...HEAD` there.

Replacing `semantic-release` without putting Node in the release pipeline? Same job, Node-free tooling (zipapp + `release.sh`): [semantic-release alternative without npm/Node](https://loki-inu.github.io/relnote/semantic-release-alternative.html).

Replacing `conventional-changelog` and commitizen (changelog plugins and commit prompts) without Node plugins for the release tooling? The same zipapp and `release.sh` write CHANGELOG.md, an optional version bump, and a tag offline: [conventional-changelog / commitizen alternative](https://loki-inu.github.io/relnote/conventional-changelog-alternative.html).

Replacing [Commitizen](https://commitizen-tools.github.io/commitizen/) (commitizen-tools/commitizen: `cz commit`, `cz bump`, `cz changelog`, `cz check`, config in `.cz.toml` or `[tool.commitizen]` in `pyproject.toml`) when the commits are already conventional? [commitizen alternative](https://loki-inu.github.io/relnote/commitizen-alternative.html) writes the Release body offline and prepends one CHANGELOG.md section. `relnote --next-version` prints the next tag. `examples/release.sh --bump-file pyproject.toml` bumps the first version line, commits, and tags. It does not prompt, lint commit messages, read `version_files`, or compute pre-releases.

Replacing [git-cliff](https://git-cliff.org/) (Rust binary, `cliff.toml`, Tera templates that rebuild CHANGELOG.md from history) with an offline Release body, one Keep a Changelog section, and bump/tag via `release.sh`? [git-cliff alternative](https://loki-inu.github.io/relnote/git-cliff-alternative.html).

Replacing [Changesets](https://github.com/changesets/changesets) in a monorepo (`.changeset/*.md` files, Version Packages PR, Node) with per-package notes, `package.json` bump, CHANGELOG.md, and `api@1.4.0` tags straight from scoped conventional commits? [Changesets alternative](https://loki-inu.github.io/relnote/changesets-alternative.html).

Replacing [Release Drafter](https://github.com/release-drafter/release-drafter) (draft GitHub releases from pull request labels in `.github/release-drafter.yml`) when commits are already conventional? [Release Drafter alternative](https://loki-inu.github.io/relnote/release-drafter-alternative.html) writes the Release body offline, with no labels and no config file. The tag-push draft and the `workflow_dispatch` publish job are the ones on the [GitHub Action guide](https://loki-inu.github.io/relnote/github-action.html).

Replacing [auto-changelog](https://github.com/cookpete/auto-changelog) (npm package, changelog rebuilt from semver tags, Handlebars templates, default commit-limit 3) when commits are already conventional? [auto-changelog alternative](https://loki-inu.github.io/relnote/auto-changelog-alternative.html) writes the Release body offline and prepends one CHANGELOG.md section. Older entries stay. No Node package for the notes.

Replacing [github-changelog-generator](https://github.com/github-changelog-generator/github-changelog-generator) (Ruby gem `github_changelog_generator`, changelog rebuilt from GitHub tags, issues, and pull requests, token for the API rate limit) when commits are already conventional? [github-changelog-generator alternative](https://loki-inu.github.io/relnote/github-changelog-generator-alternative.html) writes the Release body offline and prepends one CHANGELOG.md section. Older entries stay. No Ruby gem and no token for the notes.

Replacing [towncrier](https://github.com/twisted/towncrier) (Python package: a news fragment file per change, config in `towncrier.toml` or `pyproject.toml`, used by Twisted, pytest, pip, BuildBot, and attrs) when commits are already conventional? [towncrier alternative](https://loki-inu.github.io/relnote/towncrier-alternative.html) writes the Release body offline and prepends one CHANGELOG.md section. Older entries stay. No news fragment files.

Releasing a Python package? [Release a Python package from conventional commits](https://loki-inu.github.io/relnote/python-package.html) bumps `version` in `pyproject.toml`, prepends CHANGELOG.md, and tags with `release.sh`, then a tag-push workflow checks the tag against `pyproject.toml`, builds, uploads to PyPI with trusted publishing, and creates the GitHub Release with relnote notes.

Releasing a Rust crate? [Release a Rust crate from conventional commits](https://loki-inu.github.io/relnote/rust-crate.html) bumps `version` in `Cargo.toml`, syncs `Cargo.lock` with `release.sh --exec "cargo update --workspace"`, prepends CHANGELOG.md, and tags; a tag-push workflow checks the tag against `Cargo.toml`, publishes with `cargo publish --locked` through crates.io trusted publishing, and creates the GitHub Release with relnote notes.

Releasing an npm package? [Release an npm package from conventional commits](https://loki-inu.github.io/relnote/npm-package.html) bumps `version` in `package.json`, syncs `package-lock.json` with `release.sh --exec "npm install --package-lock-only --ignore-scripts --silent"`, prepends CHANGELOG.md, and tags; a tag-push workflow checks the tag against `package.json`, runs `npm ci` / `npm test`, publishes with npm trusted publishing, and creates the GitHub Release with relnote notes.

Releasing a Go module? [Release notes for a Go module from git tags](https://loki-inu.github.io/relnote/go-module.html) writes the GitHub Release body from conventional commits between two tags (`v1.2.0..v1.3.0`). The version is the tag; for v2 and later the module path in `go.mod` ends in `/vN`. A tag-push workflow uses the relnote action. GoReleaser can take the same notes with `--release-notes`.

Releasing a Ruby gem? [Release a Ruby gem from conventional commits](https://loki-inu.github.io/relnote/ruby-gem.html) bumps a `version = "..."` line that the gemspec loads, prepends CHANGELOG.md, and tags with `release.sh`. `gem build` writes the `.gem`. A tag-push workflow checks the tag against the gemspec, publishes with RubyGems trusted publishing (`rubygems/release-gem`, which runs `rake release`), and creates the GitHub Release with relnote notes.

Releasing a Java or Kotlin project with Maven or Gradle? [Release a Maven or Gradle project from conventional commits](https://loki-inu.github.io/relnote/java-maven-gradle.html) bumps `pom.xml` with `versions:set`, or the `version=` line in `gradle.properties`, prepends CHANGELOG.md, and tags with `release.sh`. A tag-push workflow uses `actions/setup-java`, checks the tag, and creates the GitHub Release with relnote notes.

Releasing a .NET library or NuGet package? [Release a .NET NuGet package from conventional commits](https://loki-inu.github.io/relnote/dotnet-nuget.html) rewrites the `Version` element, writes `PackageReleaseNotes` from the new CHANGELOG.md section, and tags with `release.sh`. A tag-push workflow uses `actions/setup-dotnet`, checks the tag, runs `dotnet pack`, and creates the GitHub Release with relnote notes.

```sh
./release.sh --dry-run --bump-file package.json
./release.sh --bump-file package.json && git push --follow-tags
```

## GitHub Action

Use this repository from another workflow. Pin `loki-inu/relnote@v0.3.8` (any tag from v0.3.3 loads; v0.3.4 names a tag-push range after the pushed tag, so the compare link ends at `v1.4.0` instead of `HEAD`). In v0.1.1–v0.3.2, `action.yml` had an unquoted `: ` in an input description, and the runner refuses to load it ("Mapping values are not allowed in this context"); v0.3.3 fixes that, and CI now runs the action itself on Linux and Windows. The CLI in those tags is fine.

```yaml
name: Release notes

on:
  workflow_dispatch:

jobs:
  notes:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - id: relnote
        uses: loki-inu/relnote@v0.3.8
      - name: Print notes
        env:
          NEXT: ${{ steps.relnote.outputs.next-version }}
          NOTES: ${{ steps.relnote.outputs.notes }}
        run: |
          echo "next: $NEXT"
          printf '%s\n' "$NOTES"
```

Optional inputs: `since`, `until`, `max`, `format` (default `github`), `no-bots` (default `true`), `repo`, `changelog` (path to prepend a section to, from v0.2.0), `changelog-title`, `path` (one directory per line, from v0.3.1), `tag-prefix`, `include-release-commits` (default `false`, from v0.3.3), `fail-on-empty` (default `false`, from v0.3.3). Outputs: `notes`, `next-version` (from v0.3.1; empty if the base tag is not semver), and `has-changes` (from v0.3.3).

**Nothing to release is not an error.** From v0.3.3, when there are no new commits after the filters (for example a monorepo package untouched since its last tag), the step succeeds with `has-changes` = `false` and empty `notes` and `next-version`, and writes no changelog section. Gate the release steps on it, or set `fail-on-empty: true` to fail as before. Real errors (unknown ref, not a git repo) still fail the step.

```yaml
      - id: relnote
        uses: loki-inu/relnote@v0.3.8
        with:
          path: packages/api
          tag-prefix: api/v
      - if: steps.relnote.outputs.has-changes == 'true'
        run: gh release create "$TAG" --notes "$NOTES"
        env:
          GH_TOKEN: ${{ github.token }}
          TAG: ${{ steps.relnote.outputs.next-version }}
          NOTES: ${{ steps.relnote.outputs.notes }}
```

Pass outputs to `run:` steps through `env:` as above, not as `${{ … }}` inside the script: the notes contain backticks and commit subjects, which the shell would otherwise run.

A copy-paste workflow that opens a **draft** GitHub Release on tag push is in [examples/draft-release.yml](examples/draft-release.yml). Walkthrough (tag-push drafts, `has-changes` gating, monorepo matrix, CHANGELOG.md, FAQ): [GitHub Action guide](https://loki-inu.github.io/relnote/github-action.html).

Not on GitHub Actions? Download the single file and run it in GitLab CI, Jenkins, Buildkite, or CircleCI: [Release notes in GitLab CI, Jenkins or any CI](https://loki-inu.github.io/relnote/ci.html).

On Gitea or Forgejo, including Codeberg? [Release notes for Gitea and Forgejo](https://loki-inu.github.io/relnote/gitea-forgejo.html) writes the same file locally or in Gitea Actions / Forgejo Actions. Publish it with the releases API or with tea. A compare link is added only when `origin` is a `github.com` remote.

Want the notes from a git hook before the push? [Release notes with pre-commit / git hooks](https://loki-inu.github.io/relnote/pre-commit.html) runs `relnote` at `pre-push`. Exit 0 writes the notes. Exit 1 is an empty range, including a range whose only new commit is `chore(release): ...`. Exit 2 is `--quiet` without `--output` or `--changelog`, or an extra argument. There is no `--check` flag. `.pre-commit-hooks.yaml` is the pre-commit framework hook (`repo: https://github.com/loki-inu/relnote`); pin `rev: v0.3.8`. That tag contains the file. It is not in the v0.3.7 tag.

## What it is not

- Not a GitHub App. It does not create the Release or the tag, open a PR, or commit. `--next-version` only prints a suggestion. `--changelog` only edits the file on disk.
- Not a secret scanner for the tree. It only refuses to *print* commit subjects that look like tokens.
- Not a rewrite of your history and not a substitute for reading the diff.

## Licence and price

MIT. Copyright (c) 2026 loki-inu.

The useful core is here. A later paid band of **$9–15** (or free OSS plus Polar extras such as a workflow wrapper) is a listing decision, not part of this tree. No wallet, no signup, no checkout in this product.

