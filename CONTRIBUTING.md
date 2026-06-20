# Contributing

Contributions are welcome, especially:

- difficult repository case studies;
- framework-specific tracing rules;
- validation checks that detect hidden behavior loss;
- fixes that improve provenance or licensing accuracy;
- small, runnable CPU examples.

## Development workflow

1. Keep the skill implementation under `skills/train-it-yourself`.
2. Do not add cloned repositories, datasets, checkpoints, or generated model
   artifacts.
3. Preserve dynamic module allocation; do not impose a universal file list.
4. Add or update a regression test for validator and scaffold changes.
5. Run:

   ```bash
   python skills/train-it-yourself/scripts/test_scripts.py
   ```

6. Validate the skill with Codex `skill-creator`'s `quick_validate.py`.

## Case studies

Prefer lightweight evidence:

- target repository and commit;
- selected workflow and exclusions;
- reproduction manifest;
- provenance summary;
- validation results and unresolved boundaries.

Only include copied source when its license permits redistribution and the
example materially requires it. Preserve all required notices.

## Pull requests

Explain:

- which failure mode or repository pattern the change addresses;
- how source faithfulness is protected;
- which tests were added;
- what remains unverified.
