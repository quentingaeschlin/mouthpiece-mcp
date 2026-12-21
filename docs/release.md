# Building and releasing

- **Origin.** The repository on the Socle estate's Gitea is the origin. Socle agents build Mouthpiece there through pull requests; CI there runs the tests on Linux, with the real audio and speech libraries' rows skipped.
- **GitHub gets snapshots, not the history.** Each release is one commit of `main`'s files on top of GitHub's `main`, authored by "Mouthpiece authors" with the publisher's GitHub noreply address (set once, outside the repository: `git config --global mouthpiece.authoremail <id>+<user>@users.noreply.github.com`), tagged `v<version>`. No Gitea commits, branches or `.gitea` folder go out. `tools/publish.sh <version> <github-remote>` makes and pushes it; it refuses a snapshot that holds an e-mail address or any name listed in the publisher's private-names file (`~/.config/mouthpiece/private-names`, one pattern per line, kept outside the repository). `--dry-run <folder>` publishes to a local repository instead.
- **Three systems.** On GitHub, `test.yml` runs the tests on Ubuntu, macOS and Windows, Python 3.11 and 3.13, with the real miniaudio, kokoro-onnx and filelock and the real Kokoro files.
- **Release.** The tag starts `release.yml`: the tests, then the build, then publishing through Trusted Publishing, with no stored token — to TestPyPI for a release candidate (`0.1.0rc1`), to PyPI for a release (`0.1.0`). `uvx mouthpiece-mcp` then installs it.
- **Heard by a person.** Before a release, the Owner hears it play on Windows and Linux from the built wheel; macOS is covered by CI on Apple hardware, and before the first release someone with a Mac runs it once. The README says how each system was checked.
- **Support.** Through GitHub issues only. The issue template asks for the output of `uvx mouthpiece-mcp --check`.

## The first release, step by step

1. Hear it from the wheel on Windows and Linux (`uvx --from <wheel> mouthpiece-mcp --check`, then a real client).
2. `tools/publish.sh 0.1.0rc1 --dry-run /tmp/mp-snapshot`, and read what it would publish.
3. On GitHub, keep the repository private; on test.pypi.org, add a pending Trusted Publisher: project `mouthpiece-mcp`, this repository, workflow `release.yml`, environment `testpypi`. Create the `testpypi` and `pypi` environments in the repository's settings.
4. `tools/publish.sh 0.1.0rc1 <github-remote>`: the tests run on the three systems and the candidate goes to TestPyPI. Install it from there: `uvx --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ mouthpiece-mcp --check`.
5. Make the repository public; on pypi.org add the pending Trusted Publisher (environment `pypi`); then `tools/publish.sh 0.1.0 <github-remote>`.
