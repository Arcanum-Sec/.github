# AWS Detection & Response — Advanced I

**Attack it, then catch it.**
Students execute a full, real cloud-native intrusion — anti-forensics included — against a provided AWS account, then detect, hunt, and investigate the telemetry they generated themselves.

| | |
|---|---|
| **Level** | Advanced I (intermediate → advanced) |
| **Format** | Live online — 2 sessions × ~8 hours (~16 hours total) |
| **Cadence** | Two sessions in one week (e.g. Tue + Thu), lab environment open for 14 days after |
| **Class size** | Capped to keep instructor time per student meaningful |
| **Languages** | English; Spanish delivery available for regional cohorts |
| **Lab access** | Instructor-provided AWS account per student, plus a Terraform repo to rebuild the whole range in your own tenant |

---

## Why this course exists

AWS is the management plane behind a growing share of the world's critical infrastructure, and attackers know it. Modern cloud intrusions are **cloud-native, identity-oriented, and engineered to leave as little evidence as possible**: GuardDuty suppressed, CloudTrail degraded, activity timed to slip through SIEM ingestion gaps.

Most cloud security training teaches you to *read* logs. This one puts you on both sides of them. You run the intrusion, you break the telemetry, and then you have to reconstruct what you did from what's left — which is the actual job during a cloud incident.

**No synthetic samples. Real adversary activity, real detections, real IR playbooks.**

The differentiating focus is the hardest problem in AWS defense: **reconstructing the actions of an attacker who is actively trying to erase themselves** — through CloudTrail integrity validation, evasion detection, native investigation when the SIEM fails, and host forensics.

---

## Who this is for

- Detection engineers who own cloud detections and are tired of writing rules against telemetry they've never generated
- Incident responders and DFIR analysts whose on-call now includes AWS
- SOC leads and threat hunters building cloud coverage from a mostly-endpoint program
- Cloud security engineers who need to defend what they've built
- Red teamers and cloud pentesters who want to understand exactly what they light up

**Not a fit for:** absolute AWS beginners. If you can't explain the difference between an IAM user and an assumed role, take a foundational AWS security course first.

## Prerequisites

- Working knowledge of core AWS services (IAM, EC2, S3, VPC, Lambda)
- Comfort in a terminal with the AWS CLI
- Basic query literacy (SQL or a SIEM query language)
- Some exposure to log analysis or incident response in any environment
- **Laptop required**, admin rights on it, AWS CLI v2 + Terraform installed, and a browser that isn't fighting your corporate proxy

---

## What you'll be able to do

1. **Build production-grade detections** for cloud-native attack techniques in AWS across CloudTrail, EventBridge, and SIEM pipelines.
2. **Detect CloudTrail tampering and anti-forensic activity** using digest-chain validation, log integrity analysis, and configuration drift signals.
3. **Investigate a compromised AWS environment** with Athena, CloudTrail Event History, and native tooling when the SIEM is unavailable, delayed, or has been manipulated.
4. **Detect control evasion**, including GuardDuty blind spots and suppression, and reason about where the shared responsibility model leaves defenders without telemetry.
5. **Perform forensic acquisition and network isolation** on compromised EC2 instances, and triage a real infostealer sample (TeamTNT).
6. **Detect persistence mechanisms in AWS**, including SSH implants and living-off-the-land techniques on identities.
7. **Reason about adversary tradecraft** by executing the full attack chain — initial access, privilege escalation, lateral movement, evasion, persistence.
8. **Translate findings into hardening** using Control Tower, Service Control Policies, GuardDuty, Config, and Security Hub.

---

## Curriculum

### Session 1 — Generate the evidence

*You spend most of this day as the attacker. Everything you do becomes the dataset for Session 2.*

#### Module 0 — Range on, baseline set (45 min)
- Terraform apply: your range, your account, your blast radius
- What "normal" looks like before you touch anything — establishing the behavioral baseline you'll later have to distinguish from the attack
- Lab logistics, the toolkit repo, and how to rebuild all of this at home
- **Lab 0:** Stand up the range, confirm telemetry flow end to end

#### Module 1 — AWS as a management plane (45 min)
- Control plane vs. data plane, and why that line decides what you can ever detect
- The identity model attackers actually target: principals, trust policies, role chaining, session context
- Where telemetry comes from, where it doesn't, and the cost of every logging decision
- The shared responsibility model as a *telemetry* map, not a compliance slide

#### Module 2 — CloudTrail internals, properly (75 min)
- Event record anatomy: `userIdentity`, session context, `sourceIPAddress`, `userAgent`, and which fields are attacker-controllable
- Management events vs. data events vs. Insights — the default-off gaps that decide your investigations
- Organization trails, regional coverage, and the "disabled region" problem
- Delivery lag: 5–15 minutes to S3, ~90-day Event History, and what that means for detection timing
- Digest files, the hourly hash chain, and the KMS-backed signature that makes tampering provable
- **Lab 2:** Map every telemetry source in the range and score it: on/off, latency, retention, integrity guarantees

#### Module 3 — Initial access (75 min)
- Leaked long-lived keys: the classic that still works, and its telemetry fingerprint
- SSRF → IMDSv1 credential theft; IMDSv2 and the hop-limit bypass conditions
- OIDC and federation abuse: over-permissive trust policies, wildcard subject claims, CI/CD roles
- Third-party integrations and the `ExternalId` problem
- **Lab 3:** Three initial access paths into the range, executed and recorded

#### Module 4 — Privilege escalation and lateral movement (75 min)
- Identity-based escalation: `iam:PassRole`, policy version rollback, `AttachUserPolicy`, `CreateAccessKey` on others
- Role chaining and where the session context betrays it
- Compute as a pivot: SSM Session Manager, `SendCommand`, EC2 Instance Connect, user data
- Cross-account trust abuse and the audit account nobody watches
- **Lab 4:** Escalate from your initial foothold to an administrative principal, twice, by different routes

#### Module 5 — Anti-forensics: making yourself hard to find (90 min)
*The module this course is built around.*
- Degrading CloudTrail: `StopLogging`, selector narrowing, and the difference in what each leaves behind
- Log destination attacks: S3 lifecycle policies, object deletion, bucket policy edits, KMS key scheduling
- GuardDuty suppression: `CreateFilter` with auto-archive, detector disable, and why the second is noisier than the first
- EventBridge rule tampering and quiet pipeline breakage
- Timing tradecraft: operating inside ingestion gaps, the weekend window, and burst vs. low-and-slow
- **Lab 5:** Run the anti-forensics chain. Then try to answer your own question: what did I just fail to erase?

#### Module 6 — Persistence (60 min)
- Identity persistence: extra access keys, trust policy edits, federation persistence, LOTL on identities that already exist
- Host persistence: SSH implants, user data, cron/systemd, SSM associations
- Serverless persistence: Lambda backdoors, layer poisoning, EventBridge-triggered re-entry
- Which of these are visible in CloudTrail, which are host-only, and which are effectively invisible
- **Lab 6:** Plant three persistence mechanisms of different visibility classes

**End of Session 1:** the range now contains a complete, real intrusion — attacker-generated, partially erased, and unlabeled.

---

### Session 2 — Reconstruct it

*Now you're the defender, working someone else's incident. It just happens to be yours.*

#### Module 7 — Detection engineering that survives production (90 min)
- Writing detections against CloudTrail: high-signal fields, and the ones that generate pager fatigue
- EventBridge patterns vs. SIEM correlation — what belongs where, and cost as a design constraint
- Detections for the Session 1 kill chain, built one at a time, tested against your own data
- False positive engineering: baselining, allowlisting service-linked roles, automation noise
- Detection quality: precision/recall against a known-truth dataset — you have one now
- **Lab 7:** Ship six production-grade detections covering initial access, escalation, and lateral movement

#### Module 8 — Proving the logs lie (75 min)
- `aws cloudtrail validate-logs`: what it actually checks, and what it can't
- Digest-chain analysis: gaps, breaks, and the shape of a deletion
- Configuration drift as a tamper signal — Config rules, Security Hub controls, and out-of-band snapshots
- Detecting selector narrowing, trail deletion, and destination redirection
- The negative-space skill: reasoning about **absence** of expected events as evidence
- **Lab 8:** Given the range's log store, prove tampering occurred and bound the window in which it happened

#### Module 9 — Investigation when the SIEM is gone (90 min)
- Athena over CloudTrail in S3: table definitions, partition projection, and queries that don't cost a fortune
- Query patterns for real questions: what did this principal do, what touched this resource, who else used this IP, what changed in this window
- Event History for the fast 90-day answer, and its limits
- Session-context pivoting: unrolling role chains back to the human (or the key)
- Timeline construction across sources with mismatched clocks and latencies
- **Lab 9:** Reconstruct the full Session 1 attack chain using only native tooling. Produce a defensible timeline.

#### Module 10 — Evasion, blind spots, and the honest coverage map (60 min)
- GuardDuty: what its finding types actually cover, detection latency, and the suppression signals worth alerting on
- Structural blind spots: data events off by default, unlogged service actions, regions with no trail
- Where the shared responsibility model simply leaves you without telemetry — and how to say that to leadership without hand-waving
- Building an honest coverage map you can defend in a board deck
- **Lab 10:** Score the range's detection coverage against the attack chain; identify what you can *never* see and document the compensating control

#### Module 11 — Host forensics and containment (90 min)
- Containment order of operations: isolate, preserve, then investigate — and the cases where that order is wrong
- Network isolation of an EC2 instance without destroying volatile state (security group swap, NACL, route table)
- Forensic acquisition: EBS snapshot workflow, memory capture options, chain of custody in a cloud tenant
- Triage of a **real TeamTNT infostealer sample** recovered from the range: persistence, credential theft targets, C2, and the CloudTrail events its stolen credentials produced
- Linking host artifacts back to control-plane events — the pivot most teams miss
- **Lab 11:** Isolate, acquire, and triage the compromised instance; attribute the resulting API calls

#### Module 12 — Findings → hardening (60 min)
- Control Tower and the multi-account guardrail model
- Service Control Policies that would have stopped each step of your chain (and the ones that only look like they would)
- Log integrity by design: dedicated log archive account, S3 Object Lock, MFA delete, cross-account write-only access
- GuardDuty, Config, and Security Hub as a detection substrate rather than a compliance checkbox
- Writing the remediation section that engineering will actually implement
- **Lab 12:** Produce the hardening plan for the range, mapped step-by-step to the attack chain you ran

#### Capstone — Cold incident (60 min)
An unlabeled, instructor-run intrusion in a fresh account. Unknown start time, anti-forensics already applied. You get the log store and nothing else.

**Deliverable:** timeline, scope, tamper assessment, containment plan, and a one-paragraph executive summary. Debriefed live against ground truth.

---

## Labs at a glance

| # | Lab | Side |
|---|---|---|
| 0 | Range deployment and telemetry baseline | Setup |
| 2 | Telemetry source inventory and scoring | Defense |
| 3 | Three initial access paths | Offense |
| 4 | Dual-path privilege escalation | Offense |
| 5 | Full anti-forensics chain | Offense |
| 6 | Persistence across three visibility classes | Offense |
| 7 | Six production-grade detections | Defense |
| 8 | Prove and bound CloudTrail tampering | Defense |
| 9 | Native-tooling attack reconstruction | Defense |
| 10 | Honest coverage map | Defense |
| 11 | EC2 isolation, acquisition, malware triage | Defense |
| 12 | Attack-chain-mapped hardening plan | Defense |
| C | Cold incident capstone | Defense |

## What you take home

- **The full Terraform repo** to rebuild the entire range in your own AWS tenant, on demand
- **The detection pack** — every rule built in class, in a portable format
- **Athena query library** for CloudTrail investigation
- **IR playbooks** for cloud-native intrusion, log tamper assessment, and EC2 acquisition
- **The tamper-detection toolkit** used in Modules 8 and 9
- Slides, lab guides, and the ground-truth dataset for the capstone

## What this course is not

- Not a compliance or CSPM course. Posture management is a byproduct here, not the subject.
- Not a certification prep course.
- Not multi-cloud. AWS only, deliberately, at depth. *(Multi-account, cross-cloud, and SaaS-to-AWS pivots are Advanced II.)*
- Not a lecture. Roughly 60% of class time is hands-on.

---

## Foundation

Grounded in the instructor's published research at **Virus Bulletin 2024** and **SEC-T 2025**, and in real intrusion casework — not lab-authored scenarios.

## Next step

**[AWS Detection & Response — Advanced II](./aws-detection-response-advanced-2.md)** takes this from one account to an organization, from single-actor to adversary emulation at scale, and from hand-written rules to detection-as-code.
