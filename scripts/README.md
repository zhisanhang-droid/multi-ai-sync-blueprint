# Scripts

## `sync_ai_rules.py`

This script supports:

- dry-run comparison
- create/update apply mode
- backup-before-overwrite
- drift reporting
- extra local file reporting

It is best used first for:

- `memories`
- `skills`

For top-level rule files, prefer keeping deployment behind an explicit review step even if the script can compare them.

## Example

```bash
python3 scripts/sync_ai_rules.py --repo-root .
```

Limit to a single group:

```bash
python3 scripts/sync_ai_rules.py --repo-root . --group memories
```

Apply:

```bash
python3 scripts/sync_ai_rules.py --repo-root . --group memories --group skills --apply
```
