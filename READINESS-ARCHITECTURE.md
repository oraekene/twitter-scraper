# Dynamic Readiness Architecture

Status: proposed, not implemented.
Owner decision on 2026-11-16: design the full architecture before expanding or rewriting any checklist.
Owner review on 2026-12-13: architecture approved, with additions recorded here. This project remains design-first until these additions are incorporated into the implementation plan.

## 1. Product definition

The readiness project is a local, evidence-first guide and audit tool for founders and project owners. It answers three questions for one project at a time:

1. Which source-proven readiness steps are applicable to this project?
2. Which applicable steps are already backed by real project evidence?
3. What exact next sub-steps, artifacts, tools, prompts, and checks should be used to close each gap?

It is not a generic static checklist. It is not a "build this idea" scorer for saved tweets. Saved tweets are external process references, not user projects.

The user's own project universe includes:

- GitHub source repositories.
- Specification folders and scratch projects outside GitHub.
- Documents and folder artifacts that act as proof even when they are not code.
- AI chats and project subfolders that contain generated project artifacts.
- Personal context documents that describe the project itself.

The project count is dynamic. No fixed repository count, no fixed folder list, and no fixed 62-project result belongs in the product design.

## 2. Corrections to the current build

The current `readiness_check.py` is a proof-of-concept auditor, not a guide generator.

- The 28 checks are high-level umbrella checks. They are not complete.
- `build.target_user_problem` and the other IDs are identifiers. They do not name end-to-end guide functions.
- The scanner searches text for patterns. It does not create assets, run tools, write files, or produce step-by-step guides.
- Artificial limits exist in the current scanner: files larger than 2 MB are skipped, a project scan stops after 60 MB, and only three excerpts are kept per check. These are performance and report-size choices, not evidence decisions.
- The current AI check state is none. There is no semantic model pass in `readiness_check.py`.
- The current segments are separate categories in one scan. They are not meant to run strictly one after the other. Many steps are shared and should be reused across categories.
- The previous evidence selection was not a full corpus mining pass. The 82 references, 25 unique tweets, and 9 unique notes were a minimum citation set used to justify umbrella checks, not an exhaustive extraction step.
- Saved tweet candidates are guide material. They must not be treated as the user's projects, they must not be scored as user projects, and they must not be ranked by a project score.
- A hit means matching content or a plan. It does not prove completion. Completion requires an artifact plus a completed completion check that proves the artifact is usable, current, and consistent with the project context.
- The model therefore stores one or more executable `completion_checks`, not a vague "artifact exists" rule. A completion check can inspect file format, structure, required fields, dates, target-user statements, links, numbers, tests, deployment state, version control state, artifact freshness, or contradiction with other project artifacts.

## 3. Source fidelity rules

Every expanded step must be traceable to a source record.

Allowed source types:

- Saved tweets in the existing raw corpora.
- Live Simplenotes and notes corpora.
- Project files that record the user's own past method, PRD, prompt, launch plan, or requirement.
- Past session histories from the IDE or saved AI web chats, when they relate to the project and contain the user's decisions, chosen method, rejected option, prompt, specification, or process instruction.
- Records and databases from any memory system used by the user, including structured memory stores, session indexes, and exported memory files.
- Provider and legal pages only for AI chat export, sync, privacy, and security decisions, cited in `AI-CHAT-SYNC.md` style.

Session and memory sources must record the session or memory source ID, the project association method, the decision timestamp when available, and the person or system that made the decision. Private personal context in session or memory data is source evidence only. It is never copied into public-facing guides, samples, or reports without explicit approval.

For every checklist step, the system stores:

- Source type.
- Source ID.
- Source timestamp when available.
- Source URL for tweets.
- Exact quote or close paraphrase quote used for the step.
- A source-fidelity flag: `quoted`, `paraphrase_from_source`, or `user_customization`.
- The exact sub-step text.
- The expected artifact.
- The test that decides completion.

If a step cannot be traced to a source or to an explicit project requirement, it must be marked `needs_review`, not silently treated as source-proven.

The corpus miner must separate three outputs:

1. Reference source records.
2. Candidate sub-steps with citations.
3. User project records.

Only the first two outputs can come from tweets and external notes. The third comes from the user's own folders, repositories, and chats.

## 4. Corpus mining plan

The mining is not complete yet.

Current raw state:

- Seven tweet corpora contain 6,294 rows.
- 4,922 rows are unique tweet IDs.
- 1,372 rows are repeated copies across corpora.
- Every tweet record in the seven raw corpora carries `score: 0`. This is a missing or unpopulated source field, not a engagement judgement made by the readiness tool.
- Because engagement values are absent from the source data, engagement ranking is impossible. Any apparent ordering in a report that used `score` is an artifact order from deterministic code, not evidence that one tweet performed better.
- The current candidate and ranked step files are candidate mining output for process steps, not project score output and not a ranking of external ideas to build.

Mining design:

1. Normalize the seven JSON corpora into one deduplicated tweet reference table keyed by tweet ID.
2. Preserve all original fields and corpus membership.
3. Repair mojibake carefully only for display; keep raw text unchanged for evidence.
4. Extract only content that contains process language, method language, checklists, tool instructions, sequencing language, launch language, funding language, or application language.
5. Keep a separate rejected-sample audit file so the reviewer can see the kinds of tweets and note lines that were excluded: jokes, political rants, personal venting, news links, unrelated promotions, screenshots without instructions, vague motivation without an action, and chatter about another person's product with no reusable process.
6. Group candidate steps by the existing category and any more precise variant taxonomy.
6. Preserve the source ID and quote for every candidate step.
7. Produce `evidence_candidates.json` and `evidence_candidates.md`, not a project ranking.
8. Store the rejected-sample audit separately, with reason codes, so excluded content remains inspectable without becoming a checklist source.

For Simplenotes:

1. Continue using the live 1,826-note sync as the source.
2. Export a note reference table with note ID, modification time, tags, and content.
3. Mine the 172 already-relevant notes first.
4. Then mine the full 1,826-note set for new process steps.
5. Mark the 13 selected notes as high-value because they contain end-to-end methods, but do not stop at those 13.
6. Treat the empty `77796172550446928ce7bb5a48c7480f` note as a known artifact-name stub, not as a completed process source.

Non-negotiable exclusion:

- A tweet or note is never scored as a user project.
- An optional "ideas to build" list may name external items, but it must live in a separate report and must not affect any readiness score.
- The optional "ideas to build" artifact is deliberately deferred to the final migration phase. Core readiness, source mining, dependency graph, guides, variants, and reporting are completed first.

## 5. Checklist model

Each check becomes a node in a source-backed execution graph.

Proposed record shape:

```text
id
category
applicable_project_types
title
goal
completion_test
completion_checks
completion_state
input_artifacts
output_artifacts
dependencies
substeps
guides
tools
ai_prompts
evidence
source_fidelity
review_status
variant_overrides
```

A check is complete only when:

1. The artifact exists.
2. The artifact is inside the selected project inventory or an explicitly linked artifact location.
3. The artifact satisfies the completion test.
4. The artifact is current enough for the project snapshot.

Sub-step rules:

- Every sub-step names one action.
- Every action produces one artifact, decision, or measurable state.
- No umbrella action such as "prepare the investor story" remains without sub-steps.
- Every sub-step has a verification method.
- Dependencies prevent "build demo" before "define target user".
- The same step can be reused through a dependency, not copied as a different unrelated check.

Segment behavior:

- Categories are tags, not a strict sequence.
- A project runs one selected applicable subset by default. An optional multi-subset toggle may activate more than one applicable subset when they genuinely conflict, overlap, or apply in parallel.
- Opportunities checks can require build checks through dependencies.
- Funding checks can require marketing, traction, legal, and quality checks through dependencies.
- Bootstrap and pre-sell are alternative routes, not mandatory stages.

### Dependency mapping system

This is the most important subsystem. It must be perfected before expansion.

The dependency graph is a directed acyclic graph. Nodes are granular readiness actions, not umbrella categories. Edges express execution order and evidence flow.

Edge record:

```text
edge_id
from_node
to_node
edge_type
requirement_level
reason
source_ids
source_fidelity
variant_scope
conflict_resolution
review_status
```

Edge types:

- `requires`: the target must be complete before the source can complete.
- `produces_input_for`: the target creates or updates an artifact consumed by the source.
- `validates`: the target is the check that proves the source artifact is usable.
- `informs`: the target supplies a decision or measurement but does not block.
- `unlocks_variant`: the target activates a variant or project type.
- `alternative_to`: the edge marks replaceable paths, such as bootstrap and external funding.
- `contradicts`: the edge marks steps or artifacts that must stay consistent.

Requirement levels:

- `blocking`: completion is impossible while the prerequisite is incomplete.
- `gate`: the guide cannot start the dependent action until the prerequisite passes its completion check.
- `recommended`: the prerequisite should exist but may be overridden with a recorded reason.
- `informational`: no execution block.

Dependency state:

- Compute transitive closure for every node.
- Reject cyclic graphs at load time.
- Reject duplicate edges that carry conflicting requirement levels.
- Detect and report contradictory completion states, such as a marked-complete child whose prerequisite is still incomplete.
- Propagate project evidence through edges so one artifact, such as the target-user statement, can satisfy several downstream checks without duplicate evidence storage.
- Store the dependency path used to block or unblock a node, not just the immediate edge.

Guide generation rules:

- Derive the next actionable list from unmet blocking or gate prerequisites, never from a fixed category order.
- Show the user the complete prerequisite chain for every next action.
- Offer the smallest next action inside the concrete source-proven guide.
- Allow an override only with a reason, an owner, and a timestamp.
- Preserve the override audit trail.

Acceptance tests for the graph:

- The graph has no cycles.
- Every edge has a source ID or `needs_review`.
- Every blocking edge has a stated reason.
- `build.interactive_demo` cannot complete before the granular child state equivalent to defining target user and scoped outcome is complete.
- A variant cannot bypass a blocking dependency without a recorded override.
- Multiple project subsets can be selected without duplicating shared nodes.
- A changed artifact recomputes all downstream states deterministically.

## 6. Dynamic project inventory

The readiness tool owns a project inventory service.

Discovery sources:

- GitHub source repositories through the existing authenticated refresh.
- Personal context project roots.
- Spec folders and scratch project folders.
- Documents roots.
- Chat-connected project folders.
- Explicitly registered artifact folders.

Each discovered project gets:

- Project ID.
- Display name.
- Root path.
- Project type.
- Source list.
- Last refresh time.
- Last scan time.
- Evidence lane.
- Owner-facing status.

Classification separates two axes:

- Location type: repository, spec folder, docs root, scratch folder, chat project folder.
- Evidence lane: proof or intent.

A document or specification folder can be a proof location when it holds the artifact itself. Examples are a launch plan, pitch deck, PRD, customer interview file, grant application, press kit, or contract summary. It remains intent when it only contains wishes, ideas, or a to-do list. Lane is decided by file semantics and artifact checks, not by folder name.

The fixed portfolio inventory from `portfolio.py` can remain as an import source, but it must not be the upper bound of discovered projects.

## 7. Scanner and matcher design

The new scanner keeps the current safe text-only model but removes the arbitrary barriers.

File policy:

- Use text extensions as now.
- Make the 2 MB file limit a configurable setting with a much larger default or no limit.
- Make the 60 MB project limit a configurable setting or remove it.
- Stream large text files in chunks for hash and line context.
- Never upload source content by default.
- Treat binary and unknown encrypted files as not scannable evidence, not as completed work.

The reason for the no-upload default is control and exposure risk. Project files, tweets, notes, chats, memories, contracts, financial data, credentials, private source code, and session histories can contain personal or business secrets. An upload creates a copy outside this machine and can make deletion, retention, training use, retention audits, and provider-side data safety harder to prove. Local matching preserves the same evidence trail without moving source content.

Match policy:

1. Cheap literal prefilter.
2. Deterministic exact regex or structured field match.
3. AI semantic match runs next when deterministic matching did not produce a high-confidence result, including partial matches, ambiguous artifacts, open-ended documents, and semantic equivalents that no regex can safely express.
4. AI semantic match is a candidate layer, never as a hidden authority.
5. Store all evidence, not only three excerpts.
6. Render chosen excerpts in reports, but the database keeps every match.

The initial prefilter and deterministic layers exist for practical performance and resource use. An ideal end state can lead with AI matching and filtering. The current design keeps deterministic checks first so the system remains fast on a CPU-only machine and so high-confidence completion does not depend on an AI service.

AI semantic pass rules:

- The model receives the project file text, the check definition, and the accepted source context.
- It must return a verdict, confidence, exact evidence location, and the reason for the verdict.
- It may not fabricate a file path, quote, artifact, or source ID.
- A semantic gap candidate must be confirmed by the deterministic tool or by a human reviewer before the score changes.
- AI can also rewrite or customize a step guide only after the source-faithful step is accepted.
- A semantic completion candidate is stored separately from deterministic evidence until confirmed.

Reports must show:

- Deterministic evidence.
- AI candidate evidence.
- Human confirmation state.
- The exact source definition used.

## 8. Guide generation

The tool has two guide kinds.

Source-proven guides:

- Derived only from cited tweets, notes, and user records.
- Use the source's own method, sequence, terms, and constraints.
- Mark every step with its source IDs.
- Reject invented sub-steps.

Project-specific generated guides:

- Combine accepted source-proven steps with the user's project profile.
- Ask for or discover project type, stage, target user, constraints, offer, deadline, audience, and existing assets.
- Produce a personalized execution list, artifact checklist, tool commands, and AI prompts.
- Keep the source-faithful core visible so the user can separate source method from generated customization.

For each gap, the tool should offer at least:

- The exact missing artifact.
- The smallest next action.
- The longer source-proven process.
- A local script or command path if one exists.
- A safe AI prompt if AI can help.
- A completion test.

## 9. Refresh and scheduling

The readiness tool should not own tweet scraping, GitHub mirror refresh, or chat export collection. It consumes their outputs.

Pipeline:

1. Twitter scraper pulls bookmarks, threads, histories, and readiness corpora.
2. The GitHub refresh task refreshes source repositories daily.
3. The chat export watcher archives and imports official exports.
4. The readiness inventory discovers projects from those outputs.
5. The readiness scanner updates project evidence and gap state.
6. The guide generator produces action lists from current gaps.
7. Reports store history so changes remain auditable.

Required schedules:

- GitHub source refresh: daily, already installed.
- Chat export watch: every five minutes, already installed.
- Dynamic project folder scan: periodically, so new scratch projects and spec subfolders are found.
- Full readiness scoring: periodically after discovery and corpus changes.
- Corpus re-mining: only when source corpora or checklist version changes.

The user's daily project work means all readiness records are mutable. The report is a snapshot with timestamp and version, not a completed history.

## 10. Variant model

The long-term product needs many source-backed checklist variants.

Proposed variant dimensions. This is an initial set, not an exhaustive taxonomy.

Additional dimensions already visible from the source material and product goal:

- Customer type: consumer, small business, enterprise, government, nonprofit, creator, investor, regulator.
- Distribution channel: X, LinkedIn, YouTube, TikTok, WhatsApp, email, community, marketplace, partner, direct sales, press.
- Monetization model: one-time purchase, subscription, service retainer, commission, marketplace take rate, usage pricing, licensing, sponsorship, grant-funded.
- Team and execution shape: solo, small team, agency, contractor, volunteer network, cofounder search, family business.
- Time pressure: fixed deadline, rolling application, weekend build, 30-day launch, quarter plan.
- Platform and delivery: web, desktop, mobile, CLI, browser extension, backend, integration, hardware, physical service.
- Data sensitivity and risk: finance, health, minors, identity, legal, elections, security, immigration, personally identifiable information.
- Market and jurisdiction: geography, language, local regulation, payment method, currency, tax and licensing, immigration or sponsorship rules.
- Technical constraint: no-code, low-code, hosted platform, local-first, privacy-first, offline use, single tenant, multi-tenant.
- Trust and accessibility: brand trust, accessibility support, language support, literacy level, device class, intermittent connectivity.

- Project type: SaaS, mobile app, website, agent tool, internal tool, automation service, AI product, marketplace, hardware business, service business, content project.
- Opportunity type: hackathon, accelerator, grant, scholarship, fellowship, competition, angel round, pre-seed, seed, venture debt, prize, award, open call.
- Application type: job, scholarship, grant, immigration or sponsorship, freelance platform, partnership, vendor, press, creator, incubation.
- Business stage: idea, pre-MVP, MVP, launched, revenue, growth, stalled.
- Domain niche: solar, fintech, job tools, AI tools, education, e-commerce, crypto, health, energy, marketplace, creator tools, local services.
- Delivery constraint: zero budget, solo founder, part-time, no code, regulated domain, non-software business.

Every variant is a set of node IDs and source-backed overrides. It should not duplicate unrelated logic. The core graph holds shared steps; the variant activates dependencies and constraints.

## 11. Data and privacy model

- All scanning, guide generation, and reports run locally by default.
- No project file, tweet, note, or chat is uploaded to an external AI service as part of the default design.
- Raw exports stay append-only.
- Derived indexes can be rebuilt.
- Every report stores source provenance and generation timestamp.
- The QMD vector job remains optional; full vector completion is not a blocker for deterministic reports.

## 12. Migration plan

Phase 0: Architecture approval. This document is the artifact.

Phase 1: Source mining.

- Build the deduplicated tweet reference table.
- Mine all 4,922 unique tweets for process language.
- Mine all 1,826 live notes, starting with the 172 relevant notes.
- Produce candidate sub-steps with source IDs and exact quotes.
- Produce review queues instead of silently approving AI extraction.

Phase 2: Graph and schema.

- Define the node schema.
- Convert the 28 umbrella checks into parents with granular child nodes.
- Define dependencies and variant overrides.
- Define completion tests.

Phase 3: Pilot variant.

- Build one build-category variant.
- Run it against the 62 current project locations.
- Show deterministic evidence, gaps, guides, and source citations.
- Review before expansion.

Phase 4: Dynamic inventory and scheduling.

- Add non-repo project roots.
- Separate proof and intent lanes by artifact semantics.
- Add periodic scans and historical snapshots.

Phase 5: Expansion.

- Add funding, marketing, opportunities, bootstrap, pre-sell, and application variants.
- Add project-type and venture-type checklist files generated from the shared graph.

## 13. Success criteria

- No fixed project count.
- No arbitrary 2 MB file, 60 MB project, or three-excerpt cap in normal use.
- Every granular step has source IDs or explicit `needs_review` state.
- Segments reuse shared steps through dependencies.
- Saved tweets and notes are guide sources only, never user project scores.
- Reports update from a scheduled dynamic inventory.
- The tool produces artifact-specific guides, not just gap lists.
- The user can trace any instruction back to the exact tweet, note, or own project record.