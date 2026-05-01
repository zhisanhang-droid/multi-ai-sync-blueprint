#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import hashlib
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import yaml


@dataclass(frozen=True)
class FileDecision:
    group: str
    target_name: str
    relative_path: str
    action: str
    source_path: Path
    target_path: Path


def safe_exists(path: Path) -> tuple[bool, str | None]:
    try:
        return path.exists(), None
    except PermissionError as exc:
        return False, str(exc)


def safe_is_dir(path: Path) -> tuple[bool, str | None]:
    try:
        return path.is_dir(), None
    except PermissionError as exc:
        return False, str(exc)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Dry-run sync planner for shared AI rules, memories, and skills."
    )
    parser.add_argument(
        "--repo-root",
        default=".",
        help="Repository root that contains sync_manifest.yaml.",
    )
    parser.add_argument(
        "--manifest",
        default="sync_manifest.yaml",
        help="Path to manifest, relative to --repo-root unless absolute.",
    )
    parser.add_argument(
        "--group",
        action="append",
        help="Limit output to one or more shared groups, e.g. --group memories.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply create/update actions while preserving review gates for drift.",
    )
    return parser.parse_args()


def load_manifest(repo_root: Path, manifest_arg: str) -> dict:
    manifest_path = Path(manifest_arg)
    if not manifest_path.is_absolute():
        manifest_path = repo_root / manifest_path
    with manifest_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def should_exclude(path: Path, relative_path: Path, patterns: Iterable[str]) -> bool:
    rel = relative_path.as_posix()
    name = path.name
    for pattern in patterns:
        if fnmatch.fnmatch(name, pattern) or fnmatch.fnmatch(rel, pattern):
            return True
    return False


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def iter_source_files(source_dir: Path, exclude_patterns: list[str]) -> list[tuple[Path, Path]]:
    results: list[tuple[Path, Path]] = []
    for path in sorted(source_dir.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(source_dir)
        if should_exclude(path, relative, exclude_patterns):
            continue
        results.append((path, relative))
    return results


def plan_group(
    group_name: str,
    group_cfg: dict,
    repo_root: Path,
    defaults: dict,
) -> tuple[list[FileDecision], dict[str, int]]:
    source_dir = repo_root / group_cfg["source"]
    exclude_patterns = list(defaults.get("exclude_patterns", []))
    protect_if_changed = bool(defaults.get("protect_if_changed", True))
    source_files = iter_source_files(source_dir, exclude_patterns)
    decisions: list[FileDecision] = []
    stats = {"same": 0, "create": 0, "review": 0, "extra": 0}

    for target in group_cfg.get("targets", []):
        target_root = Path(target["path"])
        allowed_extra_files = set(target.get("allowed_extra_files", []))
        source_rel_set = {relative.as_posix() for _, relative in source_files}

        for source_path, relative in source_files:
            target_path = target_root / relative
            target_exists, target_exists_error = safe_exists(target_path)
            if target_exists_error:
                action = "review-permission-denied"
                stats["review"] += 1
            elif not target_exists:
                action = "create"
                stats["create"] += 1
            else:
                target_is_dir, target_is_dir_error = safe_is_dir(target_path)
                if target_is_dir_error:
                    action = "review-permission-denied"
                    stats["review"] += 1
                elif target_is_dir:
                    action = "review-target-is-dir"
                    stats["review"] += 1
                else:
                    same = file_sha256(source_path) == file_sha256(target_path)
                    if same:
                        action = "same"
                        stats["same"] += 1
                    elif protect_if_changed:
                        action = "review-different"
                        stats["review"] += 1
                    else:
                        action = "update"
            decisions.append(
                FileDecision(
                    group=group_name,
                    target_name=target["name"],
                    relative_path=relative.as_posix(),
                    action=action,
                    source_path=source_path,
                    target_path=target_path,
                )
            )

        target_root_exists, target_root_error = safe_exists(target_root)
        if target_root_error:
            decisions.append(
                FileDecision(
                    group=group_name,
                    target_name=target["name"],
                    relative_path=".",
                    action="review-target-root-permission-denied",
                    source_path=source_dir,
                    target_path=target_root,
                )
            )
            stats["review"] += 1
            continue
        if target_root_exists:
            try:
                target_iter = sorted(target_root.rglob("*"))
            except PermissionError:
                decisions.append(
                    FileDecision(
                        group=group_name,
                        target_name=target["name"],
                        relative_path=".",
                        action="review-target-root-permission-denied",
                        source_path=source_dir,
                        target_path=target_root,
                    )
                )
                stats["review"] += 1
                continue
            for target_path in target_iter:
                if not target_path.is_file():
                    continue
                relative = target_path.relative_to(target_root)
                if should_exclude(target_path, relative, exclude_patterns):
                    continue
                if relative.as_posix() in allowed_extra_files:
                    continue
                if relative.as_posix() not in source_rel_set:
                    decisions.append(
                        FileDecision(
                            group=group_name,
                            target_name=target["name"],
                            relative_path=relative.as_posix(),
                            action="extra-target-file",
                            source_path=source_dir / relative,
                            target_path=target_path,
                        )
                    )
                    stats["extra"] += 1

    return decisions, stats


def backup_path(repo_root: Path, target_name: str, relative_path: str) -> Path:
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    rel = Path(relative_path)
    return repo_root / ".sync_backups" / stamp / target_name / rel


def apply_decisions(
    repo_root: Path,
    decisions: list[FileDecision],
    defaults: dict,
) -> tuple[int, int]:
    applied = 0
    skipped = 0
    backup_enabled = bool(defaults.get("backup_before_overwrite", True))

    for decision in decisions:
        if decision.action not in {"create", "update"}:
            skipped += 1
            continue

        target_parent = decision.target_path.parent
        target_parent.mkdir(parents=True, exist_ok=True)

        if backup_enabled and decision.target_path.exists():
            dest = backup_path(repo_root, decision.target_name, decision.relative_path)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(decision.target_path, dest)

        shutil.copy2(decision.source_path, decision.target_path)
        print(
            f"APPLIED [{decision.target_name}] {decision.action}: "
            f"{decision.relative_path}"
        )
        applied += 1

    return applied, skipped


def print_group_report(group_name: str, decisions: list[FileDecision], stats: dict[str, int]) -> None:
    print(f"## {group_name}")
    print(
        f"same={stats['same']} create={stats['create']} review={stats['review']} extra={stats['extra']}"
    )
    interesting = [decision for decision in decisions if decision.action != "same"]
    if not interesting:
        print("No changes.\n")
        return

    for decision in interesting:
        print(
            f"- [{decision.target_name}] {decision.action}: "
            f"{decision.relative_path}"
        )
        print(f"  source: {decision.source_path}")
        print(f"  target: {decision.target_path}")
    print()


def main() -> int:
    args = parse_args()

    repo_root = Path(args.repo_root).resolve()
    manifest = load_manifest(repo_root, args.manifest)
    defaults = manifest.get("defaults", {})
    shared = manifest.get("shared", {})
    wanted_groups = set(args.group or shared.keys())

    print(f"Repo root: {repo_root}")
    print(
        f"Manifest: {(repo_root / args.manifest).resolve() if not Path(args.manifest).is_absolute() else Path(args.manifest).resolve()}"
    )
    print(f"Mode: {'apply' if args.apply else 'dry-run'}\n")

    overall_exit = 0
    for group_name, group_cfg in shared.items():
        if group_name not in wanted_groups:
            continue
        decisions, stats = plan_group(group_name, group_cfg, repo_root, defaults)
        print_group_report(group_name, decisions, stats)
        if args.apply:
            applied, skipped = apply_decisions(repo_root, decisions, defaults)
            print(f"Applied={applied} Skipped={skipped}\n")
        if stats["create"] or stats["review"] or stats["extra"]:
            overall_exit = 1

    deferred = manifest.get("deferred_targets", [])
    if deferred:
        print("## deferred-targets")
        for entry in deferred:
            print(f"- {entry['name']}: {entry['reason']}")

    return overall_exit


if __name__ == "__main__":
    raise SystemExit(main())
