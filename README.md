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
