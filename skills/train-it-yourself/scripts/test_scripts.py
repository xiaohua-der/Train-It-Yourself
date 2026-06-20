from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scaffold import DEFAULT_MODULES, create_scaffold, parse_modules
from validate_output import validate


HEADER = '''"""
PROVENANCE
Source commit: abc123
Derived from:
- source.py::Symbol (lines 1-10)
Adaptations:
- Localized imports.
New glue:
- None.
Verification: source-verified
"""
'''


def implement_project(output: Path) -> None:
    manifest = json.loads((output / "reproduction_manifest.json").read_text(encoding="utf-8"))
    provenance = json.loads((output / "provenance.json").read_text(encoding="utf-8"))
    for relative, metadata in manifest["modules"].items():
        path = output / relative
        role = metadata["role"]
        body = HEADER + "\ndef identity(value):\n    return value\n"
        if role in {"training", "evaluation", "inference"}:
            body += '\n\ndef main():\n    return None\n\n\nif __name__ == "__main__":\n    main()\n'
        path.write_text(body, encoding="utf-8")
        provenance["generated_files"][relative] = {
            "role": role,
            "origin": "adapted-source",
            "sources": [{"path": "source.py", "symbols": ["Symbol"], "evidence": "source-verified"}],
            "adaptations": [],
            "new_glue": [],
            "verification": ["compiled"],
        }
    provenance["unverified"] = []
    (output / "provenance.json").write_text(json.dumps(provenance), encoding="utf-8")
    entries = manifest["entrypoints"]
    (output / "README.md").write_text(
        "# Architecture\nmodules\n\n# Parameters\nconfig\n\n# Where to modify\nall paths\n\n"
        "# Verification\ncomplete\n\n"
        + "\n".join(f"python {path}" for path in entries.values()),
        encoding="utf-8",
    )
    manifest["behavior"] = {
        "training_style": "explicit-loop",
        "parameterization": "dataclass+cli",
        "model_localized": any(m["role"] == "model-implementation" for m in manifest["modules"].values()),
        "training_lifecycle_visible": True,
    }
    by_role = {metadata["role"]: path for path, metadata in manifest["modules"].items()}
    train_path = by_role.get("training")
    manifest["modification_points"] = {
        "data": [by_role["dataset"]] if "dataset" in by_role else [train_path],
        "model": [by_role["model-implementation"]] if "model-implementation" in by_role else [train_path],
        "loss": [train_path],
        "optimization": [by_role.get("configuration", train_path), train_path],
    }
    (output / "reproduction_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


class ScriptTests(unittest.TestCase):
    def test_default_scaffold_is_dynamic_and_rejected_until_implemented(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "result"
            create_scaffold(out, "fixture")
            manifest = json.loads((out / "reproduction_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(set(manifest["modules"]), set(DEFAULT_MODULES))
            errors, _ = validate(out)
            self.assertTrue(any("placeholder" in error for error in errors))

    def test_custom_multimodal_architecture_passes(self) -> None:
        modules = parse_modules(
            "config.py:configuration,data/dataset.py:dataset,"
            "processing/processor.py:processor,processing/template.py:template,"
            "modeling/model.py:model-implementation,model_loader.py:model-loader,"
            "train_sft.py:training,inference.py:inference"
        )
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "result"
            create_scaffold(out, "multimodal fixture", modules=modules)
            implement_project(out)
            errors, warnings = validate(out)
            self.assertEqual(errors, [])
            self.assertEqual(warnings, [])

    def test_small_model_does_not_require_lora_or_adapter(self) -> None:
        modules = parse_modules(
            "config.py:configuration,dataset.py:dataset,model.py:model-implementation,"
            "train.py:training,evaluate.py:evaluation"
        )
        self.assertFalse(any("lora" in path or "adapter" in path for path in modules))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "result"
            create_scaffold(out, "small model", modules=modules)
            implement_project(out)
            errors, _ = validate(out)
            self.assertEqual(errors, [])

    def test_model_localized_claim_requires_model_source_module(self) -> None:
        modules = parse_modules("config.py:configuration,train.py:training")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "result"
            create_scaffold(out, "bad fixture", modules=modules)
            implement_project(out)
            manifest = json.loads((out / "reproduction_manifest.json").read_text(encoding="utf-8"))
            manifest["behavior"]["model_localized"] = True
            (out / "reproduction_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            errors, _ = validate(out)
            self.assertTrue(any("model_localized" in error for error in errors))

    def test_source_abstract_method_is_not_a_placeholder(self) -> None:
        modules = parse_modules(
            "config.py:configuration,dataset.py:dataset,"
            "model.py:model-implementation,train.py:training"
        )
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "result"
            create_scaffold(out, "abstract-base fixture", modules=modules)
            implement_project(out)
            dataset = out / "dataset.py"
            dataset.write_text(
                HEADER
                + "\nclass BaseDataset:\n"
                + "    def __getitem__(self, index):\n"
                + "        raise NotImplementedError\n\n"
                + "class ConcreteDataset(BaseDataset):\n"
                + "    def __getitem__(self, index):\n"
                + "        return index\n",
                encoding="utf-8",
            )
            errors, _ = validate(out)
            self.assertFalse(any("placeholder" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
