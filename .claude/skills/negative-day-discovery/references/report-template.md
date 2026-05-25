# Report Template

Open with a one-line scope statement and a summary table, then a detailed block per
confirmed finding. Keep non-findings to a single tally line.

## Summary

> Examined the N most recent commits of `owner/repo` (range `<oldest>..<newest>`,
> as of <date>). Found M candidate silent security patch(es); K verified.

| Commit | Type | Severity | Verified? | Confidence |
|--------|------|----------|-----------|------------|
| [`abc1234`](commit-url) | Path Traversal | High | built & ran PoC | high |
| [`def5678`](commit-url) | ReDoS | Medium | reasoning only | medium |

Non-security / excluded: <count> (dependency bumps, refactors, docs, tests).

## Finding: `<short-sha>` — <Vulnerability Type> (<Severity>)

**Repository:** [`owner/repo`](repo-url)
**Commit:** [`<short-sha>`](commit-url) — <author>, <date>
**Pull request:** [#<n> — <title>](pr-url) · labels: <labels or "none">
**Affected versions:** <range or "unknown — fixed on default branch, no release yet">
**Status:** negative-day (no CVE/advisory found as of <date>) — confidence: <high/med/low>

### What it fixes
<2-3 sentences: the vulnerability and how this patch closes it.>

### Affected code (before the patch)
```<lang>
<vulnerable snippet, <= ~5 lines>
```

### Root cause / data flow
<Where attacker-controlled input enters, how it reaches the sink, why the pre-patch
code was exploitable, and what the patch changes to stop it.>

### Proof of concept
```
<concrete, specific exploit input/request/commands + expected result>
```

### Verification
<What you actually did: traced reachability, fetched the pre-patch file, built and ran
the PoC against a local checkout (result), or reasoning-only. State clearly what is
confirmed vs. inferred.>

### Recommended action
<Coordinated disclosure path (maintainer SECURITY.md / private advisory / CNA),
suggested embargo, and the upgrade/mitigation downstream users should apply.>

---

## Notes on tone
- Lead with confidence and what was verified — don't overclaim. "Reasoning-only,
  unverified" is a legitimate and useful result; say so.
- Never publish a working exploit for a still-unpatched-downstream bug in a public
  channel. Keep PoCs in the private report and the disclosure track.
