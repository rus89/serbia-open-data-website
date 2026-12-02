# Google Play listing tasks

When drafting or publishing a Serbian Play title or short description for Udahni, Saobraćajke or GeoAgro, follow [the ASO workflow and command examples](README.md#verify-a-google-play-title-or-short-description).

For a full-description draft, use `aso/sr-full-description.txt` and `check --fields full_description` against the recorded app commit. Follow [full-description and official-source checks](README.md#full-descriptions-and-official-source-links). Run `check-sources APP --app-dir /path/to/reviewed-worktree` before a Play submission; Explorer supports this source check without Play metadata. After an authorized full-description publication, require `verify-live --fields full_description --locale sr --country RS` before reporting a public match.

* Before editing, record the app's commit. Use `./scripts/aso check` with that baseline, the requested fields and `--app-dir` set to the actual app worktree. Review the diff before marking a draft ready.
* When publication is requested, record the Play Console baseline before submitting. After publication, run `./scripts/aso verify-live` for the reviewed app worktree and the Serbian storefront. A successful readback is the completion check for publication.
* Evaluate download growth separately, using the agreed observation window and the dated acquisition baseline.
