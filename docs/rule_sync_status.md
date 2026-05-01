# Rule Sync Status

## Summary

In this blueprint, rule sync is intentionally treated differently from memory and skill sync.

Recommended maturity model:

- `memories`: automated
- `skills`: automated
- `rules`: staged, reviewed, then deployed

## Why

Main rule files are higher priority than memory or skill files.

Bad overwrite examples:

- wrong confirmation policy
- wrong secret handling guidance
- wrong project-vs-global scope

Those errors are more damaging than a mismatched memory note.

## Safe Recommendation

Use automation for:

- directory comparison
- create-only sync
- drift detection
- backup-before-overwrite

Keep review gates for:

- main rule file replacement
- target-specific overlays
- any ambiguous priority decision

## What "Shared Rule Added" Actually Means

Adding a rule to shared Git source does not always mean local rule entry files were already updated.

A safer sequence is:

1. add the rule to the shared definition
2. inspect target mapping
3. confirm affected targets
4. deploy deliberately

## AI Self-Check

Before proposing any sync, an AI should inspect:

- shared manifest
- architecture docs
- target mapping
- its own local entry files
- local drift status

Then it should explain:

- what layer the change belongs to
- what files are affected
- what targets are in scope
- whether the action is safe to automate
