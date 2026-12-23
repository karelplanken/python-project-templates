# TODO

- **Keep the system gitleaks until no project uses it.** pourbaix and
  histogram-plotting are on `v3.0.0` (betterleaks, built by prek), but
  six projects outside the template still call `/usr/local/bin/gitleaks`:
  var-py, fcc-coding-challenges, analyze-pptx, fcc-dcc-tool, snippets and
  simple-odmr. Their `check-versions-sync` hook runs `gitleaks version` on
  every commit and their `just check-secrets` calls the binary, so
  removing it breaks committing there. fcc-coding-challenges drops it
  once it's linked to the template; the others aren't migrated. Only
  when none of them is still worked on: `sudo rm /usr/local/bin/gitleaks`.
  There's no system Go to remove: prek keeps its own toolchain in
  `~/.cache/prek/tools/go`, needed only to build hooks, not to run them.

- **Choose an automatic versioning tool.** Derive the SemVer bump,
  changelog and tag from Conventional Commit history
  (`feat:`/`fix:`/`BREAKING CHANGE:` → version bump) instead of picking
  the version by hand (see "Releasing a template change" in README.md).
  Candidates: commitizen's `cz bump` (the `commitizen` prek hook already
  lints commit messages in every generated project) and Python Semantic
  Release; compare them before choosing. Decide separately for this repo
  (only git tags carry the version, since there's no package) and for the
  generated projects (version in `pyproject.toml`, maybe a PyPI release).
  Current idea: Python Semantic Release in the templates, made optional
  through a copier question so each project opts in at generation (or
  later via `copier update` without `--skip-answered`).
  This was decided against once before, for a reason nobody recorded —
  write the reason down this time, whichever way it goes.

- **Link two more projects to the template, after betterleaks and
  automatic versioning are done.** Decided 2026-12-19: not every project
  goes onto a template. The rest of the GitHub repos stay as they are
  (ollama-python-lab and algos were deleted). Linked already: pourbaix
  (`app`, `v2.2.1`) and histogram-plotting (`data-analysis`, `v2.4.3`).
  Still to link: practical-data-analysis-python and fcc-coding-challenges.
  Link them only once this repo has betterleaks and an automatic
  versioning tool. `copier copy` on that tag then gives them the final
  setup in one go, with no second round of repairs. How to link and
  update is in README.md ("Linking an older project", "Updating a
  project"). Expect repair work in each project after linking, since
  ruff selects `ALL` since `v2.0.0`. Commit the update and the fixes
  separately.
  - **fcc-coding-challenges only** (not the template): when it's migrated,
    add this to its own `pyproject.toml`:
    ```toml
    # fail_under is a starting point, not a mandate — adjust per project.
    # Each challenge file ends with an `if __name__ == '__main__':` debugging block
    # that the tests never run; exclude it so it doesn't count against coverage.
    # (Dots in the pattern are regex wildcards, matching either quote style.)
    [tool.coverage.report]
    fail_under = 70
    exclude_also = [
        'if __name__ == .__main__.:',
    ]
    ```


- **Test the git hooks end to end, automatically.** The pre-push
  behaviour from `v2.4.0`–`v2.4.3` was only checked by hand: render a
  project, `just install`, commit on `main`, `just install-hooks`, then
  push to a local `git init --bare` repo. Nothing catches a regression.
  Turn those runs into a pytest module that covers:
  - the first push of `main` to an empty remote passes (root commit, no
    `PRE_COMMIT_FROM_REF`)
  - a valid branch pushes, and a badly named one is rejected
  - a bad message committed with `--no-verify` is caught on push
  - `SKIP=check-branch-name` skips only that hook
  - `just check-commits` outside a push, with and without `origin/HEAD`,
    including an old bad commit already on `origin/main`
  - `just install-hooks` outside a git repo fails with its message

  It needs `uv sync` in the rendered project and prek's first build of
  betterleaks (network, slow), so mark it (e.g. `@pytest.mark.slow`) and
  keep it out of the default run, or render once per module and share the
  venv.
  One shape is enough for the hooks themselves; `check_shared_drift.py`
  keeps the other shapes identical.

- **Bring this repo's own `prek.toml` in line with the templates.** It
  still uses commitizen's remote hooks (`commitizen`, `commitizen-branch`
  at `rev = "v4.13.10"`) and runs `no-commit-to-branch` on pre-push too,
  the setup `v2.4.0` replaced in the generated projects. It can't hit the
  empty-remote bug (its remote exists), but the two setups now differ:
  move to the local `check-commit-msg`/`check-commits`/`check-branch-name`
  hooks and recipes, add `commitizen` to the dev group here, and set
  `no-commit-to-branch` to `stages = ["pre-commit"]`.

- **Give the generated projects CI.** Local hooks can't cover what
  happens on GitHub: a push with no new commits runs no pre-push hook at
  all (a branch created at an already-pushed commit goes unchecked), and
  `--no-verify` skips everything. A workflow on pull requests that runs
  `just check` (or `check-no-test` plus tests), `just check-commits`
  over the PR's commits and `just check-branch-name` on the head branch
  closes those gaps server-side. CI checks out a detached HEAD, so pass
  what prek would set: `PRE_COMMIT_FROM_REF`/`PRE_COMMIT_TO_REF` as the
  PR's base and head SHAs, `PRE_COMMIT_REMOTE_BRANCH=refs/heads/<head
  branch>` (without it `check-branch-name` exits 0 on a detached HEAD
  and checks nothing). Optional per project (copier question),
  since not every project lives on GitHub. Prerequisite for the next
  entry.

- **Check PR titles server-side, once the template gets CI.** With
  squash merges the PR title becomes the commit subject on `main`, and no
  local hook ever sees it (see "No hook checks merge or squash messages"
  in docs/tooling-gotchas.md). Add a PR-title check to the generated
  projects' CI, e.g. a semantic-PR-title GitHub Action
  (`amannn/action-semantic-pull-request`), as a required status check,
  so a non-conventional title can't be merged. The
  "Pull request title" squash default (README "Git hooks") then
  guarantees the checked title is what lands on `main`.

- **Consider a MicroPython template, probably separate from this repo.**
  Every MicroPython project needs the same setup to get type checking and
  editor completion for code that runs on a board: the board's stubs as a
  dev dependency, plus type-checker settings that use them instead of
  CPython's standard library. A template would set that up once.
  - **Leaning towards a separate template** rather than a seventh shape
    here: the parts that differ (stubs, deploying with e.g. `mpremote`,
    no `pytest`/coverage on the board, no package to build) touch most of
    the justfile and `pyproject.toml`, and the drift check would then flag
    them as drift against `library/`.
  - **Still shared, so decide what to copy:** ruff and formatting, type
    checking (with stubs), prek, codespell, secret scanning and commit-msg
    linting all work the same. Logic that doesn't touch hardware can still
    be tested with `pytest` on CPython.
  - **To work out first:** which stubs packages and boards to support (a
    copier question per board?). The MicroPython projects aren't in
    `~/python-projects/`, so look at them first.
