# Emotion-LLaMA-v2 MER training reproduction

This project extracts the source-faithful two-stage MER2023 training spine from
Emotion-LLaMA-v2 at commit `5f0a408b193e9b94f1cc53470de707de125fea40`.
It runs without importing the source checkout.

## Selected target

Included: MER2023 pretraining, MER2023_ft reasoning/thinking finetuning,
peak-frame EVA encoding, pre-extracted EVA video and Whisper audio features,
Conv-Attention fusion, Llama-2 LoRA training, causal-LM loss, DDP, AMP,
accumulation, warmup-cosine scheduling, save, and resume.

Excluded: the general COCO/VQA mixture, Gradio demo, raw feature extraction,
and benchmark-specific score scripts. Those are adjacent workflows rather than
requirements of the selected MER training spine.

## Architecture

- `config.py`: all user-editable model, data, optimization, and checkpoint parameters.
- `data/mer_pretrain.py`: source MER pretraining tasks (`emotion`, audio-only, image-only).
- `data/mer_finetune.py`: source finetuning tasks (`emotion`, `reason`, `think`).
- `data/processors.py`: BLIP image normalization and answer text cleanup.
- `data/loading.py`: direct stage selection and distributed DataLoader behavior.
- `modeling/eva_vit.py`: complete local EVA-ViT-G implementation.
- `modeling/base.py`: EVA/Llama loading, freezing, and LoRA policy.
- `modeling/multimodal_base.py`: prompt wrapping, target masks, forward loss, generation.
- `modeling/conv_attention.py`: complete Conv-Attention fusion implementation.
- `modeling/emotion_llama_v2.py`: exact audio/image/video projection and fusion order.
- `modeling/modeling_llama.py`: source reduction-aware shifted cross-entropy.
- `optimization.py`: source AdamW grouping and warmup-cosine schedule.
- `train.py`: readable seed → data → model → loss → backward → update → checkpoint lifecycle.
- `checkpointing.py`: initialization, trainable-only save, and resume.
- `inference.py`: checkpoint inference using the same precomputed feature contract.

## Data contract

`video_root` contains `<video_id>.mp4`. Its sibling `features` directory contains:

```text
features/
  whisper-large-v3/<video_id>.npy   # [1, 64, 1280]
  EVA-ViT-G/<video_id>.npy          # [1, 64, 1408]
```

The annotation CSV follows the source MER2023 or MER2023_ft columns. The source
also expects `<annotation_stem>_peak.json` with a `peak_index` per video.

## Parameters

Create a config once, edit it directly, or override common values on the CLI:

```powershell
python -c "from config import ExperimentConfig; from pathlib import Path; ExperimentConfig().save(Path('pretrain.json'))"
```

Important parameters are `stage`, `llama_model`, `init_checkpoint`,
`video_root`, `annotation_path`, LoRA settings, batch/accumulation settings,
learning rates, iterations per epoch, output path, and resume checkpoint.

## Train

Stage 1:

```powershell
torchrun --nproc-per-node 4 train.py --config pretrain.json
```

Stage 2 uses the stage-1 checkpoint and the finetuning annotation:

```powershell
python -c "from config import ExperimentConfig; from pathlib import Path; c=ExperimentConfig(stage='finetune', init_checkpoint='outputs/pretrain/checkpoint_9.pth', annotation_path='data/MER2024/MER2024_AU_gpt.csv'); c.save(Path('finetune.json'))"
torchrun --nproc-per-node 4 train.py --config finetune.json
```

## Infer

```powershell
python inference.py --config finetune.json --checkpoint outputs/finetune/checkpoint_9.pth --index 0
```

## Where to modify

- Data/task sampling and prompts: `data/mer_pretrain.py`, `data/mer_finetune.py`
- Preprocessing: `data/processors.py`
- Fusion innovation: `modeling/conv_attention.py`
- Modality ordering/projections: `modeling/emotion_llama_v2.py::encode_img`
- Prompt/label masking: `modeling/multimodal_base.py::preparing_embedding` and `forward`
- Exact token loss: `modeling/modeling_llama.py::forward`
- LoRA/freeze policy: `modeling/base.py::init_llm` and `config.py`
- Optimizer/schedule: `optimization.py`
- AMP, accumulation, update order: `train.py::train_one_epoch`
- Checkpoint contents/resume: `checkpointing.py`

## Verification and limitations

The files compile independently of the source checkout and the output contract
is validated. Tensor-level tests were not run because PyTorch is absent from
the current validation interpreter. Full 7B training additionally requires
licensed Llama-2 weights, EVA weights, the Emotion-LLaMA initialization
checkpoint, prepared media/features, and multi-GPU CUDA. See `provenance.json`
for exact boundaries.

The included `LICENSE.md` and `LICENSE_MiniGPT4.md` preserve the source notices.
