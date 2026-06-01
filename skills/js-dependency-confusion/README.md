# js-dependency-confusion

A Claude skill that harvests a web target's **complete JavaScript surface** —
live and historical — and analyzes it for **internal/private package names** to
assess the customer's **dependency-confusion** risk.

It orchestrates three collection sources into one deduplicated corpus:

- **Interceptor** (open-source spider by **Ron Eddings**), driven via the
  `interceptor` skill — live JS, including lazy-loaded SPA/webpack/Vite chunks
  that a static crawler misses.
- The **`recon`** skill — subdomain/asset-host enumeration so no JS-hosting
  origin (CDN, `static.`, `assets.`) is missed.
- **`waybackurls`** (+ `gau` if present) — historical JS, since old bundles in
  the Wayback Machine routinely leak internal package names.

Then `analyze_packages.py` mines every bundle and source map for package
identifiers and classifies each against the public npm registry:

| npm result | Risk |
| --- | --- |
| `@scope` unclaimed | **CRITICAL** |
| internal-looking name 404 on npm | **HIGH** |
| exists but possibly squatted / unverified publisher | **REVIEW** |
| well-known public dependency | INFO |
| registry unreachable | UNKNOWN (verify manually) |

## Layout

```
js-dependency-confusion/
├── SKILL.md                     # skill definition + 6-phase workflow
├── README.md                    # this file
└── scripts/
    ├── collect_js.sh            # collect (wayback) + merge + download + content-dedupe
    └── analyze_packages.py      # extract package names + npm risk classification
```

## Quick start

```bash
WD=./ddc-example.com-$(date +%F)

# 0. tooling
bash scripts/collect_js.sh --check

# 1. run the interceptor skill -> writes $WD/live_interceptor.txt
# 2. run the recon skill       -> writes $WD/hosts.txt

# 3. historical + merge
bash scripts/collect_js.sh --target example.com --workdir "$WD" --hosts "$WD/hosts.txt"

# 4. download everything, dedupe by content hash
bash scripts/collect_js.sh --download --workdir "$WD"

# 5. analyze + report
python3 scripts/analyze_packages.py --corpus "$WD/corpus" \
  --manifest "$WD/manifest.json" --out "$WD/report" --brand example,examplecorp
```

Deliverables land in `$WD/report/`:
- `dependency-confusion.md` — executive + technical findings with evidence URLs
- `packages.csv` — every identifier, classification, evidence
- `internal-candidates.txt` — the actionable unclaimed names

## Notes

- **Authorized engagements only** — this actively crawls and downloads from the
  customer's infrastructure.
- The skill only **checks** the npm registry; it never registers names.
  Defensive registration is the customer's remediation step.
- If a phase is skipped or the registry was unreachable, the report says so —
  partial corpora and unverified verdicts are labeled, never hidden.
