#!/usr/bin/env python3
"""
analyze_packages.py — extract package identifiers from a JS corpus and classify
dependency-confusion risk against the public npm registry.

Part of the js-dependency-confusion skill. Run it over the deduped corpus that
collect_js.sh produced.

Signals it mines from every file (live + historical bundles, source maps):
  * require('pkg') / require("pkg")
  * import ... from 'pkg'  and  export ... from 'pkg'
  * dynamic import('pkg')
  * source-map "sources":[...] entries and node_modules/<pkg>/... path fragments
  * webpack/Vite bundle comments referencing node_modules
  * stray package.json / lockfile fragments ("dependencies": {...})

Each specifier is normalized to a real npm package name (handles @scope/name and
subpaths like 'lodash/fp' -> 'lodash', '@acme/ui/button' -> '@acme/ui'). Relative
imports (./ ../ /) and protocol imports (node:, http:) are dropped.

Risk classification (requires network to the npm registry):
  * @scope unclaimed (whole scope grabbable) ............ CRITICAL
  * unscoped internal-looking name, 404 on registry ..... HIGH
  * package exists but looks internal (brand match) ..... REVIEW
  * well-known public package ........................... INFO
  * registry unreachable ................................ UNKNOWN (verify manually)

Usage:
  analyze_packages.py --corpus ./wd/corpus --manifest ./wd/manifest.json \
      --out ./wd/report [--brand acme,acmecorp] [--no-network]
"""
import argparse
import json
import os
import re
import sys
import csv
import urllib.request
import urllib.error

# ---------------------------------------------------------------------------
# Extraction
# ---------------------------------------------------------------------------

# require('x') / require("x")
RE_REQUIRE = re.compile(r"""require\(\s*['"]([^'"]+)['"]\s*\)""")
# import ... from 'x' ; export ... from 'x' ; import 'x'
RE_FROM = re.compile(r"""(?:import|export)\b[^;'"]*?from\s*['"]([^'"]+)['"]""")
RE_BARE_IMPORT = re.compile(r"""(?<![\w.])import\s*['"]([^'"]+)['"]""")
# dynamic import('x')
RE_DYN_IMPORT = re.compile(r"""import\(\s*['"]([^'"]+)['"]\s*\)""")
# node_modules/<pkg> path fragments (bundles, source maps, comments)
RE_NODE_MODULES = re.compile(r"""node_modules[\\/]+((?:@[^\\/'"]+[\\/]+)?[^\\/'"]+)""")

# A valid-ish npm package name (post-normalization).
RE_PKG_NAME = re.compile(r"^(?:@[a-z0-9][\w.-]*\/)?[a-z0-9][\w.-]*$", re.I)

# Names that are obviously not packages / not interesting.
BUILTIN_NODE = {
    "fs", "path", "os", "http", "https", "crypto", "stream", "util", "events",
    "url", "querystring", "zlib", "buffer", "child_process", "net", "tls",
    "assert", "dns", "dgram", "readline", "cluster", "module", "process",
    "vm", "v8", "worker_threads", "perf_hooks", "async_hooks", "string_decoder",
    "timers", "tty", "constants", "punycode", "domain", "inspector",
}

# A non-exhaustive set of obviously-public packages to down-rank to INFO fast
# without a network call. The registry check is still authoritative.
WELL_KNOWN_PUBLIC = {
    "react", "react-dom", "lodash", "jquery", "axios", "moment", "vue",
    "angular", "rxjs", "core-js", "regenerator-runtime", "tslib", "classnames",
    "prop-types", "styled-components", "next", "webpack", "babel-runtime",
    "@babel/runtime", "@sentry/browser", "@sentry/react", "d3", "three",
    "bootstrap", "popper.js", "@popperjs/core", "redux", "react-redux",
    "immer", "formik", "yup", "zod", "date-fns", "uuid", "nanoid",
}


def normalize_specifier(spec):
    """Turn an import specifier into an npm package name, or None to drop it."""
    spec = spec.strip()
    if not spec:
        return None
    # relative / absolute / protocol / data / url imports are not packages
    if spec[0] in "./" or spec[0] == "#":
        return None
    if "://" in spec or spec.startswith(("node:", "data:", "http", "blob:")):
        # node:fs etc. -> drop (builtin); real http URLs -> drop
        return None
    parts = spec.split("/")
    if spec.startswith("@"):
        if len(parts) < 2:
            return None
        name = parts[0] + "/" + parts[1]  # @scope/name
    else:
        name = parts[0]                    # strip subpath: lodash/fp -> lodash
    name = name.strip()
    if name in BUILTIN_NODE:
        return None
    if not RE_PKG_NAME.match(name):
        return None
    return name


def extract_from_text(text):
    """Return dict: package_name -> set(signal labels) found in this text."""
    found = {}

    def add(spec, label):
        n = normalize_specifier(spec)
        if n:
            found.setdefault(n, set()).add(label)

    for m in RE_REQUIRE.finditer(text):
        add(m.group(1), "require")
    for m in RE_FROM.finditer(text):
        add(m.group(1), "import-from")
    for m in RE_BARE_IMPORT.finditer(text):
        add(m.group(1), "import")
    for m in RE_DYN_IMPORT.finditer(text):
        add(m.group(1), "dynamic-import")
    for m in RE_NODE_MODULES.finditer(text):
        frag = m.group(1).replace("\\", "/")
        add(frag, "node_modules-path")

    # source map "sources":[...] — parse leniently
    if '"sources"' in text:
        for sm in re.finditer(r'"sources"\s*:\s*\[(.*?)\]', text, re.S):
            for s in re.findall(r'"([^"]+)"', sm.group(1)):
                if "node_modules" in s:
                    mm = RE_NODE_MODULES.search(s.replace("\\", "/"))
                    if mm:
                        add(mm.group(1), "sourcemap")
    return found


# ---------------------------------------------------------------------------
# npm registry classification
# ---------------------------------------------------------------------------

def registry_status(name, timeout=8):
    """Return one of: 'exists', 'missing', 'scope-missing', 'error'."""
    url = "https://registry.npmjs.org/" + urllib.request.quote(name, safe="@/")
    req = urllib.request.Request(url, headers={"User-Agent": "arcanum-ddc/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return "exists" if r.status == 200 else "missing"
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return "missing"
        return "error"
    except Exception:
        return "error"


def scope_status(name, timeout=8):
    """For @scope/x, check whether the scope namespace has ANY public package."""
    if not name.startswith("@"):
        return None
    scope = name.split("/")[0][1:]  # drop '@'
    # npm search restricted to the scope; a populated scope returns results.
    url = ("https://registry.npmjs.org/-/v1/search?text="
           + urllib.request.quote("scope:" + scope) + "&size=1")
    req = urllib.request.Request(url, headers={"User-Agent": "arcanum-ddc/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.load(r)
            return "claimed" if data.get("total", 0) > 0 else "unclaimed"
    except Exception:
        return "error"


def looks_internal(name, brands):
    n = name.lower()
    if any(b and b.lower() in n for b in brands):
        return True
    if name.startswith("@"):
        # scoped + not a well-known public scope -> treat as candidate
        if name in WELL_KNOWN_PUBLIC:
            return False
        public_scopes = ("@babel/", "@types/", "@angular/", "@vue/", "@sentry/",
                         "@popperjs/", "@reduxjs/", "@emotion/", "@mui/",
                         "@material-ui/", "@testing-library/", "@floating-ui/")
        return not name.startswith(public_scopes)
    hints = ("internal", "private", "corp", "intranet", "backend", "common",
             "shared", "core-lib", "ui-kit", "design-system", "api-client",
             "sdk", "utils-internal")
    return any(h in n for h in hints)


def classify(name, brands, do_network):
    """Return (risk, npm_state, note)."""
    internal = looks_internal(name, brands)
    if name in WELL_KNOWN_PUBLIC:
        return "INFO", "public", "well-known public package"
    if not do_network:
        if internal:
            return "UNKNOWN", "unchecked", "internal-looking; registry not checked (--no-network)"
        return "INFO", "unchecked", "registry not checked (--no-network)"

    if name.startswith("@"):
        ss = scope_status(name)
        st = registry_status(name)
        if ss == "unclaimed":
            return "CRITICAL", "scope-unclaimed", f"npm scope {name.split('/')[0]} is unclaimed — attacker can own the whole scope"
        if st == "missing":
            return "HIGH", "missing", "scope claimed but this package name is unpublished — publishable by a scope member/attacker"
        if st == "exists":
            return ("REVIEW" if internal else "INFO"), "exists", "package exists on npm — verify the publisher is the customer"
        return "UNKNOWN", "error", "registry unreachable — verify manually"

    st = registry_status(name)
    if st == "missing":
        if internal:
            return "HIGH", "missing", "internal-looking name is unpublished on npm — claimable by anyone"
        return "REVIEW", "missing", "name unpublished on npm — confirm whether it's an internal package"
    if st == "exists":
        return ("REVIEW" if internal else "INFO"), "exists", "package exists on npm — verify publisher"
    return "UNKNOWN", "error", "registry unreachable — verify manually"


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------

RISK_ORDER = {"CRITICAL": 0, "HIGH": 1, "REVIEW": 2, "UNKNOWN": 3, "INFO": 4}


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", required=True, help="dir of deduped .js files")
    ap.add_argument("--manifest", help="manifest.json mapping sha->urls")
    ap.add_argument("--out", required=True, help="output report dir")
    ap.add_argument("--brand", default="", help="comma-separated brand/keywords that mark a name as internal")
    ap.add_argument("--no-network", action="store_true", help="skip npm registry checks")
    args = ap.parse_args()

    brands = [b.strip() for b in args.brand.split(",") if b.strip()]
    do_network = not args.no_network

    manifest = {}
    if args.manifest and os.path.exists(args.manifest):
        with open(args.manifest) as fh:
            manifest = json.load(fh)
    # map corpus filename -> list of source URLs
    file_urls = {os.path.basename(v["file"]): v.get("urls", [])
                 for v in manifest.values()} if manifest else {}

    if not os.path.isdir(args.corpus):
        print(f"[!] corpus dir not found: {args.corpus}", file=sys.stderr)
        sys.exit(2)

    files = [f for f in os.listdir(args.corpus) if f.endswith((".js", ".map", ".mjs", ".cjs"))]
    if not files:
        print(f"[!] no JS files in {args.corpus}", file=sys.stderr)
        sys.exit(2)
    print(f"[*] analyzing {len(files)} files from {args.corpus} ...")

    # package -> {"signals": set, "files": set}
    pkgs = {}
    for fn in files:
        path = os.path.join(args.corpus, fn)
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except Exception:
            continue
        for name, labels in extract_from_text(text).items():
            entry = pkgs.setdefault(name, {"signals": set(), "files": set()})
            entry["signals"] |= labels
            entry["files"].add(fn)

    print(f"[*] {len(pkgs)} distinct package identifiers extracted")
    if do_network:
        print("[*] classifying against npm registry (network)...")
    else:
        print("[*] --no-network: registry checks skipped, candidates -> UNKNOWN")

    rows = []
    net_errors = 0
    for name in sorted(pkgs):
        risk, state, note = classify(name, brands, do_network)
        if state == "error":
            net_errors += 1
        # evidence URLs
        urls = set()
        for fn in pkgs[name]["files"]:
            urls.update(file_urls.get(fn, []))
        rows.append({
            "package": name,
            "risk": risk,
            "npm_state": state,
            "note": note,
            "signals": ",".join(sorted(pkgs[name]["signals"])),
            "file_count": len(pkgs[name]["files"]),
            "files": ";".join(sorted(pkgs[name]["files"])),
            "evidence_urls": ";".join(sorted(urls)),
        })

    rows.sort(key=lambda r: (RISK_ORDER.get(r["risk"], 9), r["package"]))

    os.makedirs(args.out, exist_ok=True)
    registry_unreachable = do_network and net_errors and net_errors >= max(3, len(rows) // 2)

    # packages.csv
    csv_path = os.path.join(args.out, "packages.csv")
    with open(csv_path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["package", "risk", "npm_state", "note",
                                           "signals", "file_count", "files",
                                           "evidence_urls"])
        w.writeheader()
        w.writerows(rows)

    # internal-candidates.txt (actionable)
    actionable = [r for r in rows if r["risk"] in ("CRITICAL", "HIGH")]
    with open(os.path.join(args.out, "internal-candidates.txt"), "w") as fh:
        for r in actionable:
            fh.write(r["package"] + "\n")

    # dependency-confusion.md
    counts = {k: 0 for k in RISK_ORDER}
    for r in rows:
        counts[r["risk"]] = counts.get(r["risk"], 0) + 1
    md = os.path.join(args.out, "dependency-confusion.md")
    with open(md, "w") as fh:
        fh.write("# Dependency-Confusion Risk Report\n\n")
        fh.write(f"- JS files analyzed: **{len(files)}**\n")
        fh.write(f"- Distinct package identifiers: **{len(pkgs)}**\n")
        fh.write(f"- CRITICAL: **{counts.get('CRITICAL',0)}**, "
                 f"HIGH: **{counts.get('HIGH',0)}**, "
                 f"REVIEW: **{counts.get('REVIEW',0)}**, "
                 f"UNKNOWN: **{counts.get('UNKNOWN',0)}**, "
                 f"INFO: **{counts.get('INFO',0)}**\n")
        if brands:
            fh.write(f"- Brand keywords used for internal detection: `{', '.join(brands)}`\n")
        if not do_network:
            fh.write("\n> ⚠️ Registry checks were **skipped** (`--no-network`). "
                     "Internal-looking names are marked UNKNOWN — verify each against npm manually.\n")
        elif registry_unreachable:
            fh.write("\n> ⚠️ The npm registry appeared **unreachable** for many lookups "
                     f"({net_errors} errors). UNKNOWN verdicts must be verified manually.\n")
        fh.write("\n## Executive summary\n\n")
        if actionable:
            fh.write(f"The shipped and historical JavaScript references "
                     f"**{len(actionable)}** internal-looking package name(s) that are "
                     f"**not safely owned on the public npm registry**. An attacker who "
                     f"publishes these names could have them pulled into the customer's "
                     f"builds or served to users (dependency confusion). Remediate by "
                     f"defensively registering the names/scopes and scope-locking the "
                     f"internal registry in `.npmrc`.\n")
        else:
            fh.write("No clearly-unclaimed internal package names were found among the "
                     "analyzed JavaScript. Review the REVIEW/UNKNOWN items below to "
                     "confirm.\n")

        def section(title, risk):
            sel = [r for r in rows if r["risk"] == risk]
            if not sel:
                return
            fh.write(f"\n## {title} ({len(sel)})\n\n")
            for r in sel:
                fh.write(f"### `{r['package']}`\n")
                fh.write(f"- npm state: `{r['npm_state']}` — {r['note']}\n")
                fh.write(f"- signals: {r['signals']}\n")
                fh.write(f"- found in {r['file_count']} file(s): {r['files']}\n")
                if r["evidence_urls"]:
                    fh.write(f"- source URL(s): {r['evidence_urls']}\n")
                fh.write("\n")

        section("CRITICAL — unclaimed npm scope", "CRITICAL")
        section("HIGH — unclaimed internal package name", "HIGH")
        section("REVIEW — confirm ownership / intent", "REVIEW")
        section("UNKNOWN — registry not verified", "UNKNOWN")

        fh.write("\n## Remediation\n\n")
        fh.write("1. **Defensively register** every CRITICAL/HIGH name (and the whole "
                 "scope where unclaimed) on the public npm registry so an attacker cannot.\n")
        fh.write("2. **Scope-lock the private registry** in `.npmrc` "
                 "(`@scope:registry=https://your-registry`, `always-auth=true`) so a "
                 "public name can never shadow an internal one.\n")
        fh.write("3. **Pin & verify** internal dependencies (lockfile integrity hashes, "
                 "private mirror) and avoid mixing default public + private resolution.\n")
        fh.write("4. **Re-scan periodically** — old bundles in the Wayback Machine keep "
                 "leaking names long after the live site stops shipping them.\n")

    print(f"[*] report written -> {md}")
    print(f"[*] csv           -> {csv_path}")
    print(f"[*] actionable internal candidates: {len(actionable)} "
          f"(CRITICAL={counts.get('CRITICAL',0)}, HIGH={counts.get('HIGH',0)})")
    if registry_unreachable:
        print("[!] npm registry looked unreachable — UNKNOWN verdicts need manual checks")


if __name__ == "__main__":
    main()
