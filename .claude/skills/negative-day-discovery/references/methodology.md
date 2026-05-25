# Methodology: Negative Days

## What "negative day" means

The familiar vocabulary:

- **0-day** — a vulnerability with no patch available; defenders have zero days of
  lead time.
- **n-day / 1-day** — a vulnerability that *has* a patch; attackers race to exploit
  the gap before everyone updates. Classic patch-diffing turns a published fix into an
  exploit.
- **negative day** — the patch exists in public source, but there is *no advisory and
  no CVE yet*. The clock to disclosure hasn't even started. A reader of the commit
  knows about an exploitable bug that the rest of the world — including most downstream
  users running the vulnerable version — does not.

Open-source maintainers create this window constantly: they fix a security bug in a
normal-looking commit ("handle malformed input", "tidy up path join", "minor fix"),
merge it, ship a release, and only *later* (sometimes never) request a CVE. Between the
merge and the disclosure, the vulnerability is hiding in plain sight.

This methodology is the discipline of systematically reading that public-but-unflagged
fix stream, identifying which commits are silent security patches, and reconstructing
the underlying vulnerability — for **defensive** purposes: so downstream users can
patch, so the fix gets a proper advisory, and so the negative-day window closes faster.

## Where the "spoilers" are

Security fixes leak their existence through many public artifacts. Mine these:

- **Commit diffs & messages** in the project's own repo — the primary source. Watch
  the default branch and maintenance/release branches.
- **Pull requests** — title, description, labels (`security`, `bug`), linked issues.
  Hedged or unusually terse descriptions on sensitive code are a tell.
- **Issue trackers** — a fix often references an issue that, read carefully, describes
  the bug (or is locked/redacted, which is itself a signal).
- **Release notes / changelogs** — vague "security improvements" lines that point back
  to specific commits.
- **Backports** — the same fix cherry-picked to older release branches reveals how far
  back the vulnerability reaches (affected-version range).
- **Regression tests added with the fix** — the new test case frequently *is* the PoC,
  spelling out the exact malicious input.
- **Reserved CVEs / draft advisories** — an ID exists but details are withheld; the
  linked commit fills in the blanks.

## Why a triage → analyze → verify pipeline

Naively running every commit through deep analysis is expensive and noisy. The layered
pipeline mirrors how a human researcher actually works and is what the
`vulnerability-spoiler-alert` tooling automates:

1. **Triage (cheap, high-recall).** A fast pass that is deliberately *inclusive* —
   optimized to never drop a real fix, accepting false positives that the next stage
   filters. Keyword/label/path heuristics live here.
2. **Analyze (expensive, high-precision).** Deep reasoning on the survivors, gated by
   the **must-have-a-PoC** rule. This is where most candidates are rejected: a security
   keyword or an added validation check is *not* a vulnerability unless the pre-patch
   code was actually exploitable.
3. **Verify (adversarial self-review / judge).** A second, skeptical look that argues
   *against* the finding — checking reachability, realism of the PoC, and whether the
   "fix" is really a fix. In the automated tool this is a separate "judge" model; as an
   interactive agent you do it by fetching the pre-patch code, tracing the data flow,
   and ideally building and running the PoC against a local checkout.

The PoC requirement is the linchpin. Keyword scanners drown in false positives because
"sanitize", "escape", and "validate" appear in countless benign commits. Requiring a
concrete, specific exploit forces a real exploitability judgement and collapses the
false-positive rate.

## Your advantage as an interactive agent

The original tool is a GitHub Action that sends each diff to an LLM with a fixed prompt
and gets back a JSON verdict. You can do strictly more:

- **Pull more context on demand** — fetch the full pre-patch file, neighboring
  functions, callers, and the test suite, instead of judging a diff in isolation.
- **Trace reachability** — confirm attacker-controlled input can actually reach the
  sink, ruling out "fixes" to unreachable or internal-only code.
- **Build and run the PoC** — in a sandbox / local checkout, turn a hypothesis into a
  demonstrated exploit, which is the difference between a guess and a finding.
- **Map the affected-version range** — follow backports and tags to state exactly which
  releases are vulnerable.

Use these capabilities; don't behave like a single-shot classifier.

## Attribution

- Eugene Lim (@spaceraccoon), blog post: *Discovering Negative Days: LLM Workflows for
  Vulnerability Research* — https://spaceraccoon.dev/discovering-negative-days-llm-workflows/
- `spaceraccoon/vulnerability-spoiler-alert` — example monitoring hub (GitHub Actions +
  LLM, retro site + RSS).
- `spaceraccoon/vulnerability-spoiler-alert-action` — the reusable Action this skill's
  triage/analyze/judge prompts are adapted from.

This skill reimplements that workflow as an interactive Claude Code capability. It is
for defensive security research and authorized testing only; follow coordinated
disclosure.
