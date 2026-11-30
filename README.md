# Serbia Open Data website

The Serbian Latin homepage lists the published Android apps. The site also has a standalone privacy policy and terms of service.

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
