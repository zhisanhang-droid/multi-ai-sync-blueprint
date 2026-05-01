# Multi-AI Sync Blueprint

A sanitized blueprint for sharing rules, memories, and custom skills across multiple AI environments without storing secrets in Git.

This repository is meant to document the operating model, not a copy of any private production setup.

## What This Solves

When one person uses multiple AI environments, drift becomes common:

- one tool gets a better rule, others do not
- one tool accumulates useful memory, others miss it
- custom skills or workflows split across machines
- secrets accidentally end up in shared docs or rule files

This blueprint proposes a safer model:

`Git source of truth -> selected local targets`

With an explicit split between:

- shared global rules
- shared memories
- shared custom skills
- environment-specific rules
- project-specific rules
- local secret cache

## Current Model

This blueprint intentionally separates sync maturity by layer:

- `memories`: good fit for automated sync
- `skills`: good fit for automated sync
- `rules`: defined centrally, but higher-risk and often better deployed with review gates

That means:

- shared rule sources can live in Git
- shared memory and skill directories can sync automatically
- local rule entry files such as `CLAUDE.md` or `AGENTS.md` may still require explicit review before overwrite

## Repository Layout

```text
docs/
  architecture.md
  rule_sync_status.md
examples/
  sync_manifest.example.yaml
scripts/
  README.md
  sync_ai_rules.py
```

## Core Principles

### 1. Git Is The Default Shared Source

Do not treat local AI directories as the default source of shared changes.

Default flow:

1. edit shared source in Git
2. review the impact
3. push
4. sync to already-onboarded environments

### 2. Secrets Never Go Into Shared Rules

Keep real secrets in local secret cache only.

Examples:

- `.env`
- local JSON secret store
- machine-local registry file

Shared rules should only describe how secrets are read at runtime.

### 3. Rules Need Priority Classification

Before propagating a rule, decide whether it is:

- a shared global rule
- an environment-specific global rule
- a project-specific rule
- a temporary or experimental rule

Do not skip this step.

### 4. Rules Are Higher Risk Than Memories Or Skills

Overwriting a main rule file changes top-level AI behavior.

So this blueprint recommends:

- auto-sync for memories and skills first
- staged rollout for main rule files

## Recommended Workflow

When asked to "add a rule and sync it", the intended workflow is:

1. classify rule priority
2. update shared Git source if it belongs in the shared layer
3. summarize:
   - files to change
   - targets to sync
   - environments in scope
4. confirm with the user
5. push
6. sync

## Included Files

- `docs/rule_sync_status.md`: explains what is and is not automated
- `docs/architecture.md`: explains the layering model
- `examples/sync_manifest.example.yaml`: generic sync manifest
- `scripts/sync_ai_rules.py`: dry-run and guarded apply helper

## Notes

- This repository is sanitized for sharing.
- No real usernames, hostnames, tokens, passwords, or private paths are included.
- Paths in examples are illustrative and should be adapted locally.
