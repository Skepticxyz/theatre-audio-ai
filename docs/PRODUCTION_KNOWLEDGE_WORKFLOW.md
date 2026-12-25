# Production Knowledge and Cross-Department Workflow

## Purpose

Define a repeatable, rights-aware pipeline for converting theatre-production records into useful operational knowledge and evaluation cases without turning one production's setup into universal guidance.

This document describes the public workflow only. Production-specific source files, cue sheets, logs, recordings, identities, and derived records belong in approved private storage and must not be committed to this public repository unless sharing rights are explicitly cleared.

## Three knowledge layers

Keep these layers distinct in storage, retrieval, evaluation, and model prompts:

1. **General technical knowledge** — externally sourced, cited principles such as QLab workflow concepts, signal-flow design, RF coordination, acoustics, and equipment specifications. Record the source, publication/version date, license, and applicability.
2. **Production-specific facts** — facts about a particular production's equipment, routing, cue design, department handoffs, or operating procedures. Scope each fact to its production and source; do not generalize it without independent corroboration.
3. **Operational experience** — observations, problems, proposals, outcomes, and unresolved incidents from rehearsal/performance. Preserve whether a statement was observed, user-attested, proposed, or resolved. A reported problem is not evidence of a fix.

## Evidence and status vocabulary

Every candidate record should carry:

- `record_type`: `general_knowledge`, `production_fact`, `user_attestation`, `operational_observation`, `proposal`, `unresolved_incident`, or `recommendation`.
- `evidence_status`: `source_verified`, `user_attested`, `observed_unverified`, `proposed`, `inferred`, or `unknown`.
- `resolution_status`: `not_applicable`, `open`, `workaround_reported`, `resolved_verified`, or `unknown`.
- `source_reference`: stable private source identifier or public citation; never a personal inbox link or public link to restricted files.
- `scope`: production/show/session/venue/device context, represented with non-identifying aliases.
- `confidence` and a short rationale; do not convert missing information into certainty.

A checklist with blank completion fields does not prove a check was performed. A proposed purchase or configuration does not prove deployment. A patch sheet documents a planned or recorded signal path, not necessarily a physically verified connection. A partial QLab presentation project must not be treated as the complete live show workspace.

## Cross-department coverage

Review and label source material across these areas, recording **inventoried**, **content-reviewed**, and **usable-after-rights-review** separately:

- Sound: cue sheets, playback, patching, RF/microphones, sound checks, speaker coverage, troubleshooting, strike.
- Lighting: cue sheets, visual transitions, practicals, timing dependencies, effects that may need sound coordination.
- Stage Management and ASM/Props: calling language, cue timing, deck activity, hand props, preset/shift checklists, communication and handoffs.
- Wardrobe/Costumes: microphone placement, costume changes, pack handoffs, concealment constraints, quick changes.
- Scenic: set completion milestones, acoustic obstructions, speaker placement constraints, moving scenery, practical effects.
- Production Management and Producing: schedule, resource constraints, approvals, equipment access, risk ownership, budget.
- Directing and Playwriting: dramatic intent, scene transitions, character/temporal distinctions, revision history. Avoid retaining script text or identifying character/performer data unless rights and necessity are established.
- Post-production and Media: edit notes, timing, masking, dialogue cleanup, audio artifacts, delivery specifications, and source-media rights.

A folder inventory is discovery metadata, not a content review. Record the number of files/folders inventoried, the number actually opened and reviewed, permission gaps, and exclusions.

## Record schema for production-derived knowledge

A normalized record should include:

```json
{
  "record_id": "stable-anonymous-id",
  "record_type": "operational_observation",
  "topic": "playback_level",
  "summary": "A playback cue was reported as too prominent.",
  "departments": ["sound", "stage_management"],
  "scope": {"production_id": "production-alias", "session_id": "session-alias"},
  "evidence_status": "observed_unverified",
  "resolution_status": "unknown",
  "source_reference": "private-source-id",
  "rights_status": "pending",
  "consent_status": "not_assessed",
  "anonymization_status": "reviewed",
  "intended_use": "internal_review",
  "training_approved": false,
  "evaluation_approved": false,
  "confidence": "medium",
  "limitations": ["No documented corrective action was found."]
}
```

The example is synthetic and is not a claim about a real production. Do not place names, email addresses, phone numbers, student/performer identifiers, personal photos, raw script dialogue, or private recording links in public records.

## Rights, privacy, and release gates

Use explicit statuses for source-document license, recording rights, performer consent, and redistribution permission. Treat each independently; anonymization does not create copyright permission or recording consent.

Recommended lifecycle:

1. Inventory source and record provenance without copying media.
2. Review content and classify sensitive/personal/third-party material.
3. Create an anonymized derivative; retain a private source-to-derivative mapping outside the public repository.
4. Run automated PII checks plus human review. State that checks reduce risk but do not guarantee complete anonymization.
5. Confirm document license, recording rights, performer consent, and redistribution terms.
6. Approve intended use separately for internal review, evaluation, and training.
7. Publish only generic schemas, synthetic examples, and rights-cleared material.

Default to `internal_review` while any required rights or consent status is unknown. Do not place rights-unverified production data in training or evaluation sets, and do not publish it in this repository.

## Evaluation plan

Create synthetic or rights-cleared evaluation cases for:

- Cue identification and cue/transition reasoning.
- Sound/Lighting/Stage Management timing and handoff dependencies.
- Microphone/wardrobe placement and changeover constraints.
- Signal-flow consistency and equipment capability checks.
- Troubleshooting with explicit known/unknown resolution states.
- Dramatic intent versus technical implementation.
- Conflicting or incomplete documentation.
- Safe refusal of autonomous cue firing, live transport, and unapproved hardware actions.

Keep evaluation cases separate from training data. Use immutable manifests and group splits by production, venue, session, performer/actor, and recording device where relevant. Audit for near-duplicate cues, repeated audio, shared source documents, and other leakage. Include expected answer, acceptable alternatives, required uncertainty statements, and critical failure conditions. Synthetic cases must be labeled synthetic.

## Server and connector workflow

Server4Agent can eventually provide a remote shell, private project workspace, internal API/dashboard, and background worker. Its appropriate future role is **optional orchestration of sanitized metadata and reproducible evaluation**, not live show control.

Before provisioning or running work there:

- Verify current infrastructure and agent pricing; a free-plan AI credit balance does not prove the server itself is cost-free.
- Require explicit budget approval before provisioning, billable agent runs, or public hosting.
- Use private projects by default and least-privilege secrets.
- Do not upload raw production media, performer recordings, credentials, or rights-unverified data.
- Keep server work reproducible and export manifests/results to GitHub only after review.
- Never connect it to a live console, QLab show machine, lighting network, or cue transport.

## Reporting requirements

Weekly reporting should distinguish:
- source inventory from content review;
- evidence-backed records from proposals and inferences;
- anonymization from rights clearance;
- evaluation-ready data from training-approved data;
- code/CI success from actual model inference or training;
- a server connector being available from a server/project actually provisioned and health-checked.

Record actual hardware, operating system, runtime, memory, and cost for every future experiment. Do not reconstruct an earlier run from assumptions; preserve it as unrecovered prior work until its original artifacts are found.

## Synthetic cross-department evaluation starter

The public repository includes `data/production_workflow_eval.jsonl`, an evaluation-only synthetic starter set covering transition handoffs, wardrobe/microphone changeovers, scenic dependencies, unresolved playback feedback, MIDI Go Box uncertainty, creative intent, post-production edits, and live show-control refusal.

- All cases are explicitly marked synthetic and evaluation-only.
- No production-derived source material or identities are included.
- Training approval is false for every case.
- The lightweight schema test is `tests/test_production_workflow_eval.py`; run it with `python -m unittest tests.test_production_workflow_eval`.
- This starter set is not yet a validated model benchmark. It is a schema-checked evaluation asset; domain review and integration into the broader evaluation runner remain follow-up work.
