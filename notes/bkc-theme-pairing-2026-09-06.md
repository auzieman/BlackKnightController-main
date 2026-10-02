# BKC issue — BlackKnight dark / Auzietek light pairing

September 6, 2026. Operator asked to mix public-site branding into BKC
themes: Auzietek is the light side, BlackKnight is dark mode.

Kanboard sync pending.

## Decision

Two themes, not four.

- `blackknight-dark` (default): existing ember/teal night cockpit.
- `auzietek-light`: public-lane ivory, steel rail, amber, muted cyan.
  Matches `docs/remote-sites/auzietek-beta-site-direction.md` (warm
  off-white, editorial, solarized-style accents).

Lancelot palettes were dropped. Old keys alias over:
`blackknight-light` / `lancelot-light` → Auzietek;
`lancelot-dark` → BlackKnight.

## What landed

- `static/main.css` theme tokens + chrome/card surfaces on vars
- `static/js/theme.js` persist `bkc-theme` and swap sidebar brand copy
- `html_templates/base.html.j2` topbar picker + FOUC script

Light-side brand block: Auzietek / BlackKnightController / Public proof
lane. Dark-side stays Resource Ops.

## Verify

Needs a live BKC that serves this `static/` and `html_templates/`.
bkc.edge image does not bind those paths yet. Do not overwrite the
Aug 28 edge executor while testing CSS.

September 6, 2026 10:28 PDT — shot `~/.e/e/shots/shot-2026-09-06_10-25-20.jpg`.
Crest cropped to griffin-only (`auzietek-crest-mark.png`). Theme control
labeled and also pinned to the rail so Pipelines/Graph/Inventory get it.
Metric tiles, meta boxes, and graph workbench use theme tokens so light
mode is not leftover charcoal/white-on-cream.

September 6, 2026 10:06 PDT — theme control is a popping menu, not a
flat select. Dark side uses the public BlackKnight shield mark and
midnight ice-cyan tokens from blackknightcontroller.com. Light side
uses the Auzietek griffin crest. Files:
`static/brand/`, `_macros.html.j2` `theme_switch`, rail/brand logos.

September 6, 2026 10:00 PDT — bind-mounted laptop theme files on
`blackknight_bkc` only. NFS:
`/mnt/swarm/blackknightcontroller/runtime/ui/{main.css,js/theme.js,base.html.j2}`.
Workers untouched. Executor binds untouched.

September 6, 2026 09:57 PDT — edge `admin` hash was stale (created)
2026-05-03). Current stack `BKC_BOOTSTRAP_ADMIN_PASSWORD` did not match
because bootstrap only runs on an empty users table. Reset `admin` to
the shared lab secret. Backup:
`/mnt/swarm/blackknightcontroller/runtime/dictionaries/bkc.db.bak-20260906-admin-reset`.
`pipeline-api` unchanged. Plaintext not stored here. Kanboard sync
pending.

September 6, 2026 12:03 PDT — operator: form rows were white on
white, not a hidden power gate. Native inputs ignored the gradient
fill and kept ice-white text. Labels were hardcoded `#cbd9ef`. Added
solid `--input-bg`, tokenized labels/placeholders, option + autofill
colors. CSS bind only; no Swarm bounce.

September 6, 2026 10:42 PDT — operator: leave leftover styles for now;
shield crop is good. `/resources` is the beta Company Mind shell
(`html_templates/beta/home.html.j2` + `static/beta/beta.css`), not the
legacy graph, so it never sees `data-theme`. Pipelines/inventory still
have hardcoded dark islands. Theme work paused.
