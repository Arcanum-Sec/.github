---
name: js-dependency-confusion
description: >-
  Harvest the COMPLETE JavaScript surface of a target web property — live and
  historical, with nothing missing — then mine it for internal/private package
  names to assess the customer's dependency-confusion risk. USE WHEN asked to
  enumerate a site's JS, find internal npm/package names, hunt for dependency
  confusion / namesquatting exposure, or produce a supply-chain risk report for
  a web target. Orchestrates the `recon` and `interceptor` (spider) skills for
  live JS (the interceptor executes lazy-loaded/SPA chunks), `waybackurls` for
  historical JS, dedupes and downloads every script, then analyzes bundles and
  source maps for unclaimed internal packages.
---

# JS Dependency-Confusion Recon

## Goal

Give the customer a defensible answer to one question:

> "If an attacker published a package with one of the internal names baked into
> your shipped JavaScript, would your build or your users pull it?"

To answer that we need the target's **entire JavaScript footprint** — every
live script (including SPA/lazy-loaded chunks that only appear after execution)
AND every historical script that was ever exposed (old bundles often leak
internal package names that the current build no longer shows). Then we extract
package identifiers and check which "internal-looking" names are **unclaimed on
the public npm registry** — those are the dependency-confusion exposures.

This skill is an **orchestrator**. It chains three collection sources into one
deduplicated corpus and runs a single analyzer over it:

| Source | Skill / Tool | Why |
| --- | --- | --- |
| Live JS (rendered) | **Interceptor** (open-source spider by Ron Eddings) via the `interceptor` skill | Spiders the site AND executes lazy loading, so dynamically-imported webpack/Vite chunks are captured — a plain crawler misses these. |
| Live JS (surface/asset enum) | **`recon` skill** | Broad asset + subdomain/endpoint discovery so we don't miss script hosts (CDNs, `static.`, `assets.` subdomains). |
| Historical JS | **`waybackurls`** | Pulls every `.js` URL the Wayback Machine / CommonCrawl ever saw — old bundles frequently leak internal package names. |

## Workflow

Run the phases in order. Phases 1–3 collect URLs; Phase 4 downloads + dedupes;
Phase 5 analyzes; Phase 6 reports.

### Phase 0 — Scope & setup

1. Confirm the **target domain(s)** and that the engagement is **authorized**
   (this is active recon against a customer's property). Record scope.
2. Pick a workdir, e.g. `./ddc-<target>-<date>/`. Everything lands there.
3. Check tooling: `bash scripts/collect_js.sh --check`. It reports which of
   `waybackurls`, `gau`, `curl`, `python3` are present and how to install any
   missing ones.

### Phase 1 — Live JS via Interceptor (the `interceptor` spider skill, primary)

**Interceptor** is the open-source web spider by **Ron Eddings**. It is the
centerpiece for live JS because it **renders the page and triggers lazy
loading**, capturing dynamically-imported chunks a static crawler never sees.
Invoke it through your local `interceptor` skill (point that skill at wherever
Interceptor is installed; this orchestrator only needs its output files).

1. Invoke the **`interceptor`** skill against the target with spidering enabled
   and lazy-load/scroll execution on. Point it at the in-scope origin(s).
2. Have it emit the list of every script/network request URL ending in `.js`
   (and `.mjs`, `.cjs`, source maps `.js.map`). Save to
   `<workdir>/live_interceptor.txt` (one URL per line — the integration contract
   `collect_js.sh` reads).
3. If Interceptor can also dump response bodies, save them under
   `<workdir>/raw/live/` — that preserves auth-gated/dynamically-rendered chunks
   exactly as served and saves a re-download.

> If the `interceptor` skill isn't wired up in this environment, fall back to a
> headless render (`katana -jc -d 3` or a Playwright crawl with scroll) writing
> the same `live_interceptor.txt`, but note in the report that lazy-load
> fidelity may be reduced versus Interceptor.

### Phase 2 — Asset & host enumeration via the `recon` skill

1. Invoke the **`recon`** skill on the target to enumerate subdomains and asset
   hosts (CDN, `static.`, `assets.`, `cdn.`, app subdomains).
2. Feed any additional in-scope JS-hosting origins it finds back into Phase 1's
   interceptor run and into Phase 3's wayback run, so collection is exhaustive.
3. Save discovered hosts to `<workdir>/hosts.txt`.

### Phase 3 — Historical JS via waybackurls

Run the collector, which wraps `waybackurls` (+ `gau` if present):

```bash
bash scripts/collect_js.sh --target example.com --workdir ./ddc-example-<date> \
  --hosts ./ddc-example-<date>/hosts.txt
```

This produces `<workdir>/historical_js.txt` (all `.js`/`.map` URLs ever seen)
and merges Phases 1–3 into one deduplicated `<workdir>/all_js_urls.txt`.

### Phase 4 — Download everything & dedupe by content

```bash
bash scripts/collect_js.sh --download --workdir ./ddc-example-<date>
```

- Downloads every URL in `all_js_urls.txt` into `<workdir>/raw/`.
- Skips dead historical URLs gracefully (logs them) so a 404 never aborts the run.
- Dedupes by **SHA-256 of content**, not URL — the same bundle served from many
  URLs is stored once. Writes a manifest mapping hash → original URL(s).
- Result: `<workdir>/corpus/` holds the complete, unique JS, with
  `<workdir>/manifest.json` linking every file back to where it came from.

> Completeness check: the goal is "nothing missing." Cross-check that every
> host in `hosts.txt` and every chunk referenced inside already-downloaded
> bundles (webpack chunk maps) is present. The collector re-queues any chunk
> URLs it discovers inside downloaded bundles (one extra pass) so dynamically-
> named chunks are pulled too.

### Phase 5 — Analyze for internal packages & dependency confusion

```bash
python3 scripts/analyze_packages.py --corpus ./ddc-example-<date>/corpus \
  --manifest ./ddc-example-<date>/manifest.json \
  --out ./ddc-example-<date>/report
```

The analyzer mines each file for package identifiers from many signals
(see `scripts/analyze_packages.py` header for the full list):

- `require('pkg')`, `import … from 'pkg'`, dynamic `import('pkg')`
- Source-map `sources` arrays and `node_modules/<pkg>/…` path fragments
- Webpack/Vite bundle comments and module-id maps
- `package.json` / lockfile fragments accidentally bundled

It normalizes each to a real npm package name (handles `@scope/name`), then
classifies risk by checking the **public npm registry**:

| npm registry result | Meaning | Risk |
| --- | --- | --- |
| `@scope` unclaimed | Whole internal scope is grabbable | **CRITICAL** |
| package 404 (unscoped, internal-looking) | Name is publishable by anyone | **HIGH** |
| package exists but published by a non-org / mismatched maintainer | Possible existing squat | **REVIEW** |
| package exists, well-known public dep | Normal third-party dep | INFO |

"Internal-looking" heuristics: scoped names, names containing the customer's
brand/keywords (pass `--brand acme,acmecorp`), names absent from the public
registry, and names that look private (e.g. `internal`, `private`, `corp`,
`api-client`, monorepo-style `@acme/*`).

If the registry is unreachable (restricted network), every candidate is marked
`UNKNOWN — verify manually` and the report says so explicitly rather than
silently dropping them.

### Phase 6 — Report to the customer

The analyzer writes:

- `report/dependency-confusion.md` — executive + technical findings, each
  flagged package with: the name, npm status, risk rating, and the exact JS
  file(s)/URL(s) it was found in (so the customer can verify).
- `report/packages.csv` — every package identifier discovered, classification,
  and evidence, for triage.
- `report/internal-candidates.txt` — just the actionable unclaimed names.

Lead the customer summary with the **CRITICAL/HIGH** count and the remediation:
defensively register the unclaimed scopes/names on npm, pin internal packages to
a private registry with scope-locked `.npmrc`, and enable
`--registry`/`always-auth` scoping so a public name can never shadow an internal
one.

## Files

- `scripts/collect_js.sh` — collection + download + content-dedupe driver
  (wraps `waybackurls`/`gau`, merges interceptor + recon output).
- `scripts/analyze_packages.py` — extracts package identifiers from the JS
  corpus and classifies dependency-confusion risk against the npm registry.

## Operating notes

- **Authorization first.** This actively crawls and downloads from the
  customer's infrastructure. Confirm scope before Phase 1.
- **Don't publish anything.** This skill only *checks* the registry; it never
  registers names. Remediation (defensive registration) is the customer's call.
- **Faithful reporting.** If a phase is skipped (e.g. interceptor unavailable)
  or the registry was unreachable, the report must say so — partial corpus and
  unverified verdicts get labeled, never hidden.
