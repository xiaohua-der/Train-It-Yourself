# Train It Yourself

> Let agents untangle the repository. You understand and run the experiment.

Modern research repositories are often difficult to read: configuration is
composed indirectly, registries hide constructors, frameworks hide update
order, and important behavior is spread across dataset, model, trainer, loss,
and checkpoint code.

Train It Yourself is a Codex skill that extracts one selected ML workflow into
a smaller, source-faithful project. The generated project is designed for a
researcher to read, modify, train, and test personally.

The agent handles structural work:

- trace the executable data → model → loss → update → checkpoint path;
- copy and adapt the relevant source closure;
- remove unrelated framework variants and registry indirection;
- expose parameters and modification points;
- record exact provenance and verification boundaries.

The researcher remains in control:

- inspect the actual loss and labels;
- see which parameters are trainable;
- modify the model or data path in local files;
- run training and evaluation directly;
- audit every agent adaptation against its source.

## Status

`v0.1 experimental`. The workflow has been tested on small repositories,
framework-based training projects, and a two-stage multimodal
Emotion-LLaMA-v2 extraction. It does not promise automatic behavioral
equivalence for every repository. Verification claims are limited to checks
that were actually performed.

## Repository layout

```text
skills/train-it-yourself/       Codex skill
  SKILL.md
  agents/openai.yaml
  references/
  scripts/
examples/
  emotion-llama-v2-mer/         Lightweight architecture/provenance case study
.github/workflows/test.yml      Skill validation on pull requests
```

## Install

PowerShell:

```powershell
.\install.ps1
```

Bash:

```bash
./install.sh
```

The scripts copy `skills/train-it-yourself` into
`$CODEX_HOME/skills/train-it-yourself` or `~/.codex/skills/train-it-yourself`.

You may also copy that directory manually.

## Use

Invoke the skill explicitly:

```text
Use $train-it-yourself to extract the complete Qwen2.5-Omni training workflow
from this repository. Keep the model, processor, loss, training lifecycle,
checkpointing, and inference path readable and independently runnable.
```

The output architecture is dynamic. A small classifier may produce five files;
a multimodal project may require dataset, processor, template, collator,
modeling package, model loader, multiple training stages, and inference.

## Output contract

Every reproduction contains:

- `reproduction_manifest.json`: selected scope, modules, entrypoints, behavior,
  and modification points;
- `provenance.json`: source symbols, adaptations, new glue, verification, and
  unresolved boundaries;
- provenance headers in generated implementation files;
- centralized configuration;
- a readable training lifecycle;
- commands and a “Where to modify” map.

See the [Emotion-LLaMA-v2 case study](examples/emotion-llama-v2-mer/CASE_STUDY.md).

## Principles

1. Source-faithful before elegant.
2. Readable before maximally automated.
3. Dynamic structure before fixed templates.
4. Explicit loss and update ownership.
5. No hidden source-checkout dependency.
6. No equivalence claims beyond verification.
7. Respect source code, model, and dataset licenses.

## Development

```powershell
python skills\train-it-yourself\scripts\test_scripts.py
python C:\path\to\skill-creator\scripts\quick_validate.py skills\train-it-yourself
```

See [CONTRIBUTING.md](CONTRIBUTING.md) before submitting changes.

## License

The skill and repository-authored tooling are licensed under the MIT License.
Generated reproductions retain and must comply with their source licenses.
