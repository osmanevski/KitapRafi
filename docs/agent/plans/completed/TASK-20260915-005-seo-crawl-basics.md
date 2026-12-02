---
id: TASK-20260915-005-seo-crawl-basics
status: completed
risk: low
owner: human
orchestrator: opus-5-claude-code
implementer: opus-5-claude-code
reviewer: opus-reviewer (separate Claude Code session)
branch: agent/TASK-20260915-005-seo-crawl-basics
base_ref: main
blocked_on: none
created: 2026-09-15
updated: 2026-12-02
---

# SEO crawl basics: sitemap.xml, path canonicals, admin noindex

## Goal

The site lives under `https://osmanevski.com/kitaprafi/` (moved there
2026-09-24; `kitaprafi.osmanevski.com` only 308-redirects). The app answers
`https://osmanevski.com/kitaprafi/sitemap.xml` with 200 so it can be submitted to
Google Search Console (property `osmanevski.com`). Every canonical URL uses
`https://osmanevski.com/kitaprafi/...`; the subdomain is never canonical. The
admin panel tells crawlers not to index it.

## Non-goals

- No per-book URLs or server-side rendering. The site renders all book content
  client-side from `/api/books`; that is the real indexability gap and needs its
  own card and a human product decision.
- No changes to `server.js`, `data/`, `uploads/`, or `public/vt/` (the live
  terminal catalog already carries `canonical https://osmanevski.com/kitaprafi/`).
- No `robots.txt` in this app: robots rules are read only at the host root
  (`osmanevski.com/robots.txt`, owned by the `osmanevski.com` repository).
- No deployment.

## Context entry points

- `server.js`: `express.static(public)` already serves any file in `public/`.
- Live check 2026-09-15: `/robots.txt` and `/sitemap.xml` returned 404;
  `/`, `/kitaplar.html`, `/admin.html` returned 200 with no robots meta.

## Allowed change scope

- `public/sitemap.xml` (new).
- `public/admin.html` (one `<meta name="robots">` line in `<head>` only).
- `public/kitaplar.html`, `public/index.html` (one `<link rel="canonical">` line each).
- `README.md` (live site address only).
- The task and handoff artifacts for this task id.

## Constraints and approval boundaries

- `robots.txt` must not disallow `/api/`: Googlebot needs `/api/books` to render
  the page content.
- The admin panel is excluded with `noindex`, not with a robots `Disallow`; a
  disallowed URL cannot have its `noindex` read and may still be indexed.
- Deployment, PM2 restart and SSH need explicit human authorization.

## Dependencies

- Search Console sitemap submission is done by the human owner after deploy.

## Acceptance criteria

- [x] Local server serves `/sitemap.xml` as XML, 200; no app-level `robots.txt`.
- [x] `sitemap.xml` is well-formed XML and lists only `https://osmanevski.com/kitaprafi/` URLs that return 200 live.
- [x] No file uses `kitaprafi.osmanevski.com` as a canonical address.
- [x] Locally served pages differ from live only in the SEO lines.
- [x] `/admin.html` contains `<meta name="robots" content="noindex, nofollow">`.
- [x] `npm test` passes.
- [x] Diff touches only the allowed change scope.

## Verification

```text
npm test
xmllint --noout public/sitemap.xml
PORT=<free> node server.js  # in a temp copy, then curl the three paths
git diff --stat main...HEAD
```

## Progress and decisions

- 2026-09-15: Opened from the OsmanOS SEO-Audit project, layer 0 (measurement
  ground). Sitemap is static because the site has only two public URLs.
- 2026-09-15: Implemented. `npm test` passed; `xmllint --noout` passed. A
  temporary copy outside the repo served `/robots.txt` 200 `text/plain`,
  `/sitemap.xml` 200 `application/xml`, `/kitaplar.html` 200, and `/admin.html`
  carried the noindex meta. Changes left uncommitted for the human owner; not
  deployed.
- 2026-12-02: Rebased onto main `c669984` (clean; the branch never touched
  page files). Owner asked for `osmanevski.com/kitaprafi` instead of the
  subdomain. Removed `public/robots.txt` (a robots file under `/kitaprafi/` is
  never read by crawlers), moved sitemap URLs to `osmanevski.com/kitaprafi/` and
  `/kitaprafi/klasik/`, added canonicals for the classic (`/kitaprafi/klasik/`)
  and exhibition (`/kitaprafi/sergi`) pages, fixed the README address. Live
  routing measured from Caddy: `/kitaprafi/` is the host file
  `/opt/kitaprafi/public/vt/index.html`; `/kitaprafi/sitemap.xml`,
  `/kitaprafi/admin.html`, `/kitaprafi/klasik/`, `/kitaprafi/sergi` are proxied
  to the container, so deploy needs an image rebuild. Root `robots.txt` needs a
  `Sitemap: https://osmanevski.com/kitaprafi/sitemap.xml` line in the
  `osmanevski.com` repository (not changed here).
- 2026-12-02: Independent review `docs/agent/reviews/TASK-20260915-005-seo-crawl-basics-opus-r1.md` verdict pass. Status accepted.
- 2026-12-02: Integrated ff-only into main `7cacdd8` and pushed. Deployed on the
  owner's conditional authorization (same view, gates pass, rollback ready):
  server `/opt/kitaprafi` ff from `d7b4df8` to `7cacdd8`, `docker compose build`
  + `up -d`; previous image tagged `kitaprafi:onceki-20261202-seo`
  (`98da038454f5`). After deploy: `/kitaprafi/sitemap.xml` 200
  `application/xml`; klasik, sergi and admin equal the locally verified output;
  the terminal page DOM and a headless screenshot are byte-identical to the
  pre-deploy capture (112 kitap, 105 okundu, 1 okunuyor, 2.533 sayfa, veri
  02.12.2026, Klasik katalog link). Subdomain 308 redirect still works.
