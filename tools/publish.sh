#!/usr/bin/env bash
# Publish a release of Mouthpiece to GitHub as one clean snapshot of main's files (docs/release.md).
#
#   tools/publish.sh VERSION GITHUB_REMOTE
#   tools/publish.sh VERSION --dry-run DIR     # the snapshot goes to a local bare repository in DIR
#
# Run it from a clone of the Gitea origin. The snapshot carries main's files only: no Gitea history,
# no branches, no .gitea folder, authored by "Mouthpiece authors". It is committed on top of GitHub's
# main and tagged vVERSION; the tag starts the GitHub release workflow (TestPyPI for an rc, else PyPI).
set -euo pipefail

VERSION="${1:?usage: tools/publish.sh VERSION [GITHUB_REMOTE | --dry-run DIR]}"
REMOTE="${2:?usage: tools/publish.sh VERSION GITHUB_REMOTE, e.g. git@github.com:<you>/mouthpiece-mcp.git}"
if [ "${2:-}" = "--dry-run" ]; then
  REMOTE="${3:?--dry-run needs a folder}"
  [ -d "$REMOTE" ] || git init -q --bare -b main "$REMOTE"
fi
AUTHOR_NAME="Mouthpiece authors"
# The publisher's GitHub noreply address (<id>+<user>@users.noreply.github.com), kept outside the
# repository: git config --global mouthpiece.authoremail <address>, or $MOUTHPIECE_AUTHOR_EMAIL.
AUTHOR_EMAIL="${MOUTHPIECE_AUTHOR_EMAIL:-$(git config --get mouthpiece.authoremail || true)}"
[ -n "$AUTHOR_EMAIL" ] || { echo "refused: set git config --global mouthpiece.authoremail <your GitHub noreply address>"; exit 1; }

[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+(rc[0-9]+)?$ ]] || { echo "VERSION must look like 0.1.0 or 0.1.0rc1"; exit 1; }
git rev-parse --verify -q main >/dev/null || { echo "run this from a clone of the Gitea origin, with main"; exit 1; }

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
git archive main | tar -x -C "$work" --exclude=.gitea --exclude=.gitea/*
rm -rf "$work/.gitea"
sed -i.bak -E "s/^version = \".*\"/version = \"$VERSION\"/" "$work/pyproject.toml" && rm "$work/pyproject.toml.bak"

# Nothing private goes out: no address but the noreply one, no estate host names.
if grep -rIn -E "[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z.]{2,}" "$work" | grep -v "$AUTHOR_EMAIL" | grep -v "noreply" | grep -v "git@github.com" ; then
  echo "refused: an e-mail address is in the snapshot (above)"; exit 1
fi
# The names that must never go public (hosts, domains, accounts) live outside the repository, one
# extended regex per line, in $MOUTHPIECE_PRIVATE (default ~/.config/mouthpiece/private-names).
private="${MOUTHPIECE_PRIVATE:-$HOME/.config/mouthpiece/private-names}"
# Blank lines and # comments are skipped: an empty pattern would match every line.
patterns="$(grep -vE '^[[:space:]]*(#|$)' "$private" 2>/dev/null || true)"
[ -n "$patterns" ] || { echo "refused: no private names in $private"; exit 1; }
if grep -rIn -E -f <(printf '%s\n' "$patterns") "$work"; then
  echo "refused: a private name is in the snapshot (above)"; exit 1
fi

publish="$work/.publish"
if git ls-remote --exit-code "$REMOTE" refs/heads/main >/dev/null 2>&1; then
  git clone -q --depth 1 --branch main "$REMOTE" "$publish"
  find "$publish" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
else
  git init -q -b main "$publish"
  git -C "$publish" remote add origin "$REMOTE"
fi
(cd "$work" && tar --exclude=.publish -cf - .) | tar -xf - -C "$publish"

export GIT_AUTHOR_NAME="$AUTHOR_NAME" GIT_AUTHOR_EMAIL="$AUTHOR_EMAIL"
export GIT_COMMITTER_NAME="$AUTHOR_NAME" GIT_COMMITTER_EMAIL="$AUTHOR_EMAIL"
git -C "$publish" add -A
git -C "$publish" commit -q -m "Mouthpiece $VERSION"
git -C "$publish" tag -a "v$VERSION" -m "Mouthpiece $VERSION"
git -C "$publish" push -q origin main "v$VERSION"
echo "published v$VERSION to $REMOTE"
