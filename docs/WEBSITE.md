# GitHub Pages website

Source: `docs/`. No build step, frameworks, external fonts or analytics. The project screenshots are reused from the repository; the website orb, landscape and generic icons are original SVG. The historical directory contains 1010 references, not downloadable media. The optional notification sound is an original synthetic arpeggio and does not play automatically.

## Publish

In Settings → Pages → Build and deployment, choose **GitHub Actions** if Pages is not enabled. The Deploy Aero website workflow publishes the docs directory. Alternatively select Deploy from a branch, main, /docs, and use GitHub's built-in publication instead of the workflow. Enable only one method.

## SEO

Separate static English and Brazilian Portuguese pages with hreflang alternates, canonical URLs, crawlable HTML content, meta descriptions, Open Graph, Twitter cards, JSON-LD, internal navigation, sitemap.xml, robots.txt and a 404 page are provided. Submit the sitemap to Google Search Console using a verified URL-prefix property; GitHub project sites cannot control the owner-domain root robots.txt, so the project-level robots file is supplementary. Indexing and ranking are not guaranteed. No Search Console verification token is included.

Run locally: `python3 -m http.server 8000 --directory docs`.

## Desktop redesign

Inspired by [WebWin7](https://github.com/goph-R/WebWin7) by Gábor László (MIT), reference commit `9b7d3404de8fec2e022871a873bca7bda3910992`. Uses the same vendored [7.css](https://github.com/khang-nd/7.css) v0.21.0, with MIT notices in `assets/licenses/`. The multi-window manager is a new implementation inspired by WebWin7. Original wallpaper and app icon artwork; the existing AeroThemePlasma SevenStart orb sprite is reused. No third-party photo was copied. The static pages preserve search indexability and the full nostalgia catalogue.

## Windows 7 icon set

The site now uses selected ICO assets from the [Visnalize icon collection](https://github.com/Visnalize/win7-icons), hosted locally to avoid external runtime dependencies. See [source and rights information](assets/win7-icons/CREDITS.md). The calculator has no exact matching icon in the source set, so its original SVG remains. Category icons in the nostalgia archive are not necessarily the individual app logos.
