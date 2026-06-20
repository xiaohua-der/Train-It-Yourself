# Extraction contract

## Evidence levels

- `source-verified`: confirmed in the selected source/configuration.
- `runtime-verified`: exercised successfully in the reproduction.
- `partially-verified`: core behavior confirmed with explicit remaining bounds.
- `inferred`: interpretation not established directly; minimize and disclose.
- `unknown`: unresolved; never guess.

## Architecture manifest

`reproduction_manifest.json` is authoritative for output structure:

```json
{
  "schema_version": "2.0",
  "target": "workflow",
  "entrypoints": {
    "train": "train.py",
    "evaluate": "evaluate.py"
  },
  "modules": {
    "config.py": {
      "role": "configuration",
      "required": true,
      "description": "Typed user-editable parameters"
    },
    "modeling/model.py": {
      "role": "model-implementation",
      "required": true
    }
  },
  "behavior": {
    "training_style": "explicit-loop",
    "parameterization": "dataclass+cli",
    "model_localized": true,
    "training_lifecycle_visible": true
  },
  "modification_points": {
    "data": ["dataset.py"],
    "model": ["modeling/model.py"],
    "loss": ["train.py"],
    "optimization": ["config.py", "train.py"]
  }
}
```

Valid roles are descriptive rather than restrictive: `configuration`,
`dataset`, `processor`, `template`, `collator`, `model-config`,
`model-implementation`, `model-loader`, `adapter`, `tuner`, `training`,
`evaluation`, `inference`, `distributed-runtime`, `checkpoint`, or another
clear project-specific responsibility.

At least one training entrypoint is required for a training extraction. Other
entrypoints depend on scope.

## Provenance schema

```json
{
  "schema_version": "2.0",
  "target": "workflow",
  "source_repository": {
    "path_or_url": "source",
    "commit": "hash",
    "license": "SPDX"
  },
  "generated_files": {
    "modeling/model.py": {
      "role": "model-implementation",
      "origin": "adapted-source",
      "sources": [{
        "path": "src/model.py",
        "symbols": ["Model", "Block"],
        "lines": "10-300",
        "evidence": "source-verified"
      }],
      "adaptations": ["Localized imports"],
      "new_glue": [],
      "verification": ["compiled", "source-output-equivalent"]
    }
  },
  "unverified": [],
  "notes": []
}
```

`origin` should be one of:

- `copied-source`;
- `adapted-source`;
- `new-glue`;
- `mixed`.

Every required manifest module must have a provenance entry. Additional
generated implementation files should also be listed.

## Source-localization decision

Copy source locally when any of these apply:

- users are likely to modify it;
- it owns architecture, forward, fusion, labels, loss, or trainable selection;
- source patches or monkey-patching change external library behavior;
- dependency-version drift could change the selected behavior;
- understanding requires reading through an external black box.

Retain an external dependency when it provides stable generic runtime and local
copying would add noise or create an inaccurate fork.

## Equivalence boundary

Preserve anything that can change observable behavior:

- sample selection, splits, filtering, weights, transforms, processor/template,
  tokenization, padding, collator fields;
- model architecture, initialization, pretrained loading, patches, feature
  fusion, forward branches, trainable/frozen parameters;
- objective reduction, shifting, masks, auxiliary losses, regularization;
- optimizer groups, scheduler timing, accumulation, clipping, AMP, EMA;
- distributed sampler/runtime, checkpoint contents/resume, best selection;
- evaluation mode, decoding, postprocessing, metric aggregation.

Infrastructure can be simplified only when semantics remain equivalent and the
adaptation is recorded.

## README contract

Document:

1. exact selected target and exclusions;
2. generated architecture and responsibility of each module;
3. install, data preparation, train/evaluate/infer commands;
4. parameters and override mechanism;
5. source correspondence and adaptations;
6. verification and unresolved boundaries;
7. **Where to modify**: data, model/forward, loss, trainable policy, optimizer,
   metrics, and checkpoint behavior.

## Licensing

Inspect source licensing before copying. Preserve copyright, license, NOTICE,
and modified-file notices as required. If terms prevent copying, stop or use a
clean-room implementation and disclose it.
