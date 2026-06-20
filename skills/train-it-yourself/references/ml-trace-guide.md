# ML trace guide

Use this checklist to avoid extracting only the obvious classes while missing experiment semantics.

## Entrypoint and configuration

- run command, CLI parser, config composition, environment variables;
- actually enabled constructors/defaults, ignoring commented alternatives;
- seed, determinism, device, distributed rank, precision;
- defaults overridden by experiment-specific files.

## Data

- download/location, split construction, filtering, caching;
- train/eval transform differences;
- tokenizer/processor configuration;
- sampler, shuffle, drop-last, workers, batch size;
- collator output keys, shapes, dtypes, masks, labels.
- external media archives, hub-specific preprocessors, remote code, and whether
  dataset metadata alone is sufficient to execute samples.

## Model

- constructor path and registry resolution;
- pretrained checkpoint and configuration;
- custom heads, adapters, freezing, initialization;
- forward signature, outputs, hidden state selection.
- decide whether architecture/forward must be localized for reading and
  innovation; do not leave a modification surface behind `AutoModel`.

## Training

- loss location: model, trainer override, or loop;
- optimizer parameter groups and weight decay exclusions;
- scheduler total steps and step timing;
- accumulation, clipping, AMP/scaler, EMA;
- checkpoint save/resume and best-model criterion.
- whether a framework call hides the lifecycle the user needs to inspect;
  expose or faithfully reproduce seed → update → checkpoint order.

## Dynamic module allocation

Choose files after tracing behavior:

- simple full training: config/data/model/train/evaluate;
- processor-backed text: tokenizer/preprocess/collator may deserve separate
  modules;
- multimodal: processor/template/collator/model-loader/model implementation;
- multi-stage research: separate stage entrypoints and checkpoint contracts;
- adapters/LoRA: only when actually present;
- large localized models: use a `modeling/` package instead of one giant file
  when it improves modification and source mapping.

## Evaluation

- checkpoint selection and key conversion;
- eval preprocessing and inference mode;
- decoding, thresholding, postprocessing;
- per-batch versus global metric aggregation;
- output artifacts and expected values.

## Framework traps

- Hugging Face: `Trainer.compute_loss`, `remove_unused_columns`, data collators, label shifting.
- Lightning: hooks and callbacks may own optimizer, logging, checkpoint, and distributed behavior.
- Hydra: defaults lists and interpolation can make the visible config incomplete.
- Registries/factories: selected symbol often comes from a string in config.
- Dynamic Python: decorators, monkey patches, `getattr`, and `**batch` obscure call graphs.

## Framework ownership

Before extraction, write down who owns each behavior. Examples:

- Hydra owns composition and construction, not training semantics.
- LightningModule may own loss and optimizer configuration; Trainer owns hook
  order, backward, scheduler stepping, callbacks, and checkpoint restore.
- Hugging Face model classes usually compute task loss when `labels` are
  present; Trainer owns batching integration, optimizer/scheduler, backward,
  checkpointing, and evaluation orchestration.

Do not replace owned behavior with a hand-written loop unless equivalence can
be demonstrated.
