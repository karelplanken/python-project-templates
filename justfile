# Repo-root meta-tooling — for maintaining this template collection itself,
# not shipped into any generated project (lives outside every shape's
# template/ dir, so Copier's _subdirectory never picks it up).

set dotenv-load := true

# Show which justfile is in use and list its recipes. First recipe, so a
# bare `just` runs it; the path guards against running a parent project's
# recipes from a folder without its own justfile.
[private]
default:
    @echo "Using {{ justfile() }}"
    @just --list

# Python environment ------------------------------------------------------------------

# Install from the lockfile.
install:
    uv sync --all-extras --all-groups

# Refresh the lockfile and sync (use when you intentionally want newer deps).
upgrade:
    uv lock --upgrade
    uv sync --all-extras --all-groups

# Git hooks -----------------------------------------------------------------------------

# Install prek's git hook shims (reads hook types from prek.toml).
install-hooks:
    uv run --frozen prek install

# Code quality ------------------------------------------------------------------------
format *paths=".":
    uv run --frozen ruff check --fix {{ paths }}
    uv run --frozen ruff format {{ paths }}

check-ruff *paths=".":
    uv run --frozen ruff check {{ paths }}

# Non-mutating — fails if `just format` would change something.
check-format *paths=".":
    uv run --frozen ruff format --check {{ paths }}

check-types *paths=".":
    uv run --frozen mypy {{ paths }}

check-complexity *paths=".":
    uv run --frozen complexipy {{ paths }}

check-spelling *paths=".":
    uv run --frozen codespell {{ paths }}

# Fast check of what you're about to commit - run this routinely.
check-secrets:
    uv run --frozen prek run betterleaks

# Slower full commit-history audit - run occasionally, or before making the repo public.
check-secrets-history:
    uv run --frozen prek run betterleaks-history --hook-stage manual

# Test --------------------------------------------------------------------------------
test target="":
    uv run --frozen pytest {{ target }} --cov --cov-report=term-missing

# Convenience bundle — no tests, there's no tests/ dir at repo root yet.
check-no-test *paths=".": (check-ruff paths) (check-format paths) (check-types paths) (check-complexity paths) (check-spelling paths) check-shared-drift
    @echo "format + types + complexity + spelling + shared-drift OK"

# Convenience bundle: what you'd run before committing.
check *paths=".": (check-ruff paths) (check-format paths) (check-types paths) (check-complexity paths) (check-spelling paths) check-shared-drift (test paths)
    @echo "format + types + complexity + spelling + shared-drift + tests OK"

# Repo-specific commands ----------------------------------------------------------------

# Checks the per-shape templates' shared tooling (justfile, prek.toml,
# pyproject.toml tool config) hasn't drifted from library/, the reference.
check-shared-drift:
    python3 check_shared_drift.py

# One-off sanity check, not for routine use--------------------------------------------
check-types-verify:
    @uv run mypy -vv . 2>&1 | grep -E "Config File|'strict_equality'|'disallow_untyped_defs'"
