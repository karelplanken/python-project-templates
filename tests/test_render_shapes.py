"""Renders every shape and checks what all of them have in common.

These only show up in the rendered output: the answers file is written by
copier, and which `.gitkeep` files ship depends on copier.yml's `_exclude`.
"""

import subprocess  # ruff: ignore[suspicious-subprocess-import]
import sys
import tomllib
import warnings
from pathlib import Path

import copier
import pytest

REPO_ROOT = Path(__file__).parent.parent
SHAPES = sorted(p.parent.name for p in REPO_ROOT.glob('*/template'))
# Long enough for PyYAML to wrap at its default width of 80.
LONG_DESCRIPTION = 'A long description, ' * 10 + 'on one line.'


@pytest.fixture(scope='module', params=SHAPES)
def rendered(
    request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory
) -> Path:
    """Render one shape into a temp dir.

    Returns:
        The directory the project was rendered into.
    """
    shape: str = request.param
    destination = tmp_path_factory.mktemp(f'render-{shape}')
    with warnings.catch_warnings():
        # Rendering uncommitted template edits is the point here.
        warnings.simplefilter('ignore', copier.errors.DirtyLocalWarning)
        copier.run_copy(
            str(REPO_ROOT),
            destination,
            data={
                'project_shape': shape,
                'project_name': 'render-test',
                'project_description': LONG_DESCRIPTION,
                'author_name': 'Test Author',
            },
            defaults=True,
            vcs_ref='HEAD',
            quiet=True,
        )
    return destination


def test_answers_stay_on_one_line(rendered: Path) -> None:
    """A long answer isn't wrapped in .copier-answers.yml."""
    lines = (rendered / '.copier-answers.yml').read_text().splitlines()
    assert f'project_description: {LONG_DESCRIPTION}' in lines


def test_tests_dir_holds_a_file(rendered: Path) -> None:
    """tests/ holds a file, so git keeps it in a new project."""
    assert any(p.is_file() for p in (rendered / 'tests').rglob('*'))


def test_doctests_and_coverage_are_configured(rendered: Path) -> None:
    """Pytest runs doctests; coverage skips tests and `__main__` blocks."""
    config = tomllib.loads((rendered / 'pyproject.toml').read_text())['tool']
    assert '--doctest-modules' in config['pytest']['ini_options']['addopts']
    assert config['coverage']['run']['omit'] == ['tests/*']
    assert config['coverage']['report']['exclude_also'] == [
        'if __name__ == .__main__.:'
    ]


def test_dev_commands_comments_are_aligned(rendered: Path) -> None:
    """The README's "Dev commands" comments all start in the same column."""
    readme = (rendered / 'README.md').read_text()
    block = readme.split('## Dev commands')[1].split('```')[1]
    columns = {line.index(' # ') for line in block.strip().splitlines()}
    assert len(columns) == 1


def test_every_push_runs_the_whole_check(rendered: Path) -> None:
    """The `check` hook runs on each push, whichever files changed."""
    config = tomllib.loads((rendered / 'prek.toml').read_text())
    local = next(r for r in config['repos'] if r['repo'] == 'local')
    hook = next(h for h in local['hooks'] if h['id'] == 'check')
    assert hook['entry'] == 'just check'
    assert hook['stages'] == ['pre-push']
    assert hook['always_run'] is True
    assert hook['pass_filenames'] is False


def test_new_project_has_a_test(rendered: Path) -> None:
    """A new project has a test, so `just check` passes on its first push."""
    assert list((rendered / 'tests').rglob('test_*.py'))


def test_example_script_can_import_shared(rendered: Path) -> None:
    """A script run by its path finds the `shared` folder next to it."""
    script = rendered / 'scripts' / 'example_script.py'
    if not script.exists():
        pytest.skip('only the scripts shape has scripts/')
    # Runs our own rendered example script, not untrusted input.
    result = subprocess.run(  # ruff: ignore[subprocess-without-shell-equals-true]
        [sys.executable, script], capture_output=True, text=True, check=True
    )
    assert result.stdout == 'Hello, render-test!\n'
