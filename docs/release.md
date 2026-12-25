# Releasing a new version

Run these steps in PowerShell from the repository root. Replace `0.1.1` with the new version number; a version already released on Thunderstore cannot be published again. GitHub Actions needs the `TCLI_AUTH_TOKEN` secret containing a Service Account token for the `danielsitek` team.

1. Review the short description in `packaging/manifest.json` and `thunderstore.toml` and the player guide in `packaging/README.md`. If Unity assets changed, [rebuild the bundle](../README.md#build-the-mod) before changing the version. Then add the player-facing changes at the top of `packaging/CHANGELOG.md` under `## v0.1.1`, using the new version number. Include any edits made directly on Thunderstore.
2. On Windows, with the game and an r2modman profile installed, prepare the binaries and the ZIP:

   ```powershell
   $Version = "0.1.1"
   ./scripts/Prepare-Release.ps1 -Version $Version
   ```

   The script sets the version, builds the plugin, copies the DLL and AssetBundle to `release-inputs/`, and records verification hashes. Before releasing, you can test the ZIP in `Builds/` as a local mod in r2modman.

3. Review the changes, commit the sources **together with** `release-inputs/`, and push the commit to `main`. Only then create the tag on that commit and push it:

   ```powershell
   git status --short
   git add -A
   git diff --cached --name-only
   git diff --cached --check
   git commit -m "Prepare release v$Version"
   git push origin main
   git tag "v$Version"
   git push origin "v$Version"
   ```

   Before committing, check that the list of staged files contains no local game libraries, caches, or builds.

4. On GitHub, open **Actions → Build and publish More Scrap Items** and confirm that every step succeeded. The workflow checks that the binaries match the sources, creates the ZIP and a GitHub Release, and publishes the same ZIP to Thunderstore. Also check the ZIP attached to the GitHub Release and the version page on Thunderstore.

## If publishing fails

- If the sources or Unity assets changed after preparation, rebuild the AssetBundle as needed and rerun `Prepare-Release.ps1` before creating the tag.
- If only the publish step failed after the GitHub Release was created, fix the workflow on `main`. In Actions, run **Build and publish More Scrap Items → Run workflow**, select `main`, and enter the existing tag in `release_tag` (for example, `v0.1.0`). A manual run checks out the sources from the tag and reuses the existing GitHub Release and ZIP. Do not move the tag.
- Before rerunning, check whether the version has already been published on Thunderstore; the same version cannot be uploaded twice.
