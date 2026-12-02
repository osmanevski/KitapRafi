---
id: TASK-20260915-005-seo-crawl-basics
status: in_progress
risk: low
owner: human
orchestrator: opus-5-claude-code
implementer: opus-5-claude-code
reviewer: unassigned
branch: agent/TASK-20260915-005-seo-crawl-basics
base_ref: main
blocked_on: none
created: 2026-09-15
updated: 2026-09-15
---

# SEO crawl basics: robots.txt, sitemap.xml, admin noindex

## Goal

The live site answers `/robots.txt` and `/sitemap.xml` with 200 instead of 404,
so the sitemap can be submitted to Google Search Console (property
`osmanevski.com`, DNS-verified 2026-09-15). The admin panel tells crawlers not
to index it.

## Non-goals

- No per-book URLs or server-side rendering. The site renders all book content
  client-side from `/api/books`; that is the real indexability gap and needs its
  own card and a human product decision.
- No changes to `server.js`, `data/`, `uploads/`, or `public/index.html`.
- No deployment.

## Context entry points

- `server.js`: `express.static(public)` already serves any file in `public/`.
- Live check 2026-09-15: `/robots.txt` and `/sitemap.xml` returned 404;
  `/`, `/kitaplar.html`, `/admin.html` returned 200 with no robots meta.

## Allowed change scope

- `public/robots.txt` (new), `public/sitemap.xml` (new).
- `public/admin.html` (one `<meta name="robots">` line in `<head>` only).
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

- [x] Local server serves `/robots.txt` as `text/plain` and `/sitemap.xml` as XML, both 200.
- [x] `sitemap.xml` is well-formed XML and lists only public, 200-returning URLs.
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
