---
name: train-it-yourself
description: Extract a user-selected machine-learning workflow from an existing repository into a readable, source-faithful, independently runnable, dynamically structured project that the researcher can personally inspect, modify, train, and test. Use when asked to reproduce, isolate, simplify, study, understand, or modify an ML experiment, training pipeline, evaluation path, model implementation, data pipeline, or research codebase while preserving exact source provenance and exposing loss, trainable parameters, update order, checkpoints, and innovation points.
---

# Train It Yourself

Convert a repository target into a readable, editable, independently runnable
source project. Design the output architecture from the target's real behavior;
never force a fixed file list.

Use agents to remove accidental repository complexity, not to remove the
researcher from the experiment. The final output must let a human answer:

- What data enters the model?
- Which code defines the architecture and forward path?
- Which tokens, labels, or outputs are supervised?
- Which parameters receive gradients?
- In what order do backward, optimizer, scheduler, and checkpoint operations run?
- Exactly where should an innovation be implemented?

## Definition of success

Produce the smallest project that is simultaneously:

- **source-faithful**: copy and adapt the selected implementation instead of
  writing a merely similar demo;
- **behavior-complete**: preserve the full selected data → model → loss →
  update → checkpoint → evaluation path;
- **decoupled**: assign coherent responsibilities to independently readable
  modules;
- **parameter-friendly**: expose experiment choices through a clear config
  layer and direct commands;
- **innovation-ready**: keep likely modification points local, visible, and
  easy to execute;
- **independent**: require neither the source checkout nor its internal package.

File count and names are outputs of the analysis. Examples:

```text
# Small full-parameter classifier
config.py  dataset.py  model.py  train.py  evaluate.py

# Multimodal framework extraction
config.py  dataset.py  processor.py  template.py  collator.py
modeling/  model_loader.py  train.py  inference.py

# Project with a real adapter path
...  adapters/custom_adapter.py  train_adapter.py  train_sft.py
```

Do not create LoRA, adapter, processor, template, or distributed modules unless
the selected source path needs them.

## Workflow

### 1. Freeze the target

Resolve the user's request into:

- exact command, experiment, config, checkpoint, task, and source commit;
- required inputs/outputs and train/eval/inference paths;
- selected variants and explicitly excluded alternatives;
- intended modification surface when the user names an innovation goal.

Documentation locates candidates. Current executable code and composed
configuration define the selected behavior. Validate README commands against
the real parser and record discrepancies.

### 2. Recover the complete behavior graph

Trace backward and forward from the selected entrypoint:

```text
launch/config
→ source data and preprocessing
→ processor/template/collator
→ model construction and local patches
→ forward and feature fusion
→ labels and loss
→ trainable-parameter selection
→ optimizer/scheduler/update order
→ distributed/precision runtime
→ checkpoint save/resume
→ evaluation/inference/postprocessing
```

Compose Hydra/default lists, registries, factories, environment variables,
partial constructors, callbacks, hooks, and command overrides before deciding
what executes.

Build two explicit maps:

1. **Behavior ownership**
   - repository-owned implementation to copy;
   - configuration-owned selection to resolve;
   - framework-owned runtime to retain or expose;
   - external asset/dependency behavior.
2. **Modification surface**
   - where to change data semantics;
   - where to change model structure/forward;
   - where to insert an adapter or new branch;
   - where to change loss or trainable parameters;
   - where to change optimization and evaluation.

Graphs, language servers, and repository-understanding tools are candidate
finders only. Confirm claims in source.

### 3. Compute the source closure

Classify every dependency:

- **copy**: source-owned implementation required for behavior or likely
  modification;
- **adapt**: copied code needing local imports, direct construction, or removal
  of unrelated variants;
- **retain externally**: stable library runtime whose local reimplementation
  would be less faithful;
- **new glue**: minimal project-local wiring;
- **exclude**: unrelated variants and non-semantic infrastructure.

Default to copying relevant source implementations. In particular, localize
model code when the selected behavior or likely innovation touches architecture,
forward, feature fusion, custom loss, or model patches. A `from_pretrained()`
wrapper is insufficient when important behavior remains hidden upstream.

Do not copy an entire framework indiscriminately. Copy the semantic closure:
required classes, helper functions, outputs/config definitions, and local
patches. Preserve upstream library dependencies for generic tensor kernels and
stable runtime services.

Read [references/extraction-contract.md](references/extraction-contract.md).
For ML work also read [references/ml-trace-guide.md](references/ml-trace-guide.md).

### 4. Design the reproduction architecture

Choose modules by responsibility, not by an imposed template. Create
`reproduction_manifest.json` before implementation:

```json
{
  "schema_version": "2.0",
  "target": "selected workflow",
  "entrypoints": {
    "train": "train.py",
    "evaluate": "evaluate.py",
    "infer": "inference.py"
  },
  "modules": {
    "config.py": {"role": "configuration", "required": true},
    "dataset.py": {"role": "dataset", "required": true},
    "modeling/model.py": {"role": "model-implementation", "required": true},
    "train.py": {"role": "training", "required": true}
  },
  "behavior": {
    "training_style": "explicit-loop",
    "parameterization": "dataclass+cli",
    "model_localized": true
  }
}
```

Good boundaries commonly include:

- configuration;
- dataset/schema validation;
- processor/media transforms;
- template/sample encoding;
- collator/batch contract;
- model configuration and implementation;
- model loading/checkpoint conversion;
- adapters/tuners only when present;
- training;
- evaluation/inference;
- distributed/runtime helpers only when behaviorally relevant.

Keep tightly coupled code together. Split large model implementations into a
package when that materially improves navigation.

Initialize from a custom manifest:

```powershell
python <skill-dir>/scripts/scaffold.py <output-dir> `
  --target "<target>" `
  --modules "config.py:configuration,dataset.py:dataset,model.py:model-implementation,train.py:training,evaluate.py:evaluation"
```

The default scaffold is only a convenience for simple projects. Replace the
manifest whenever source analysis demands another structure.

### 5. Expose parameters cleanly

Put user-editable experiment parameters in one obvious layer:

- typed dataclass(es), YAML/TOML, or a small config module;
- CLI/config-file overrides;
- paths, precision, batch size, accumulation, learning rate, epochs, seeds,
  freeze policy, and checkpoint settings;
- model/data-specific knobs used by the source.

Avoid scattered magic constants. Defaults must match the selected source recipe.
Do not expose nonexistent choices or introduce LoRA merely because it is common.

### 6. Localize implementation faithfully

For each generated module:

1. copy the relevant source implementation;
2. preserve names and control flow where practical;
3. rewrite imports to local modules;
4. resolve registry/config indirection into direct choices;
5. remove unrelated variants;
6. add only necessary glue;
7. record every semantic adaptation.

The training entrypoint must make the complete lifecycle readable. A reader
should be able to locate:

- seed/device/distributed setup;
- model/data construction;
- trainable parameter policy;
- optimizer and scheduler;
- forward and exact loss ownership;
- accumulation, AMP, clipping, backward, and update order;
- logging/evaluation cadence;
- checkpoint contents, resume, and final save.

If a framework owns these operations, expose their exact local configuration
and callbacks. Prefer an explicit loop when the framework would otherwise hide
the selected implementation and a faithful loop can be reproduced.

### 7. Preserve provenance

Every generated implementation file must start with:

```python
"""
PROVENANCE
Source commit: <hash>
Derived from:
- path/source.py::Symbol (lines 10-80)
Adaptations:
- Replaced registry lookup with direct construction.
New glue:
- Added typed config binding.
Verification: source-verified | runtime-verified | partially-verified
"""
```

Maintain both:

- `reproduction_manifest.json`: architecture, roles, and entrypoints;
- `provenance.json`: source mapping, copy/adaptation status, verification, and
  unresolved boundaries.

Distinguish copied source, adapted source, and newly authored glue.

### 8. Verify progressively

Run:

```powershell
python <skill-dir>/scripts/validate_output.py <output-dir> --source-root <source>
```

Then perform the strongest feasible checks:

1. manifest/files/provenance consistency;
2. compile and import from outside the source checkout;
3. config override round trip;
4. dataset validation and one sample;
5. processor/template/collator batch contract;
6. source-versus-local model output equivalence where feasible;
7. real forward and exact loss;
8. one optimizer step, scheduler timing, and trainable-parameter audit;
9. checkpoint save/resume and evaluation/inference;
10. distributed or framework integration when required.

Use tiny configs or synthetic assets only to exercise the same implementation,
not to substitute a different algorithm. State hardware, weights, credentials,
or media boundaries precisely.

### 9. Audit for innovation readiness

Confirm:

- no source-repository imports remain;
- no important implementation is hidden behind an unjustified wrapper;
- module boundaries follow actual responsibilities;
- model/forward/loss code is local when it is a modification surface;
- the training lifecycle is readable end to end;
- parameters are centralized and overrideable;
- optional techniques appear only when selected by the source;
- checkpoint and evaluation contracts close;
- copied license/NOTICE requirements are satisfied;
- README includes a concise “Where to modify” map.

## Non-negotiable rules

- Do not optimize for the fewest files; optimize for the smallest complete and
  editable source project.
- Do not replace copied source with a plausible rewrite unless licensing or
  unavailable code requires it; disclose that boundary.
- Do not force LoRA, adapters, Trainer, Lightning, or any other pattern.
- Do not call metadata-only dataset access a complete dataset pipeline.
- Do not depend on the source checkout at runtime.
- Never claim equivalence beyond performed verification.
