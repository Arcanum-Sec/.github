# Methodology: Negative Days (and Never-Days)

## The vocabulary

- **0-day** — a vulnerability with no patch available; defenders have zero days of
  lead time.
- **n-day / 1-day** — a vulnerability that *has* a patch; attackers reverse-engineer
  the published fix into an exploit and race the gap before everyone updates. Classic
  patch-diffing.
- **negative-day** — the patch exists in public source, but there is *no advisory and
  no CVE yet*, or the CVE lands only minutes/hours later. A reader of the commit knows
  about an exploitable bug before the disclosure machinery (CVE feeds, advisories)
  catches up — and before most downstream users running the vulnerable version do.
- **never-day** — a bug that gets patched (sometimes the maintainer doesn't even
  realize it was a security issue) but is **never assigned a CVE**. Downstream users
  never learn they were vulnerable and are never prompted to upgrade. These are often
  the *most* valuable targets: no advisory will ever close the window. They cluster
  around big incidents — after a headline CVE, the follow-up "minor" fixes and
  "security hardening" commits muddy the water and frequently go un-CVE'd.

The industry trend driving all of this: **time-to-exploit has gone negative.** As LLMs
make both bug discovery and n-day reverse-engineering faster and cheaper, the interval
between a fix becoming public and a working exploit existing keeps shrinking — for
open-source projects especially, because the patch *is* public the moment it merges.
Threat actors already monitor repository activity to weaponize fixes pre-disclosure;
this methodology is the defensive mirror of that.

## The lead-time math (why minutes matter)

Even a well-run disclosure leaves a gap. In the React2Shell case (CVE-2025-55182): the
patch commit landed on a public fork, the PR opened ~1.5 hours later (GitHub does not
allow private PRs on public repos, so the fix is visible the moment it's pushed), and
the CVE published shortly after — but MITRE's `cvelistV5` releases on an **hourly
cadence**, so most threat-intel feeds only propagated it around the next hour boundary.
Net result: monitoring **GitHub repository activity** gave a defender (or attacker)
roughly a **2-hour head start** over CVE feeds — for a *tightly coordinated* fix. Many
projects have far looser processes, widening the window to days or forever (never-days).

## Where the "spoilers" are

Security fixes leak their existence through public artifacts. Mine these:

- **Commit diffs & messages** in the project's own repo — the primary source. Watch the
  default branch and maintenance/release branches.
- **Pull requests** — title, description, labels (`security`, `bug`), linked issues,
  and comments. Adding PR context (labels + description) measurably improves accuracy
  over reading the diff alone, because commit messages are short while PRs explain
  *why*. Hedged or unusually terse PRs on sensitive code are a tell.
- **Issue trackers** — a fix often references an issue that describes the bug (or is
  locked/redacted, which is itself a signal).
- **Release notes / changelogs** — vague "security improvements" lines pointing back to
  specific commits.
- **Backports** — the same fix cherry-picked to older release branches reveals how far
  back the vulnerability reaches (affected-version range).
- **Regression tests added with the fix** — the new test case frequently *is* the PoC.
- **Reserved CVEs / draft advisories** — an ID exists but details are withheld; the
  linked commit fills in the blanks.

## Why a triage → analyze → verify pipeline

The original work (Eugene Lim's `vulnerability-spoiler-alert`) is deliberately a simple
**workflow, not an agent** — per Anthropic's "building effective agents" guidance, start
with the simplest thing (optimized single LLM calls with good context) and add
complexity only when it pays off. A cron job diffs new commits, feeds each to a model,
and files an issue if it looks like a security patch. A `state.json` tracks the last
analyzed commit to avoid rework.

The prompt was tuned through three iterations, and the lesson is baked into this skill:

1. **v1 — keyword/pattern list.** "Does this look like a security fix?" → too many false
   positives *and* negatives.
2. **v2 — add PR context.** Pull in associated PR labels + description via
   `listPullRequestsAssociatedWithCommit`. Better, but still flagged
   "bugs-but-not-really-exploitable."
3. **v3 — require an EXPLOITABLE bug + a concrete PoC.** Only flag if the pre-patch code
   had a clear flaw, you can write a *specific* proof of concept, and the impact is
   real. This collapsed the false-positive rate. **The PoC requirement is the linchpin.**

Mapped onto an interactive agent, this becomes triage (cheap, high-recall) → analyze
(expensive, high-precision, PoC-gated) → verify (adversarial self-review).

## Field lessons (read these before trusting a finding)

- **The model hallucinates specifics — verify against real source.** In a confirmed
  finding (a command-injection *never-day* in a `@next/codemod` canary release), the
  model's "Affected Code" snippet was **fabricated** — that exact line didn't exist.
  But *similar*, genuinely exploitable `execSync(...)` lines did, and the bug was real.
  Always re-fetch the pre-patch file and confirm the vulnerable code actually exists as
  described; treat the model's quoted snippet as a pointer, not ground truth.
- **A real finding survives a hand-built PoC.** That same finding was only trusted after
  the researcher wrote and ran an independent PoC: a trojanized dependency
  (`"next": "$(touch /tmp/testpoc)"` in `package.json`) that, when the codemod shelled
  out via `execSync`, executed the injected command. Reproduce, don't just reason.
- **Backtests are contaminated.** Re-detecting a *known* CVE may just mean the model has
  it in context. The honest test is finding something *not* yet disclosed.

## Your advantage as an interactive agent — the "last mile"

The original tool stops at "this looks exploitable, here's a hypothetical PoC." The
explicit open problem the author names next is *closing the loop* — using subagents to
**validate the PoC exploits**. That is exactly what you are positioned to do:

- **Pull more context on demand** — full pre-patch file, callers, neighboring functions,
  the test suite — instead of judging a diff in isolation (and catch hallucinated
  snippets).
- **Trace reachability** — confirm attacker-controlled input actually reaches the sink,
  ruling out fixes to unreachable/internal-only code.
- **Build and run the PoC** in a sandbox / local checkout — turn a hypothesis into a
  demonstrated exploit. This is the difference between a guess and a finding.
- **Map the affected-version range** by following tags and backports.

Use these capabilities; don't behave like a single-shot classifier.

## Attribution

- Eugene Lim (@spaceraccoon), *Discovering Negative-Days with LLM Workflows* (Feb 2026)
  — https://spaceraccoon.dev/discovering-negative-days-llm-workflows/
- Live demo: https://vulnerabilityspoileralert.com
- `spaceraccoon/vulnerability-spoiler-alert-action` — the reusable Action this skill's
  triage/analyze/verify prompts are adapted from (GitHub Marketplace: "Vulnerability
  Spoiler Alert").
- Book: Eugene Lim, *From Day Zero to Zero Day: A Hands-On Guide to Vulnerability
  Research* (No Starch Press) — https://nostarch.com/zero-day
- Context: Anthropic's "zero-days" research on LLM-found vulnerabilities, and the
  observation that 90-day disclosure norms strain under LLM-speed/volume discovery.

This skill reimplements that workflow as an interactive Claude Code capability. It is
for defensive security research and authorized testing only; follow coordinated
disclosure.
