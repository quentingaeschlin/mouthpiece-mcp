"""tools/publish.sh in --dry-run: what the private-names file means, and where the snapshot lands."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "tools" / "publish.sh"
pytestmark = pytest.mark.skipif(sys.platform == "win32" or not shutil.which("git"),
                                reason="publish.sh runs where bash and git are")
GIT = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@localhost",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@localhost"}
AUTHOR = "1+someone@users.noreply.github.com"


def published(tmp_path, names, text="A voice for your agents.\n", author=AUTHOR):
    """(exit code, the snapshot's commit subjects on main) for a repo whose README holds `text`."""
    repo = tmp_path / "origin"
    repo.mkdir()
    env = {**os.environ, **GIT, "MOUTHPIECE_PRIVATE": str(tmp_path / "private-names"),
           "GIT_CONFIG_GLOBAL": os.devnull, **({"MOUTHPIECE_AUTHOR_EMAIL": author} if author else {})}
    (tmp_path / "private-names").write_text(names)
    (repo / "README.md").write_text(text)
    (repo / "pyproject.toml").write_text('version = "0.0.0"\n')
    for step in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-qm", "start"]):
        subprocess.run(["git", *step], cwd=repo, env=env, check=True)
    done = subprocess.run(["bash", str(SCRIPT), "0.1.0rc1", "--dry-run", str(tmp_path / "snap")],
                          cwd=repo, env=env, capture_output=True, text=True)
    log = subprocess.run(["git", "--git-dir", str(tmp_path / "snap"), "log", "--format=%s"],
                         env=env, capture_output=True, text=True)
    return done.returncode, log.stdout.split("\n")[:-1]


def test_blank_lines_and_comments_in_private_names_match_nothing(tmp_path):
    assert published(tmp_path, "\n# hosts\nsecrethost\n\n") == (0, ["Mouthpiece 0.1.0rc1"])


def test_a_private_name_in_the_snapshot_is_refused(tmp_path):
    assert published(tmp_path, "secrethost\n", "Runs on secrethost.\n")[0] == 1


def test_private_names_with_only_comments_are_refused(tmp_path):
    assert published(tmp_path, "# nothing yet\n\n")[0] == 1


def test_without_the_publishers_address_nothing_is_published(tmp_path):
    assert published(tmp_path, "secrethost\n", author=None) == (1, [])


def test_mouthpieces_own_files_pass_the_guard(tmp_path):
    root = SCRIPT.parent.parent
    names = "no-such[-]name\n"  # the brackets keep this file from matching its own pattern
    repo = tmp_path / "origin"
    shutil.copytree(root, repo, ignore=shutil.ignore_patterns(
        ".git", ".gitea", "__pycache__", ".venv", "dist", "*.egg-info", ".pytest_cache", ".ruff_cache"))
    env = {**os.environ, **GIT, "MOUTHPIECE_PRIVATE": str(tmp_path / "private-names"),
           "GIT_CONFIG_GLOBAL": os.devnull, "MOUTHPIECE_AUTHOR_EMAIL": AUTHOR}
    (tmp_path / "private-names").write_text(names)
    for step in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-qm", "start"]):
        subprocess.run(["git", *step], cwd=repo, env=env, check=True)
    done = subprocess.run(["bash", str(SCRIPT), "0.1.0rc1", "--dry-run", str(tmp_path / "snap")],
                          cwd=repo, env=env, capture_output=True, text=True)
    assert [done.returncode, done.stdout.splitlines()[-1:]] == [0, [f"published v0.1.0rc1 to {tmp_path / 'snap'}"]]
