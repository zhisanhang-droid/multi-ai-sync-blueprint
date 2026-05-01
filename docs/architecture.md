# Architecture

## Goal

Provide one shared system for multiple AI tools while keeping:

- shared logic centralized
- local secrets private
- environment-specific behavior explicit
- risky rule overwrites gated

## Layers

### Shared Global Layer

Applies to multiple AI environments.

Typical content:

- default language
- output format defaults
- link handling conventions
- secret redaction in conversation
- shared research workflows

Recommended storage:

- Git repository

### Environment-Specific Global Layer

Applies to one environment only, but across many tasks.

Typical content:

- stronger confirmation rules for a root environment
- tool-specific path conventions
- environment-specific operational guardrails

Recommended storage:

- target-specific rule file or target overlay

### Project-Specific Layer

Applies only to one codebase, workspace, or project.

Typical content:

- repo-local conventions
- product-specific workflows
- deployment requirements

Recommended storage:

- project-local rule file or project memory

### Temporary / Experimental Layer

Applies during short-lived testing.

Typical content:

- trial prompts
- temporary evaluation workflow
- one-off migration or audit notes

Recommended storage:

- local branch
- scratch file
- temporary memory entry

## Data Types

### Rules

Highest-priority behavior definition.

Examples:

- `CLAUDE.md`
- `AGENTS.md`

Characteristics:

- small surface area
- high impact
- should not be overwritten casually

### Memories

Persistent preferences, references, and operating notes.

Characteristics:

- easier to sync automatically
- often safe to mirror with drift protection

### Skills

Reusable workflows and domain-specific instructions.

Characteristics:

- usually safe to sync by directory
- should still preserve local-only exceptions where intended

## Deployment Philosophy

### Good Candidates For Automatic Sync

- shared memories
- shared skills

### Better As Staged Or Reviewed Deployment

- main rule entry files
- target overlays with elevated permissions

## Secrets Model

Never put real secrets in shared Git.

Instead:

1. store secrets locally
2. describe retrieval method in rules
3. keep examples sanitized

## Drift Handling

When local files differ from shared source:

- do not silently overwrite by default
- report drift
- require review

This matters most for:

- top-level rules
- local environment overlays

## Practical Outcome

The system becomes:

- centralized enough to reduce drift
- cautious enough not to flatten important local differences
