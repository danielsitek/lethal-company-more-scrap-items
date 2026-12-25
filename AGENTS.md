# Agent guide

Start with [README.md](README.md) for the project layout, setup, builds, and release process.

Write documentation and instructions in concise, unambiguous English. Preserve exact identifiers, commands, and log messages.

- [docs/new-item.md](docs/new-item.md): add another scrap item.
- [docs/asset-workflow.md](docs/asset-workflow.md): edit Blender models, export FBX, and rebuild Unity assets.
- [docs/spawn-testing.md](docs/spawn-testing.md): test spawning, grips, multiplayer sync, and saves.
- [docs/release.md](docs/release.md): prepare, publish, verify, and retry a release.
- [docs/validation.md](docs/validation.md): completed checks and their limits.
- [packaging/README.md](packaging/README.md): player-facing mod description, installation, and configuration.
- `src/MoreScrapItems/`: BepInEx plugin; `Assets/MoreScrapItems/`: Unity assets and bundle tools; `Art/`: Blender sources.
- `.github/workflows/publish-thunderstore.yml` and `scripts/Prepare-Release.ps1`: tag-triggered publishing and its Windows preparation step.

Keep Unity `.meta` files with their assets. Do not commit local game libraries, caches, or builds. After changing models or textures, rebuild the AssetBundle in Unity. Before tagging a release, rerun `Prepare-Release.ps1` and commit the updated `release-inputs/` alongside the sources. Do not create a release tag unless requested.

## Merging and cleaning up branches

Preserve branch history with a merge commit. Use `git merge --no-ff` for local merges and **Create a merge commit** on GitHub. Only squash or rebase when explicitly requested.

Keep the branch if the pull request was closed without merging. Once GitHub confirms a merge, clean up the feature branch as follows.

1. While still on the feature branch, run `git fetch origin main:main` to update local `main` to the existing GitHub merge commit. If local `main` has diverged, stop and inspect the local commits before continuing.
2. Switch to `main` and run `git fetch origin --prune` to refresh remote branch references. For each existing feature branch tip (local and remote), check that `git merge-base --is-ancestor <tip> origin/main` succeeds. Keep any branch with unmerged commits.
3. Update links in the pull request description that point to the feature branch to use `main`.
4. Delete the merged feature branch locally and on GitHub if it still exists.
