# AWS Detection & Response — Advanced II

**One account is a lab. An organization is the job.**
Multi-account, identity-centric, ephemeral-compute AWS defense against emulated real-world adversaries — with detection-as-code, automated containment, and a live adversary in the capstone.

| | |
|---|---|
| **Level** | Advanced II (advanced → expert) |
| **Format** | Live online — 2 sessions × ~8 hours (~16 hours total) |
| **Cadence** | Two sessions in one week, lab environment open for 21 days after |
| **Prerequisite** | **AWS Detection & Response — Advanced I**, or demonstrable equivalent experience (see below) |
| **Languages** | English; Spanish delivery available for regional cohorts |
| **Lab access** | A multi-account AWS Organization per student: management, log archive, security tooling, and two workload accounts |

---

## Why this course exists

Advanced I teaches you to catch an attacker in an account. Real intrusions do not stay in an account.

They start in an identity provider you don't own, arrive through a CI/CD pipeline you didn't audit, land in a workload account nobody watches, and pivot through the organization's own trust relationships — the ones your architecture diagram calls "correct." The compute they touch is ephemeral and leaves no disk to image. The credentials they steal get resold and spent on somebody else's model inference bill. And the detections you hand-wrote in Advanced I break silently the first time a service team ships a new automation role.

Advanced II is about defending at that scale: **many accounts, federated identity, ephemeral compute, and adversaries who have a playbook.**

---

## Who this is for

- Detection engineers who own cloud coverage for an org and need it to be measurable, tested, and versioned
- IR leads running cloud incidents across account boundaries and legal entities
- Threat hunters moving past signature-shaped work into behavioral and identity analytics
- Security architects who need to know which guardrails actually hold under emulation
- Purple teams standing up a continuous cloud emulation practice

**Not a fit for:** anyone who hasn't done the Advanced I material. This course does not re-teach CloudTrail internals, digest validation, or Athena basics — it assumes them from hour one.

## Prerequisites

Advanced I, or all of the following:

- You can validate a CloudTrail digest chain and explain what the validation does and doesn't prove
- You've written and tuned cloud detections that ran in production
- You're fluent enough in Athena/SQL to build a timeline without a template
- You've handled at least one real cloud incident, or run a serious emulation
- **Laptop required**, AWS CLI v2, Terraform, Docker, Python 3.11+, and a Git client

---

## What you'll be able to do

1. **Run detection and response across an AWS Organization** — org trails, delegated administration, cross-account IR access, and the log archive account as the immovable source of truth.
2. **Investigate identity-first intrusions end to end**, from an external IdP or CI/CD provider through federation into AWS, reconstructing role chains back to a human.
3. **Detect and investigate on ephemeral compute** — Lambda, ECS/Fargate, and EKS — where there is no disk to image and the workload is gone before you're paged.
4. **Defeat advanced anti-forensics**: log pipeline manipulation, KMS-based destruction, Object Lock and retention attacks, and org-level control tampering.
5. **Operate detection-as-code**: version, test, and CI-validate detections against emulated attacks, with coverage measured against MITRE ATT&CK Cloud and honest gap reporting.
6. **Emulate named cloud adversaries** (identity-centric intrusion sets, cryptojacking crews, cloud ransomware operators) and use their behavior to drive detection work.
7. **Hunt behaviorally at organization scale** — baselining principals, detecting first-time behavior, and building identity analytics that survive a growing org.
8. **Automate containment safely**, with blast-radius reasoning, guardrails, break-glass, and rollback that won't take production down mid-incident.
9. **Detect abuse of AI services in AWS**, including model-invocation abuse ("LLMjacking") on stolen credentials, and instrument the telemetry that isn't on by default.
10. **Lead a multi-account incident** and deliver the technical timeline, the containment decision record, and the executive brief.

---

## What's new versus Advanced I

| Dimension | Advanced I | Advanced II |
|---|---|---|
| Scope | One account | AWS Organization, multi-account, cross-boundary |
| Identity | IAM users, roles, basic federation | Identity Center, external IdP compromise, OIDC/CI-CD, role-chain graphs |
| Compute | EC2 host forensics | Lambda, ECS/Fargate, EKS — ephemeral and container forensics |
| Anti-forensics | Trail/GuardDuty degradation | Pipeline manipulation, KMS destruction, retention & Object Lock attacks, org-control tampering |
| Detections | Hand-written, tuned in class | Detection-as-code, CI-tested, coverage-scored, continuously emulated |
| Adversary | Instructor-scripted chain | Named intrusion-set emulation + a live adversary in the capstone |
| Response | Manual containment | Automated containment with guardrails and blast-radius control |
| Deliverable | Timeline and hardening plan | Full IR package: timeline, decision record, coverage report, exec brief |

---

## Curriculum

### Session 1 — The organization, identity, and the ephemeral

#### Module 1 — Defending an Organization, not an account (60 min)
- Landing zone anatomy: management, log archive, security tooling, workloads — and the attack paths between them
- Organization trails, delegated administration, and what breaks when the management account is the compromised one
- The log archive account as immutable ground truth: write-only cross-account, Object Lock, separate KMS, and the failure modes of each
- Cross-account IR access: pre-provisioned responder roles, break-glass, and the "we can't get in during the incident" postmortem
- Security Lake and OCSF normalization — when it's worth it, when it's a tax
- **Lab 1:** Deploy the org range; audit its own IR readiness before anything is attacked

#### Module 2 — Identity is the perimeter (90 min)
- IAM Identity Center: permission sets, the identity store, and where its events actually land in CloudTrail
- External IdP compromise as initial access: session hijack, MFA fatigue, help-desk social engineering — the tradecraft behind the identity-centric intrusion sets
- OIDC federation abuse in depth: GitHub Actions trust policy subject-claim scoping, wildcard failures, and repository impersonation
- Role-chain graphs: building the reachability map of who can become whom, and detecting traversal of edges nobody knew existed
- Session-based tradecraft: temporary credential theft, `sts:GetFederationToken`, console session hijack from API credentials
- **Lab 2:** Compromise the org through federated identity, then reconstruct the chain from IdP logs to AWS principal to action

#### Module 3 — Ephemeral compute forensics (90 min)
- Lambda: execution environment reuse, `/tmp` persistence, layer poisoning, environment-variable secret theft — and what CloudWatch Logs preserves after the invocation is gone
- ECS/Fargate: task metadata endpoint credential theft, task definition tampering, and forensics on a host you don't own
- EKS: control-plane audit logs, RBAC-to-IAM binding abuse (IRSA / Pod Identity), and pivoting from pod to node role
- Container runtime telemetry: what GuardDuty Runtime Monitoring covers, what eBPF-based tooling adds, and the cost curve
- The core skill: **investigating workloads that no longer exist** — snapshot-in-time collection, pre-staged capture, and designing for post-mortem before the incident
- **Lab 3:** Full compromise-to-reconstruction on Fargate and EKS, with no disk to image

#### Module 4 — Advanced anti-forensics and destructive attacks (90 min)
- Attacking the pipeline, not the log: EventBridge rules, Firehose transforms, Lambda log processors, and silent drop
- KMS as a weapon: key deletion scheduling, grant revocation, external key material withdrawal, and the resulting mass-unreadability of an entire log estate
- Retention attacks: lifecycle policies, replication removal, Object Lock governance-mode bypass via privileged principals, MFA-delete gaps
- Organization-level tampering: SCP edits, delegated admin removal, Config recorder stop, Security Hub disable, region disable
- Cloud ransomware patterns: KMS-based S3 encryption with attacker-held keys, and the detection window that actually exists
- **Lab 4:** Execute the destructive chain; then determine what remains provable and write the honest "here is what we cannot know" paragraph

#### Module 5 — Named adversary emulation (75 min)
- Building emulation from reporting: turning a threat intel writeup into an executable, repeatable attack chain
- Identity-centric intrusion sets (help-desk-driven access, IdP abuse, mass data staging)
- Cloud cryptojacking crews (TeamTNT lineage): automated credential harvesting, worming, and resource abuse
- Data-theft-and-extortion operators: enumeration velocity, staging buckets, exfil paths worth alerting on
- Stratus Red Team and friends: emulation tooling, its coverage, and where you have to hand-roll
- **Lab 5:** Run two full emulations against the org range; capture ground truth for Session 2

---

### Session 2 — Detection at scale, automation, and the live adversary

#### Module 6 — Detection-as-code (90 min)
- Detections in version control: schema, metadata, ownership, and the review that catches bad logic before production does
- Unit-testing a detection against captured true-positive and true-negative events
- CI pipeline: emulate → collect → assert → gate. Every merge proves the rule still fires.
- Deployment across accounts and regions without drift
- Handling the silent-break problem: detections that stop matching because the environment changed, not because the attack stopped
- **Lab 6:** Stand up a detection-as-code repo with CI that runs emulation and fails the build on a regressed rule

#### Module 7 — Coverage, measurement, and honest reporting (60 min)
- Mapping detections to MITRE ATT&CK Cloud/IaaS without turning it into a heat-map fantasy
- Coverage classes: detected, detectable-but-not-built, undetectable-with-current-telemetry, undetectable-period
- Metrics that don't lie: time-to-detect measured from emulation, alert precision, coverage delta over time
- The telemetry business case: pricing the gap and writing the ask
- **Lab 7:** Produce a coverage report for the org range that an executive could act on and an auditor couldn't poke through

#### Module 8 — Behavioral hunting and identity analytics (90 min)
- Hypothesis-driven hunting in a multi-account org: framing, scoping, and knowing when to stop
- Principal baselining: first-time API, first-time region, first-time user agent, first-time ASN — and the tuning that makes these usable
- Velocity and impossible-travel signals on federated sessions
- Graph thinking: principal-to-resource and principal-to-principal reachability, and anomalies in traversal
- Scaling the query layer: partitioned Athena, Security Lake, and when to move to Spark
- Statistical and ML-assisted approaches — where they earn their keep and where they generate confident nonsense
- **Lab 8:** Run three hunts against the emulation data, including one that must come back empty and be defended as such

#### Module 9 — AI services as attack surface and as telemetry (60 min)
- Bedrock and hosted-model abuse: **LLMjacking** on stolen credentials, invocation cost as the first detection signal, and model-invocation logging that is off by default
- AI-service IAM: over-scoped model access, agent execution roles, and knowledge-base data exposure
- Training and inference data paths as exfiltration channels
- Log-ingestion risk: attacker-controlled strings reaching LLM-assisted triage, and prompt injection against your own SOC tooling
- LLM-assisted investigation done responsibly — triage acceleration with human-verifiable outputs, and the failure modes to design against
- **Lab 9:** Detect model-invocation abuse on stolen credentials, and harden an LLM-assisted triage path against injected log content

#### Module 10 — Automated response with guardrails (75 min)
- Containment primitives at org scale: session revocation, permission-set removal, SCP quarantine, key deactivation, instance and task isolation
- Blast-radius reasoning **before** automation: what does this action break if the alert is wrong?
- Tiered response: auto-contain, propose-and-approve, notify-only — and how to decide which tier a detection earns
- Break-glass, rollback, and the audit trail of your own response actions
- Response as code: the runbook that executes, and the human checkpoint that stays
- **Lab 10:** Build and safely test an auto-containment path for a federated-session compromise, including its rollback

#### Module 11 — Leading the incident (60 min)
- Multi-account incident command: scoping, workstreams, and the parallel evidence problem
- Decision records: what you contained, when, on what evidence, and what you accepted
- Writing for three audiences from one investigation — engineering, leadership, and counsel/regulator
- Cross-boundary realities: third-party accounts, shared tenancy, and what you can request from the provider
- Post-incident: turning the incident into detections, guardrails, and emulation cases that stay in CI

#### Capstone — Live adversary, full organization (120 min)
An instructor operates against your organization **in real time** across account boundaries. Identity-driven entry, ephemeral compute, active anti-forensics, and an objective you don't know.

You run it as an incident: detect, scope, contain, reconstruct, report.

**Deliverable:** technical timeline, containment decision record, tamper assessment, coverage gaps exposed by the intrusion, and a one-page executive brief. Debriefed live against the operator's own notes — you see exactly what they did, what you caught, and what you missed.

---

## Labs at a glance

| # | Lab | Focus |
|---|---|---|
| 1 | Org range deploy + IR readiness audit | Architecture |
| 2 | Federated identity compromise and reconstruction | Identity |
| 3 | Fargate + EKS compromise with no disk to image | Ephemeral forensics |
| 4 | Destructive/anti-forensic chain and provability assessment | Anti-forensics |
| 5 | Two named-adversary emulations | Emulation |
| 6 | Detection-as-code repo with emulation-gated CI | Detection engineering |
| 7 | Executive-grade coverage report | Measurement |
| 8 | Three hunts, one deliberately empty | Hunting |
| 9 | Model-invocation abuse detection + injection-resistant triage | AI surface |
| 10 | Auto-containment with guardrails and rollback | Response automation |
| C | Live-adversary organization capstone | Everything |

## What you take home

- **Multi-account Terraform range** — the full organization, redeployable in your own tenant
- **Detection-as-code repository** with CI, test harness, and every rule from class
- **Emulation library** — the named-adversary chains, executable and versioned
- **Coverage scoring toolkit** and the reporting templates behind it
- **Automated containment runbooks** with guardrails and rollback paths
- **Multi-account IR playbook set**, including the destructive-attack and unprovable-evidence cases
- Capstone ground truth and the operator's notes

## What this course is not

- Not an introduction to anything. Advanced I is a hard prerequisite in practice, even where it isn't enforced.
- Not a tool course. Tooling is used heavily and taught as replaceable.
- Not a red team course. You attack constantly, but every attack exists to produce evidence.
- Not vendor-locked. Detections are portable; the SIEM is an implementation detail.

---

## The track

**[Advanced I](./aws-detection-response-advanced-1.md)** → *catch an attacker in an account.*
**Advanced II** → *catch an adversary in an organization, prove it, and make the catch repeatable.*

Teams commonly run I and II back-to-back across two weeks, or send responders to I and detection engineering leads to both.
