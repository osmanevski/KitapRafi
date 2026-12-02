# Handoff

## Identity

- Task: TASK-20260915-005-seo-crawl-basics
- From role/agent: implementer (Claude Code, Opus 5.5)
- To role/agent: reviewer (separate session), then integration
- Branch: agent/TASK-20260915-005-seo-crawl-basics (rebased on main `c669984`)
- Commit or diff: `git diff main...agent/TASK-20260915-005-seo-crawl-basics`

## Result

`/kitaprafi/sitemap.xml` lists the two public catalog URLs under
`https://osmanevski.com/kitaprafi/`. The classic and exhibition pages carry
canonicals on `osmanevski.com/kitaprafi/...`; the admin panel carries
`noindex, nofollow`. No file names `kitaprafi.osmanevski.com` as canonical. The
terminal catalog (`public/vt/`) is untouched.

## Changed artifacts

- `public/sitemap.xml`: new; `/kitaprafi/` and `/kitaprafi/klasik/`.
- `public/admin.html`: robots noindex meta.
- `public/kitaplar.html`: canonical `https://osmanevski.com/kitaprafi/klasik/`.
- `public/index.html`: canonical `https://osmanevski.com/kitaprafi/sergi`.
- `README.md`: live address is `osmanevski.com/kitaprafi/`; subdomain redirects.
- Task card: scope and progress.

## Verification evidence

| Command or check | Result | Notes |
|---|---|---|
| `npm test` | pass | exit 0 |
| `node scripts/test-terminal-catalog.mjs` | pass | |
| `xmllint --noout public/sitemap.xml` | pass | |
| Temp copy, `PORT=3917 node server.js` | pass | `/sitemap.xml` 200 `application/xml`; `/robots.txt` 404 (intended) |
| Local vs live diff | pass | klasik, sergi, admin differ only by the one added SEO line; live `/kitaprafi/` equals `public/vt/index.html` byte for byte |
| Live file hashes vs main | pass | container `/app/public/*`, host `/opt/kitaprafi/public/vt/*` and `server.js` equal `main` |

## Deviations

- Removed the earlier `public/robots.txt`: crawlers read robots only at the host
  root, so it would be dead weight under `/kitaprafi/`. Owner instruction
  (2026-12-02) moved canonical addresses from the subdomain to the path.

## Remaining risks and assumptions

- Deploy requires `docker compose build` + `up -d` on the server because the
  container (not Caddy) serves the changed files. `data/` and `uploads/` are
  volumes and stay intact.
- Root `https://osmanevski.com/robots.txt` lists only the root sitemap; the
  `osmanevski.com` repository should add
  `Sitemap: https://osmanevski.com/kitaprafi/sitemap.xml`, or the sitemap is
  submitted directly in Search Console.

## Next action

- Reviewer: independent review of scope, URLs and deploy risk.

## Deployment (2026-12-02)

- Rollback: `cd /opt/kitaprafi && git reset --hard d7b4df8` is not needed for
  the container; run `docker tag kitaprafi:onceki-20261202-seo kitaprafi:latest
  && docker compose up -d --no-build`.
- Post-deploy checks passed; see the task card's last progress entry.
