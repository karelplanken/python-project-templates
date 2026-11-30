"""Renders each package shape with awkward `project_description` answers.

The description becomes the package's `__init__.py` docstring. An empty
answer used to render an empty docstring (ruff D419) and a blank one a
docstring of spaces and a period (D210), so the first push of a project
generated with the default description failed the `check-ruff` hook. Only
the rendered output shows that.
"""

import ast
import subprocess  # ruff: ignore[suspicious-subprocess-import]
import sys
import warnings
from pathlib import Path

import copier
import pytest

REPO_ROOT = Path(__file__).parent.parent
PACKAGE_SHAPES = ('app', 'data-analysis', 'library', 'multi-subpackage', 'web-app')
PROJECT_NAME = 'Demo "Quoted" Lib'
DESCRIPTIONS = {
    'empty': ('', f'The {PROJECT_NAME} package.'),
    'blank': ('   ', f'The {PROJECT_NAME} package.'),
    'no-period': (' Tidy data ', 'Tidy data.'),
    'quotes-backslash': ('Say "hi" \\ back!', 'Say "hi" \\ back!'),
    'triple-quote': ('Odd """ text', "Odd ''' text."),
}


def render(shape: str, description: str, destination: Path) -> Path:
    """Render one shape into `destination`.

    Returns:
        The rendered package's `__init__.py`.
    """
    with warnings.catch_warnings():
        # Rendering from a working tree with uncommitted changes is the point
        # while editing a template; copier warns about it each time.
        warnings.simplefilter('ignore', copier.errors.DirtyLocalWarning)
        copier.run_copy(
            str(REPO_ROOT),
            destination,
            data={
                'project_shape': shape,
                'project_name': PROJECT_NAME,
                'project_slug': 'demo_lib',
                'project_description': description,
                'author_name': 'Test Author',
            },
            defaults=True,
            vcs_ref='HEAD',
            quiet=True,
        )
    return destination / 'src' / 'demo_lib' / '__init__.py'


@pytest.mark.parametrize('case', sorted(DESCRIPTIONS))
@pytest.mark.parametrize('shape', PACKAGE_SHAPES)
def test_init_docstring_passes_ruff(shape: str, case: str, tmp_path: Path) -> None:
    """The docstring is the expected text; ruff's lint and format accept it."""
    description, expected = DESCRIPTIONS[case]
    init = render(shape, description, tmp_path)
    assert ast.get_docstring(ast.parse(init.read_text())) == expected
    # The pre-push hooks check-ruff and check-format. Run from the rendered
    # project, so ruff uses its pyproject.toml.
    for command in (['check', '--no-cache'], ['format', '--check', '--no-cache']):
        result = subprocess.run(  # ruff: ignore[subprocess-without-shell-equals-true]
            [sys.executable, '-m', 'ruff', *command, str(init)],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr


def test_description_starting_with_a_quote_is_rejected(tmp_path: Path) -> None:
    """copier.yml's validator refuses it: no docstring form passes ruff."""
    with pytest.raises(ValueError, match="can't start with a double quote"):
        render('library', ' "Quoted" start', tmp_path)
