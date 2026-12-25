"""Renders every shape and checks what all of them have in common.

These only show up in the rendered output: the answers file is written by
copier, and which `.gitkeep` files ship depends on copier.yml's `_exclude`.
"""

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


def test_doctests_and_main_guard_are_configured(rendered: Path) -> None:
    """Pytest runs doctests and coverage skips the `__main__` block."""
    config = tomllib.loads((rendered / 'pyproject.toml').read_text())['tool']
    assert '--doctest-modules' in config['pytest']['ini_options']['addopts']
    assert config['coverage']['report']['exclude_also'] == [
        'if __name__ == .__main__.:'
    ]


def test_dev_commands_comments_are_aligned(rendered: Path) -> None:
    """The README's "Dev commands" comments all start in the same column."""
    readme = (rendered / 'README.md').read_text()
    block = readme.split('## Dev commands')[1].split('```')[1]
    columns = {line.index(' # ') for line in block.strip().splitlines()}
    assert len(columns) == 1
