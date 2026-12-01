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
