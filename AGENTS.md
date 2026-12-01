# Google Play listing tasks

When drafting or publishing a Serbian Play title or short description for Udahni, Saobraćajke or GeoAgro, follow [the ASO workflow and command examples](README.md#verify-a-google-play-title-or-short-description).

* Before editing, record the app's commit. Use `./scripts/aso check` with that baseline, the requested fields and `--app-dir` set to the actual app worktree. Review the diff before marking a draft ready.
* When publication is requested, record the Play Console baseline before submitting. After publication, run `./scripts/aso verify-live` for the reviewed app worktree and the Serbian storefront. A successful readback is the completion check for publication.
* Evaluate download growth separately, using the agreed observation window and the dated acquisition baseline.
