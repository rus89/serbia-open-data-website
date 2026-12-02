# Serbia Open Data website

The Serbian Latin homepage lists the published Android apps. The site also has a standalone privacy policy and terms of service.

## Keeping the apps in sync

Use these conventions when a change affects more than one Serbia Open Data app.

| App | Repository | Portfolio card |
| --- | --- | --- |
| Udahni | [alergeni](https://github.com/rus89/alergeni) | [Udahni](https://rus89.github.io/serbia-open-data-website/#udahni) |
| Saobracajke | [saobracajke](https://github.com/rus89/saobracajke) | [Saobracajke](https://rus89.github.io/serbia-open-data-website/#saobracajke) |
| GeoAgro Srbija | [rpg-claude](https://github.com/rus89/rpg-claude) | [GeoAgro Srbija](https://rus89.github.io/serbia-open-data-website/#geoagro) |

1. Use a Material 3 bottom navigation bar on phones, with **Pregled** first. Use **Mapa** and **O aplikaciji** for the corresponding destinations. Keep domain-specific tools where they fit the task, such as choosing a pollen station or comparing municipalities.
2. Write user-facing text in Serbian Latin. Format measurements and statistics for Serbian readers, for example `30.375` and `95,5%`. Label what a date represents, such as the day of measurement or the last month covered by the dataset.
3. On **O aplikaciji**, show the product name and **Serbia Open Data** together. Include the data source, **Sve aplikacije** (this website), **Pošalji povratnu informaciju** (serbiaopendataapps@gmail.com), and **Politika privatnosti** (the website’s [privacy page](https://rus89.github.io/serbia-open-data-website/privacy.html)). Keep support information accessible when data is unavailable.
4. Run each app’s analysis and tests before merging changes. Before a Play release, verify the package ID, version, build number, target track, and release notes. When a name, screenshot, dataset or service provider changes, check the matching app card and privacy disclosure against the build distributed to users. Keep information for older supported builds when their behavior differs.

### Verify a Google Play title or short description

Each app tracks its expected Serbian listing in `aso/sr.json`. Use the same Python 3 checker from this repository for `udahni`, `saobracajke`, and `geoagro`. It locates the apps in Milan’s existing workspace or as sibling checkouts. For another layout, set `ASO_APPS_ROOT` to the directory containing the three apps. For a particular worktree pass `--app-dir /path/to/worktree`.

Full descriptions live separately in `aso/sr-full-description.txt`; keep `aso/sr.json` unchanged when editing only the full description. The default fields remain `title short_description`. Opt into full-description review or public readback with `--fields full_description`, or name all three fields explicitly. Full-description drafts require the shared `assets/government_sources.json` manifest described below.

1. For a title draft, edit the title in the app’s JSON, then review the diff against the app commit from before the change. The checker looks at committed, staged, and unstaged listing edits. It validates the package, locale, title (30 units), and short description (80 units) using a conservative UTF-16 count. Extra listing fields or changed locales fail. It also names other changed files for review.

   ```sh
   ./scripts/aso check udahni --locale sr --base origin/main --fields title
   ```

2. A draft is ready when the local check passes and the copy diff matches the brief. If the output says the copy is unchanged, inspect the baseline before claiming an edit. Before merging, record the baseline commit ID printed by the checker. Use that ID for later reviews after `origin/main` advances. With no explicit base the checker uses the common ancestor of the app's `HEAD` and local `origin/main`. For a short-description task use `--fields short_description`. For a change to both, pass both field names.

3. For a publication task, publish the approved listing through the normal Play Console workflow. Run this read-only check against the expected copy from the reviewed app commit after publication:

   ```sh
   ./scripts/aso verify-live udahni --locale sr --country RS
   ```

   By default it compares both fields. Use `--fields title` for a title-only readback. The report includes the source URL, UTC check time, expected and observed text. Exit status 0 means every requested field matches the public Serbian storefront. A mismatch or an unavailable field or page exits nonzero. Keep the output with the task. Play Console can distinguish a pending review from an unexpected mismatch. The verifier observes the public text served for the requested locale, including any fallback Play renders.

4. For an ASO outcome, record the publication date, the pre-change window and the comparable follow-up window. Compare Serbian listing visitors from Play Explore and first-time user acquisitions in Play Console. Record the counts and any campaigns or seasonal changes alongside the result.

Run the offline regression checks with `python3 -m unittest discover -s scripts -p 'test_aso*.py'`.

#### Full descriptions and official source links

Record the app's current commit **before** editing its full description, then run:

```sh
./scripts/aso check geoagro --app-dir /path/to/app-worktree --base BASELINE_COMMIT --fields full_description
./scripts/aso check-sources geoagro --app-dir /path/to/app-worktree
```

The first command is offline. It validates UTF-8 plain text, LF line breaks, the conservative 4,000 UTF-16-unit limit, and the exact disclaimer as a complete sentence within the first paragraph. Other sentences may precede or follow it on the same or adjacent lines; a blank line starts a later paragraph, where the disclaimer does not satisfy this rule. Every manifest source URL must appear as a whole URL; a longer path, query or hostname containing the expected URL does not count. One final newline is allowed. Its diff includes the full-description file, checks committed/staged/working edits, and permits a baseline from before the file existed. A changed full description fails a title-only or short-description-only scope check. Changes in another `aso/` file still fail. Review other changed files named in the output.

Use this manifest shape; labels should identify the actual institution or dataset and the URL should open its official information page:

```json
{
  "disclaimer": "Ova aplikacija ne predstavlja nijedan državni organ.",
  "sources": [
    {"label": "Portal otvorenih podataka Republike Srbije", "url": "https://data.gov.rs/"}
  ]
}
```

Run `check-sources` before a Play submission. This live check requires each URL and redirect to stay on HTTPS `.gov.rs` hosts, HTTP 200, an HTML information page, and nonempty text without common error/access-challenge markers. It reports each original and final URL and fails if any source is unavailable. It checks availability; a reviewer still checks the institution, dataset relevance and accuracy of the copy. For Open Data Explorer, use `./scripts/aso check-sources explorer --app-dir /path/to/serbia_open_data_explorer`; it needs no Play package or `aso/sr.json`. Source probes are separate from app builds and need network access.

After an explicitly authorized publication, require the full field in the readback:

```sh
./scripts/aso verify-live geoagro --app-dir /path/to/reviewed-worktree --locale sr --country RS --fields full_description
```

The verifier checks package, locale and country, then corroborates the visible full description against Play's exact application-data record and its title/short description. It decodes HTML entities and line breaks, normalizes line indentation and repeated horizontal whitespace, and retains wording, URLs and paragraph breaks. Missing, conflicting, duplicated or unsupported data fails the requested full-field verification. It never infers success from a substring elsewhere on the page. A changed Play schema can make the full field unavailable while older title/short readbacks continue to work. Pending review, a mismatch or unavailable evidence leaves publication unverified. These commands never publish or edit Play Console.

### Shared app design

Use Udahni as the reference for the Android interface. Keep its pollen green, GeoAgro’s olive and Saobracajke’s emerald on navy. Use each theme’s surface, foreground and accent roles. Pollen risk, accident severity and chart series have their own meanings and colors.

| Element | Shared treatment |
| --- | --- |
| Screen titles and text | Use the Android Material typeface (Roboto). Start-align the 22 sp medium toolbar title on a surface background. Use 16 sp semibold for section titles, 14 or 16 sp for regular text and at least 12 sp for supporting labels. Allow system font scaling. |
| Layout | Give standard phone content and cards 16 dp padding. Use 8, 12, 16 and 24 dp gaps according to grouping, and round standard card corners to 12 dp. Maps can extend to the screen edges. |
| Navigation and actions | Use a tonal selection indicator and 12 sp labels (semibold for the selected destination, medium otherwise). Allow at least 48 dp for touch targets. |
| About header | Fill the content width with a 12 dp rounded panel and 16 dp padding. Fade from the surface tinted with 12% primary at the top left to plain surface at the bottom right. Center the existing icon, app name, publisher, description and version. |

Compare **Pregled** and **O aplikaciji** on matching Android phone profiles. Check title alignment, readable text against the actual background, card edges, selected navigation and how labels wrap with larger text. See Android’s [grids and units](https://developer.android.com/design/ui/mobile/guides/layout-and-content/grids-and-units) and [accessibility guidance](https://developer.android.com/design/ui/mobile/guides/foundations/accessibility).

### Onboarding acceptance

Use **Udahni** (the `alergeni` repository) as the reference. Keep each app’s palette, icons and Serbian instructions for its own features. GeoAgro has five cards to cover its four data screens. Udahni and Saobracajke have four cards each.

1. On a standard portrait phone, center an 80 dp primary-colored icon above a bold Material 3 `headlineMedium` title and a centered `bodyLarge` description. The two vertical gaps are 32 dp and 16 dp. Use 32 dp horizontal card padding and the full safe area, with no app bar.
2. Place **Preskoči**, one progress indicator per card, and **Dalje** in the bottom row with 24 dp side and 16 dp vertical padding. The active dot is 16 × 8 dp and the others are 8 × 8 dp. The right button becomes **Počni** on the final card. Swiping in either direction updates the dots. At enlarged text sizes, the copy and actions must stay reachable.
3. Check both exits through the app’s normal entry points. Skip and finish should open **Pregled** and persist across relaunch. **O aplikaciji → Ponovi uvod** opens card one and restores dismissed guidance. Completing replay returns to **Pregled**. Each app’s Flutter tests cover these flows.

#### Compare the rendered Android screens

Open the first onboarding card in each rebuilt app on a separate Android emulator. Use matching portrait phone profiles at default text size. From this repository, substitute the serials shown by `adb devices`. Each run creates its own directory under `--out`.

```sh
python3 scripts/check_onboarding.py --udahni emulator-5554 --saobracajke emulator-5556 --rpg-claude emulator-5558 --out /tmp/onboarding-review
```

The checker reads the real Android controls, taps **Dalje**, swipes through the cards and measures the rendered footer in pixels at the device’s density. A successful run prints **PASS** for each app, leaves all three on card one, and writes a comparison to `index.html` in the output directory. Open the gallery to inspect the icons, typography, text wrapping and app-specific copy across all pages. To check one app, pass just its serial flag. A failure identifies the mismatched card or gesture and returns a nonzero exit code.

## Preview

Run this command from the repository root.

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open [the local homepage](http://127.0.0.1:8000/).

## Publish

GitHub Pages can publish the `/docs` folder from the default branch. The pages and assets use relative links so they work at the repository's project URL.

The [Privacy Policy](docs/privacy.html) describes GitHub Pages access logging. Confirm the public `privacy.html` URL before updating a Google Play listing.

## Licenses

The [license and attribution notice](docs/LICENSE.txt) covers the MIT-licensed site code and text, along with the CC BY 4.0 app icons and previews. The site also keeps a local copy of [Simple.css v2.3.7](https://github.com/kevquirk/simple.css/releases/tag/v2.3.7) under its [MIT license](docs/assets/simple-css-license.txt).

## Audit Git branches

Run `/path/to/serbia-open-data-website/scripts/git-branch-audit` from the
checkout you want to inspect. It reports local branches and cached
remote-tracking branches whose tips are reachable from the default branch, or
whose unmerged tips have had no new commit in 30 days. Use `--base REF` to
choose a different comparison branch and `--days N` to change the age threshold.

Fetch with pruning first when you need a current view of remote branches.
The audit uses local Git history, leaves branches untouched, and exits
successfully when it finds branches to review.

Milan's Git configuration runs this audit before pushes from checkouts under
`~/Documents/Projects`, including new clones. It uses Git's configuration-based
hooks and runs alongside repository hooks. The configured hook needs Git with
`git hook list` support and Python 3.9 or later. The three signed Android release
wrappers also run their bundled copy before building.
