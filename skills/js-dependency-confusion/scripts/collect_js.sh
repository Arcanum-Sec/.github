#!/usr/bin/env bash
#
# collect_js.sh — collection + download + content-dedupe driver for the
# js-dependency-confusion skill.
#
# Three jobs:
#   1. Gather historical JS URLs via waybackurls (+ gau if present).
#   2. Merge those with live JS URLs produced by the `interceptor` spider skill
#      and host discovery from the `recon` skill into one deduped URL list.
#   3. Download every unique URL, dedupe by content SHA-256, and emit a manifest
#      that maps each stored file back to the URL(s) it came from. A second pass
#      re-queues webpack/Vite chunk URLs referenced inside downloaded bundles so
#      dynamically-named chunks aren't missed.
#
# Usage:
#   collect_js.sh --check
#   collect_js.sh --target example.com --workdir ./ddc-example [--hosts hosts.txt]
#   collect_js.sh --download --workdir ./ddc-example
#
# The interceptor skill should write its live JS URLs to
#   <workdir>/live_interceptor.txt   (one URL per line)
# and, optionally, raw bodies to <workdir>/raw/live/ . This script picks both up
# automatically if present.

set -uo pipefail

TARGET=""
WORKDIR=""
HOSTS=""
MODE="collect"   # collect | download | check

while [ $# -gt 0 ]; do
  case "$1" in
    --target)   TARGET="$2"; shift 2 ;;
    --workdir)  WORKDIR="$2"; shift 2 ;;
    --hosts)    HOSTS="$2"; shift 2 ;;
    --download) MODE="download"; shift ;;
    --check)    MODE="check"; shift ;;
    -h|--help)  grep '^#' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "[!] unknown arg: $1" >&2; exit 2 ;;
  esac
done

have() { command -v "$1" >/dev/null 2>&1; }

# ---- --check ---------------------------------------------------------------
if [ "$MODE" = "check" ]; then
  echo "Tooling check:"
  for t in curl python3 waybackurls gau; do
    if have "$t"; then
      echo "  [ok]   $t -> $(command -v "$t")"
    else
      echo "  [miss] $t"
    fi
  done
  echo
  echo "Install hints if missing:"
  echo "  waybackurls : go install github.com/tomnomnom/waybackurls@latest"
  echo "  gau         : go install github.com/lc/gau/v2/cmd/gau@latest"
  echo "  curl/python3: use your OS package manager"
  echo
  echo "waybackurls is required for historical JS. gau is an optional"
  echo "second historical source (CommonCrawl/OTX/URLScan) and is merged if present."
  exit 0
fi

if [ -z "$WORKDIR" ]; then
  echo "[!] --workdir is required" >&2; exit 2
fi
mkdir -p "$WORKDIR" "$WORKDIR/raw" "$WORKDIR/corpus"

# JS-ish URL filter (keeps .js .mjs .cjs and source maps, query strings allowed).
JS_FILTER='\.(m?js|cjs)(\?|#|$)|\.js\.map(\?|#|$)'

# ---------------------------------------------------------------------------
# Collect mode: build all_js_urls.txt from historical + live + recon sources.
# ---------------------------------------------------------------------------
if [ "$MODE" = "collect" ]; then
  if [ -z "$TARGET" ]; then
    echo "[!] --target is required for collection" >&2; exit 2
  fi

  # Domains to query historically: the target plus any recon-discovered hosts.
  DOMAINS_FILE="$WORKDIR/.domains.txt"
  : > "$DOMAINS_FILE"
  echo "$TARGET" >> "$DOMAINS_FILE"
  if [ -n "$HOSTS" ] && [ -f "$HOSTS" ]; then
    cat "$HOSTS" >> "$DOMAINS_FILE"
  fi
  sort -u "$DOMAINS_FILE" -o "$DOMAINS_FILE"

  HIST="$WORKDIR/historical_js.txt"
  : > "$HIST"
  if have waybackurls; then
    echo "[*] waybackurls over $(wc -l < "$DOMAINS_FILE") domain(s)..."
    while read -r d; do
      [ -z "$d" ] && continue
      waybackurls "$d" 2>/dev/null
    done < "$DOMAINS_FILE" | grep -Ei "$JS_FILTER" >> "$HIST"
  else
    echo "[!] waybackurls not installed — historical JS will be incomplete."
    echo "    install: go install github.com/tomnomnom/waybackurls@latest"
  fi
  if have gau; then
    echo "[*] gau (extra historical source)..."
    while read -r d; do
      [ -z "$d" ] && continue
      gau "$d" 2>/dev/null
    done < "$DOMAINS_FILE" | grep -Ei "$JS_FILTER" >> "$HIST"
  fi
  sort -u "$HIST" -o "$HIST"
  echo "[*] historical JS URLs: $(wc -l < "$HIST")"

  # Live JS from the interceptor skill (if it dropped its output here).
  LIVE="$WORKDIR/live_interceptor.txt"
  if [ -f "$LIVE" ]; then
    grep -Ei "$JS_FILTER" "$LIVE" | sort -u > "$WORKDIR/.live_js.txt" || true
    echo "[*] live (interceptor) JS URLs: $(wc -l < "$WORKDIR/.live_js.txt")"
  else
    : > "$WORKDIR/.live_js.txt"
    echo "[!] $LIVE not found — run the interceptor spider skill first and have"
    echo "    it write live .js URLs there (one per line). Continuing with"
    echo "    historical only for now."
  fi

  ALL="$WORKDIR/all_js_urls.txt"
  cat "$HIST" "$WORKDIR/.live_js.txt" 2>/dev/null | sed 's/[[:space:]]*$//' \
    | grep -E '^https?://' | sort -u > "$ALL"
  echo "[*] merged unique JS URLs: $(wc -l < "$ALL")  -> $ALL"
  echo "[*] next: collect_js.sh --download --workdir $WORKDIR"
  exit 0
fi

# ---------------------------------------------------------------------------
# Download mode: fetch every URL, dedupe by content hash, build manifest, then
# one extra pass to pull chunk URLs referenced inside downloaded bundles.
# ---------------------------------------------------------------------------
if [ "$MODE" = "download" ]; then
  ALL="$WORKDIR/all_js_urls.txt"
  if [ ! -f "$ALL" ]; then
    echo "[!] $ALL not found — run collection first." >&2; exit 2
  fi
  have curl || { echo "[!] curl required for --download" >&2; exit 2; }
  have python3 || { echo "[!] python3 required for manifest/dedupe" >&2; exit 2; }

  DEAD="$WORKDIR/dead_urls.txt"; : > "$DEAD"
  MAP="$WORKDIR/.url_hash.tsv";  : > "$MAP"   # url \t sha256 (empty if failed)
  UA="Mozilla/5.0 (compatible; arcanum-ddc-recon/1.0)"

  download_one() {
    # $1 url -> prints "<sha>\t<url>" on success, logs dead otherwise
    local url="$1" tmp sha
    tmp="$(mktemp)"
    if curl -fsSL --max-time 30 -A "$UA" "$url" -o "$tmp" 2>/dev/null \
        && [ -s "$tmp" ]; then
      sha="$(sha256sum "$tmp" | awk '{print $1}')"
      if [ ! -f "$WORKDIR/corpus/$sha.js" ]; then
        mv "$tmp" "$WORKDIR/corpus/$sha.js"
      else
        rm -f "$tmp"
      fi
      printf '%s\t%s\n' "$url" "$sha" >> "$MAP"
    else
      rm -f "$tmp"
      echo "$url" >> "$DEAD"
    fi
  }

  total=$(wc -l < "$ALL"); i=0
  echo "[*] downloading $total URLs..."
  while read -r url; do
    [ -z "$url" ] && continue
    i=$((i+1))
    download_one "$url"
    [ $((i % 25)) -eq 0 ] && echo "    $i/$total"
  done < "$ALL"

  # Extra pass: discover chunk URLs referenced inside downloaded bundles
  # (webpack publicPath + chunk maps, Vite preload). Re-queue any not yet seen.
  echo "[*] scanning bundles for referenced chunk URLs (one extra pass)..."
  EXTRA="$WORKDIR/.chunk_urls.txt"; : > "$EXTRA"
  grep -rhoE 'https?://[^"'"'"' ]+\.(m?js|cjs)' "$WORKDIR/corpus" 2>/dev/null \
    | sort -u > "$EXTRA" || true
  comm -23 "$EXTRA" <(cut -f1 "$MAP" | sort -u) 2>/dev/null \
    > "$WORKDIR/.chunk_new.txt" || true
  newc=$(wc -l < "$WORKDIR/.chunk_new.txt" 2>/dev/null || echo 0)
  if [ "${newc:-0}" -gt 0 ]; then
    echo "    found $newc new chunk URL(s), fetching..."
    while read -r url; do
      [ -z "$url" ] && continue
      download_one "$url"
    done < "$WORKDIR/.chunk_new.txt"
  fi

  # Build manifest.json: sha -> {file, urls:[...]}
  python3 - "$MAP" "$WORKDIR/manifest.json" <<'PY'
import sys, json, collections
mapf, outf = sys.argv[1], sys.argv[2]
by_hash = collections.defaultdict(list)
with open(mapf) as fh:
    for line in fh:
        line = line.rstrip("\n")
        if "\t" not in line:
            continue
        url, sha = line.split("\t", 1)
        if sha:
            by_hash[sha].append(url)
manifest = {sha: {"file": f"corpus/{sha}.js", "urls": sorted(set(urls))}
            for sha, urls in by_hash.items()}
with open(outf, "w") as fh:
    json.dump(manifest, fh, indent=2)
print(f"[*] manifest: {len(manifest)} unique JS files -> {outf}")
PY

  echo "[*] dead/unfetchable URLs: $(wc -l < "$DEAD") (logged in $DEAD)"
  echo "[*] corpus ready -> $WORKDIR/corpus  (analyze with analyze_packages.py)"
  exit 0
fi
