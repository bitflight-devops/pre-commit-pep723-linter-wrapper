"""Tests for Pep723Checker directory discovery."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from pep723_loader.pep723_checker import Pep723Checker

SCRIPT = """\
# /// script
# requires-python = ">=3.12"
# dependencies = ["typer"]
# ///
import typer
"""


def _git_repo_with_script(root: Path, script_dir: str, *, track: bool = True) -> Path:
    """Create a git repo holding one PEP 723 script under ``script_dir``.

    Args:
        root: Directory to turn into a git repo
        script_dir: Relative directory for the script
        track: Whether to ``git add`` the script

    Returns:
        Path to the script
    """
    script = root / script_dir / "tool.py"
    script.parent.mkdir(parents=True)
    script.write_text(SCRIPT, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    if track:
        subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    return script


class TestDirectoryInGitRepo:
    """A directory argument inside a git repo finds the scripts under it."""

    def test_finds_script_in_subdirectory(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """A tracked script under the given directory contributes its requirements.

        Args:
            tmp_path: Pytest temporary directory fixture
            monkeypatch: Pytest monkeypatch fixture
        """
        # Arrange
        _git_repo_with_script(tmp_path, "scripts")
        monkeypatch.chdir(tmp_path)

        # Act
        requirements = Pep723Checker("scripts").requirements_set

        # Assert
        assert any("typer" in r for r in requirements), requirements

    def test_finds_untracked_script(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """A script not yet added to git is still found.

        Args:
            tmp_path: Pytest temporary directory fixture
            monkeypatch: Pytest monkeypatch fixture
        """
        # Arrange
        _git_repo_with_script(tmp_path, "scripts", track=False)
        monkeypatch.chdir(tmp_path)

        # Act
        requirements = Pep723Checker("scripts").requirements_set

        # Assert
        assert any("typer" in r for r in requirements), requirements

    def test_skips_script_in_skipped_directory(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """A script under a skipped directory such as node_modules is ignored.

        Args:
            tmp_path: Pytest temporary directory fixture
            monkeypatch: Pytest monkeypatch fixture
        """
        # Arrange
        _git_repo_with_script(tmp_path, "node_modules/pkg")
        monkeypatch.chdir(tmp_path)

        # Act
        requirements = Pep723Checker(".").requirements_set

        # Assert
        assert requirements == set()
