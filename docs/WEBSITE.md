# GitHub Pages website

Source: `docs/`. No build step, frameworks, external fonts or analytics. The project screenshots are reused from the repository; the website orb, landscape and generic icons are original SVG. The historical directory contains 1010 references, not downloadable media. The optional notification sound is an original synthetic arpeggio and does not play automatically.

## Publish

In Settings → Pages → Build and deployment, choose **GitHub Actions** if Pages is not enabled. The Deploy Aero website workflow publishes the docs directory. Alternatively select Deploy from a branch, main, /docs, and use GitHub's built-in publication instead of the workflow. Enable only one method.

## SEO

Separate static English and Brazilian Portuguese pages with hreflang alternates, canonical URLs, crawlable HTML content, meta descriptions, Open Graph, Twitter cards, JSON-LD, internal navigation, sitemap.xml, robots.txt and a 404 page are provided. Submit the sitemap to Google Search Console using a verified URL-prefix property; GitHub project sites cannot control the owner-domain root robots.txt, so the project-level robots file is supplementary. Indexing and ranking are not guaranteed. No Search Console verification token is included.

Run locally: `python3 -m http.server 8000 --directory docs`.
