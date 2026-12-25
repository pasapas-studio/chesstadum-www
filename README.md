# Chesstadum website

The marketing site for Chesstadum, served by GitHub Pages at https://www.chesstadum.com. It's plain
HTML and CSS built by `build.py`, a small Python script with no dependencies, in English, French
and Spanish. It loads no scripts, sets no cookies and uses no third-party fonts or services.

## Build and preview

```sh
python3 build.py          # builds into _site/
python3 build.py serve    # builds, then serves http://localhost:8000 like GitHub Pages
```

Pushing to `main` builds and deploys the site with `.github/workflows/pages.yml`.

## Where things are

| Path | What |
| --- | --- |
| `config.json` | Site URL, App Store ID and link, Google Play link, support email, languages, feature flags |
| `content/<lang>/site.json` | The header, footer and 404 text, and all of the home page copy |
| `content/<lang>/<page>.html` | Privacy, Terms, Support and Acknowledgements; each opens with a JSON comment holding its title and description |
| `static/` | Copied as is: CSS, fonts, images, icons, `CNAME` |
| `scripts/screens.sh` | Converts App Store screenshots into the site's sizes |
| `scripts/brand/` | Renders the app icon, favicon and Open Graph images |

English pages live at the root (`/privacy`), French and Spanish under `/fr/` and `/es/`.
The app links to `/terms`, `/privacy` and `/support`, so those paths must keep working.

## Common changes

**Swap the screenshots.** Export the 6.9-inch iPhone screenshots (1320 × 2868) from fastlane, then:

```sh
scripts/screens.sh path/to/en-US en
scripts/screens.sh path/to/fr-FR fr   # optional: a language without its own set uses English
scripts/screens.sh path/to/es-ES es
python3 scripts/brand/render.py       # refreshes the Open Graph images, which show 01-today
```

File names need the scene number and name, as fastlane writes them (`…01-today.png` through
`…07-challenge.png`). The home page uses all of them except 05-weakness, plus four scenes for the
1.1 training modes (08-lesson, 09-moments, 10-time-trouble, 11-opening-repair) that aren't in the
App Store set: they were framed with the app's MarketingFrameRenderer (`make frames` with the mode
renders as raw input) and converted with `scripts/screens.sh`, so rerun both when they change.
The alt text is in each `site.json` under `home.screens`.

**Turn on the Firebase section of the privacy policy.** When Crashlytics and Analytics ship in the
app, set `"firebase": true` under `flags` in `config.json`. Each privacy policy keeps the text
for both states between `<!--if:firebase-->` and `<!--if:!firebase-->` markers. Check that text
against what the app actually sends, and update the App Store privacy answers at the same time.

**Turn on Google Play.** Set `"play_store": true` under `flags` in `config.json` only once the
Android app's Google Play listing is live, never before: until then the site must not mention Android.
The flag adds Google's "Get it on Google Play" badge next to the App Store badge in the hero and the
closing call to action, the hero note and device answer under `play_store` in each `site.json` (which can use the markers below too), the
Google trademark line in the footer, and the Android text in Support, Terms, Privacy and
Acknowledgements. That text sits between `<!--if:play_store-->` and `<!--endif-->` markers, with
`<!--if:!play_store-->` around the iPhone-only text it replaces (blocks can nest), and `site.css`
uses `/*if:play_store*/` the same way. The markers are placed so that, with the flag off, the built
pages are byte-identical to a site without any Android text. The badges in
`static/img/badges/<locale>-google-play.png` are Google's official PNGs from
play.google.com/intl/en_us/badges with only the transparent padding cropped: don't recolour,
redraw or resize them below the App Store badge's height. When you flip the flag, update the "Last
updated" date of Terms and Privacy and check Privacy against the Play Console Data safety answers.

**Change legal text.** The site names no prices: the App Store shows them, so a price change needs no site update.
Update the "Last updated" date in a legal page's JSON comment when its text changes. The English
version prevails, so change English first, then French and Spanish.

## Brand

Colours and type follow the app's DesignSystem (`DSColor`, `DSFont`): SF Pro Rounded where the
system has it, and self-hosted Nunito elsewhere. The Knight mark and the mentors in
`static/img/` are exported as SVG from the app's own polygon artwork (`DesignSystem/Illustrations`).
