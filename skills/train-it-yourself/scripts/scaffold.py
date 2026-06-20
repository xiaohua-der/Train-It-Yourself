#!/usr/bin/env python3
"""Create a dynamic source-reproduction project from a role manifest."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


DEFAULT_MODULES = {
    "config.py": "configuration",
    "dataset.py": "dataset",
    "model.py": "model-implementation",
    "train.py": "training",
    "evaluate.py": "evaluation",
}


def parse_modules(value: str | None) -> dict[str, str]:
    if not value:
        return DEFAULT_MODULES.copy()
    modules: dict[str, str] = {}
    for item in value.split(","):
        item = item.strip()
        if not item:
            continue
        try:
            path, role = item.rsplit(":", 1)
        except ValueError as exc:
            raise ValueError(f"Invalid module '{item}'; expected path.py:role") from exc
        path, role = path.strip().replace("\\", "/"), role.strip()
        if not path.endswith(".py") or not role:
            raise ValueError(f"Invalid module '{item}'")
        if path.startswith("/") or ".." in Path(path).parts:
            raise ValueError(f"Unsafe module path '{path}'")
        modules[path] = role
    if not modules:
        raise ValueError("At least one module is required")
    return modules


def infer_entrypoints(modules: dict[str, str]) -> dict[str, str]:
    entrypoints = {}
    role_names = {
        "training": "train",
        "evaluation": "evaluate",
        "inference": "infer",
    }
    for path, role in modules.items():
        if role in role_names:
            entrypoints[role_names[role]] = path
    return entrypoints


def provenance_stub(target: str, role: str) -> str:
    return f'''"""
PROVENANCE
Source commit: unknown
Derived from:
- TODO: path/to/source.py::SymbolName (lines unknown)
Adaptations:
- TODO: describe source-preserving structural changes.
New glue:
- TODO: describe newly authored wiring.
Verification: unverified
Role: {role}
Target: {target}
"""

'''


def placeholder_body(role: str) -> str:
    if role in {"training", "evaluation", "inference"}:
        return (
            'def main() -> None:\n'
            '    raise NotImplementedError("replace scaffold")\n\n\n'
            'if __name__ == "__main__":\n'
            '    main()\n'
        )
    return 'raise NotImplementedError("replace scaffold")\n'


def create_scaffold(
    output: Path,
    target: str,
    force: bool = False,
    modules: dict[str, str] | None = None,
) -> None:
    modules = modules or DEFAULT_MODULES.copy()
    output.mkdir(parents=True, exist_ok=True)

    for relative, role in modules.items():
        path = output / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and not force:
            continue
        path.write_text(provenance_stub(target, role) + placeholder_body(role), encoding="utf-8")
        if path.parent != output:
            init = path.parent / "__init__.py"
            if not init.exists():
                init.write_text("", encoding="utf-8")

    manifest = {
        "schema_version": "2.0",
        "target": target,
        "entrypoints": infer_entrypoints(modules),
        "modules": {
            path: {
                "role": role,
                "required": True,
                "description": "",
            }
            for path, role in modules.items()
        },
        "behavior": {
            "training_style": "undecided",
            "parameterization": "undecided",
            "model_localized": any(role == "model-implementation" for role in modules.values()),
            "training_lifecycle_visible": False,
        },
        "modification_points": {},
    }
    manifest_path = output / "reproduction_manifest.json"
    if force or not manifest_path.exists():
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    requirements = output / "requirements.txt"
    if force or not requirements.exists():
        requirements.write_text("# Pin dependencies required by the selected workflow.\n", encoding="utf-8")

    train_entry = manifest["entrypoints"].get("train", "<train-entrypoint>")
    eval_entry = manifest["entrypoints"].get("evaluate", manifest["entrypoints"].get("infer", "<eval-entrypoint>"))
    readme = output / "README.md"
    if force or not readme.exists():
        readme.write_text(
            f"# Source reproduction\n\nTarget: {target}\n\n"
            "## Architecture\n\nDescribe each generated module and why it exists.\n\n"
            "## Parameters\n\nDescribe config and override mechanism.\n\n"
            f"## Train\n\n```bash\npython {train_entry}\n```\n\n"
            f"## Evaluate or infer\n\n```bash\npython {eval_entry}\n```\n\n"
            "## Where to modify\n\n- Data:\n- Model/forward:\n- Loss:\n- Trainable parameters:\n- Optimization:\n- Evaluation:\n\n"
            "## Verification and limitations\n\nTODO\n",
            encoding="utf-8",
        )

    provenance = output / "provenance.json"
    if force or not provenance.exists():
        payload = {
            "schema_version": "2.0",
            "target": target,
            "source_repository": {
                "path_or_url": "unknown",
                "commit": "unknown",
                "license": "unknown",
            },
            "generated_files": {
                path: {
                    "role": role,
                    "origin": "unknown",
                    "sources": [],
                    "adaptations": [],
                    "new_glue": [],
                    "verification": [],
                }
                for path, role in modules.items()
            },
            "unverified": ["Scaffold has not been implemented or verified."],
            "notes": [],
        }
        provenance.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--target", default="unspecified repository workflow")
    parser.add_argument(
        "--modules",
        help="Comma-separated path.py:role entries; paths may include packages.",
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    modules = parse_modules(args.modules)
    create_scaffold(args.output_dir.resolve(), args.target, args.force, modules)
    print(f"Created dynamic reproduction scaffold at {args.output_dir.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
