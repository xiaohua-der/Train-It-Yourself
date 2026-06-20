#!/usr/bin/env python3
"""Validate a dynamically structured source-reproduction project."""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path


BASE_REQUIRED = ("requirements.txt", "README.md", "provenance.json", "reproduction_manifest.json")
PLACEHOLDERS = re.compile(r"\b(TODO|replace scaffold)\b", re.IGNORECASE)
VALID_ORIGINS = {"copied-source", "adapted-source", "new-glue", "mixed"}


def module_roots(source_root: Path | None) -> set[str]:
    if source_root is None or not source_root.exists():
        return set()
    roots = {p.name for p in source_root.iterdir() if p.is_dir() and (p / "__init__.py").exists()}
    for folder in ("src", "python"):
        base = source_root / folder
        if base.is_dir():
            roots.update(p.name for p in base.iterdir() if p.is_dir() and (p / "__init__.py").exists())
    return roots


def load_json(path: Path, errors: list[str]) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            errors.append(f"{path.name}: top level must be an object")
            return {}
        return value
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"{path.name}: invalid JSON: {exc}")
        return {}


def validate(output: Path, source_root: Path | None = None) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    for name in BASE_REQUIRED:
        if not (output / name).is_file():
            errors.append(f"missing required file: {name}")
    if errors:
        return errors, warnings

    manifest = load_json(output / "reproduction_manifest.json", errors)
    provenance = load_json(output / "provenance.json", errors)
    modules = manifest.get("modules", {})
    entrypoints = manifest.get("entrypoints", {})
    generated = provenance.get("generated_files", {})
    if not isinstance(modules, dict) or not modules:
        errors.append("reproduction_manifest.json: modules must be a non-empty object")
        modules = {}
    if not isinstance(entrypoints, dict):
        errors.append("reproduction_manifest.json: entrypoints must be an object")
        entrypoints = {}

    required_modules: dict[str, str] = {}
    for relative, metadata in modules.items():
        if not isinstance(metadata, dict):
            errors.append(f"manifest module '{relative}' metadata must be an object")
            continue
        role = metadata.get("role")
        if not role:
            errors.append(f"manifest module '{relative}' missing role")
            continue
        if metadata.get("required", True):
            required_modules[relative] = role

    for kind, relative in entrypoints.items():
        if relative not in modules:
            errors.append(f"entrypoint '{kind}' references unlisted module '{relative}'")
    if any(role == "training" for role in required_modules.values()) and "train" not in entrypoints:
        errors.append("training reproduction has no 'train' entrypoint")

    parsed: dict[str, ast.AST] = {}
    for relative, role in required_modules.items():
        path = output / relative
        if not path.is_file():
            errors.append(f"missing required module: {relative}")
            continue
        if path.suffix != ".py":
            continue
        text = path.read_text(encoding="utf-8")
        if "PROVENANCE" not in text[:2000] or "Derived from:" not in text[:2000]:
            errors.append(f"{relative}: missing provenance header")
        # A source-faithful implementation may legitimately retain abstract/base
        # methods that raise NotImplementedError. Scaffold TODO markers remain
        # errors, while concrete implementation completeness is established by
        # provenance plus project-specific runtime checks.
        if PLACEHOLDERS.search(text):
            errors.append(f"{relative}: contains placeholder implementation")
        try:
            parsed[relative] = ast.parse(text, filename=relative)
        except SyntaxError as exc:
            errors.append(f"{relative}: syntax error: {exc}")

        entry = generated.get(relative)
        if not isinstance(entry, dict):
            errors.append(f"provenance.json: missing generated_files['{relative}']")
            continue
        if entry.get("role") != role:
            errors.append(f"provenance.json: role mismatch for {relative}")
        origin = entry.get("origin")
        if origin not in VALID_ORIGINS:
            errors.append(f"provenance.json: {relative} has invalid origin '{origin}'")
        if origin != "new-glue" and not entry.get("sources"):
            errors.append(f"provenance.json: {relative} source-derived file has no sources")
        if not entry.get("verification"):
            warnings.append(f"provenance.json: {relative} has no verification records")

    for relative in generated:
        if relative not in modules and relative.endswith(".py"):
            warnings.append(f"provenance file '{relative}' is not listed in manifest modules")

    forbidden = module_roots(source_root)
    local_roots = {Path(relative).parts[0].removesuffix(".py") for relative in modules}
    for relative, tree in parsed.items():
        for node in ast.walk(tree):
            roots: list[tuple[str, int]] = []
            if isinstance(node, ast.Import):
                roots.extend((alias.name.split(".", 1)[0], node.lineno) for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                roots.append((node.module.split(".", 1)[0], node.lineno))
            for root, lineno in roots:
                if root in forbidden and root not in local_roots:
                    errors.append(f"{relative}:{lineno}: imports source package '{root}'")

    behavior = manifest.get("behavior", {})
    if isinstance(behavior, dict):
        if behavior.get("parameterization") in (None, "undecided"):
            warnings.append("manifest behavior.parameterization is undecided")
        if behavior.get("training_style") in (None, "undecided"):
            warnings.append("manifest behavior.training_style is undecided")
        if any(role == "training" for role in required_modules.values()) and not behavior.get(
            "training_lifecycle_visible"
        ):
            errors.append("manifest does not confirm that the complete training lifecycle is visible")

    readme_text = (output / "README.md").read_text(encoding="utf-8").lower()
    for phrase in ("architecture", "parameters", "where to modify", "verification"):
        if phrase not in readme_text:
            warnings.append(f"README.md: missing '{phrase}' section")
    for relative in entrypoints.values():
        if relative.lower() not in readme_text:
            warnings.append(f"README.md: missing command/reference for entrypoint '{relative}'")

    config_roles = [path for path, role in required_modules.items() if role == "configuration"]
    if not config_roles:
        warnings.append("manifest has no dedicated configuration module")
    model_roles = [role for role in required_modules.values() if role == "model-implementation"]
    if manifest.get("behavior", {}).get("model_localized") and not model_roles:
        errors.append("manifest claims model_localized but has no model-implementation module")

    modification_points = manifest.get("modification_points", {})
    if not isinstance(modification_points, dict):
        errors.append("manifest modification_points must be an object")
    else:
        essential_points = ("data", "model", "loss", "optimization")
        for point in essential_points:
            paths = modification_points.get(point)
            if not isinstance(paths, list) or not paths:
                warnings.append(f"manifest has no '{point}' modification point")
                continue
            for relative in paths:
                if relative not in modules:
                    errors.append(f"modification point '{point}' references unlisted module '{relative}'")

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--source-root", type=Path)
    args = parser.parse_args()
    errors, warnings = validate(
        args.output_dir.resolve(),
        args.source_root.resolve() if args.source_root else None,
    )
    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if errors:
        print(f"Validation failed: {len(errors)} error(s), {len(warnings)} warning(s)", file=sys.stderr)
        return 1
    print(f"Validation passed with {len(warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
