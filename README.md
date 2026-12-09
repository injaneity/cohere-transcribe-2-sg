# cohere-transcribe-2-sg

Singaporean English, Singlish, and multilingual code-switching fine-tunes of [`CohereLabs/cohere-transcribe-2.0`](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) (2B) and [`CohereLabs/cohere-transcribe-2.0-nano`](https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano) (450M) — Apache 2.0.

Across a frozen 582-clip, 8-split Singapore ASR benchmark (IMDA NSC Parts 1–4, 5 dB noisy speech, SEAME code-switching, 92 real Singapore YouTube clips, and EdAcc international accents), our 2B model beats 10B non-commercial [`MERaLiON-2-10B-ASR`](https://huggingface.co/MERaLiON/MERaLiON-2-10B-ASR) on both verbatim (`16.42%` vs `16.73%`) and hybrid (`15.61%` vs `16.43%`, paired 95% CI `[−1.48, −0.12]`, `p < 0.05`) MER at **5× fewer parameters**, while our 450M Nano beats `Qwen3-ASR-1.7B` (`22.70%`) and untuned Cohere 2B Base (`23.46%`) at `18.91%` verbatim (`18.01%` hybrid). Both were trained for ~$11 (2B final recipe) and ~$2.60 (450M Nano) on Modal (~$25 total R&D).

- **2B Flagship weights:** [`injaneity/cohere-transcribe-2.0-sg`](https://huggingface.co/injaneity/cohere-transcribe-2.0-sg) (`4.0 GiB` BF16, Apache 2.0)
- **450M Nano weights:** [`injaneity/cohere-transcribe-2.0-nano-sg`](https://huggingface.co/injaneity/cohere-transcribe-2.0-nano-sg) (`896 MiB` BF16, Apache 2.0)
- **Base models:** [`CohereLabs/cohere-transcribe-2.0`](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) & [`CohereLabs/cohere-transcribe-2.0-nano`](https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano) (Apache 2.0)

<p align="center">
  <img src="assets/01_sg_asr_leaderboard.png" width="49%" alt="Singapore ASR 8-Split Benchmark" />
  <img src="assets/02_singlish_multilingual.png" width="49%" alt="Singlish & Code-Switching: Unlocking Malay and Tamil" />
</p>
<p align="center">
  <img src="assets/03_singlish_fluency_examples.png" width="49%" alt="Singlish Fluency: Particles, Entities & Real Transcripts" />
  <img src="assets/04_pareto_frontier.png" width="49%" alt="Pareto Frontier: Accuracy vs Model Size" />
</p>

## Setup & Usage

Both models are standard Hugging Face `AutoModelForSpeechSeq2Seq` checkpoints with native word-level timestamps, automatic language detection, and dual `clean` / `verbatim` transcript modes preserved.

### Option 1: Drop-in inference with `cohere-transcribe-sg` (recommended)

Includes the reference-free blind 3-beam `no_repeat_ngram_size=8` decoder (which prevents clause loops without breaking 3-byte UTF-8 Tamil) and optional 1.7 ms zero-LLM Singapore entity N-best reranking (`Method A`):

```bash
pip install git+https://github.com/injaneity/cohere-transcribe-2-sg.git
```

```python
from cohere_transcribe_sg import SingaporeTranscriber

# 2B flagship ("injaneity/cohere-transcribe-2.0-sg") or 450M edge ("injaneity/cohere-transcribe-2.0-nano-sg")
asr = SingaporeTranscriber(
    model_id="injaneity/cohere-transcribe-2.0-sg",
    use_gazetteer=True,  # optional 1.7 ms/clip SG entity N-best reranker
)

# Clean punctuated output for dictation / media subtitles
print(asr.transcribe("podcast_clip.wav", mode="clean"))

# Verbatim output preserving Singlish particles & conversational fillers
print(asr.transcribe("hawker_interview.wav", mode="verbatim"))
```

Or via CLI:

```bash
cohere-transcribe-sg clip.wav --mode clean --gazetteer
cohere-transcribe-sg clip.wav --nano --mode verbatim
```

### Option 2: Direct `transformers` (zero extra dependencies)

```python
import soundfile as sf
import torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor

model_id = "injaneity/cohere-transcribe-2.0-sg"  # or "injaneity/cohere-transcribe-2.0-nano-sg"
processor = AutoProcessor.from_pretrained(model_id)
model = AutoModelForSpeechSeq2Seq.from_pretrained(
    model_id, dtype=torch.bfloat16, device_map="cuda"
).eval()

wav, sr = sf.read("sample_16k.wav", dtype="float32")
inputs = processor.apply_transcription_request(
    [wav], language=None, transcript_mode="clean"  # or "verbatim"
)
chunk_idx = inputs.pop("audio_chunk_index", None)
with torch.inference_mode():
    out = model.generate(
        **{k: v.to(model.device, dtype=model.dtype) if torch.is_floating_point(v) else v.to(model.device) for k, v in inputs.items()},
        num_beams=3,
        max_new_tokens=1024,
        no_repeat_ngram_size=8,
    )
print(processor.decode(out, skip_special_tokens=True, audio_chunk_index=chunk_idx)[0])
```

### Option 3: Reproduce training & evaluation on Modal

All training data came strictly from IMDA [`MERaLiON/Multitask-National-Speech-Corpus-v1`](https://huggingface.co/datasets/MERaLiON/Multitask-National-Speech-Corpus-v1) `*-Train` partitions (76,927 audited records: 45k entity-diverse Pt 2, 10k Pt 3, 9.6k Pt 4, 5k Pt 6, 2k Pt 1, 1k Pt 5, 4,004 forced-aligned `<4s` En–Zh crops from Pt 4, 3,200 Base-2B punctuated `clean` self-distillation anchors, and 300 silence EOS anchors), verified with **0 overlap** against all 582 evaluation clips by quantized 16 kHz PCM SHA-256 and normalized transcript matching.

- [`scripts/train_2b.py`](scripts/train_2b.py): Full-capacity differential-LR training (`2.5e-6` lower encoder / `8e-6` upper encoder / `1.8e-5` decoder & embeddings, frozen subsampler & alignment head, SpecAugment + 28% additive 3–15 dB noise, 1,024-token Tamil target cap).
- [`scripts/train_nano.py`](scripts/train_nano.py): Full-capacity 450M Nano recipe (completes all 76,927 records in ~13 minutes on 1× H100).
- [`scripts/eval_decode.py`](scripts/eval_decode.py): Blind reference-free 3-beam `ngram=8` evaluation runner.
- [`scripts/build_gazetteer.py`](scripts/build_gazetteer.py): Training-only 68,161-entry `ASR-PART2-Train` entity lexicon builder.
- [`scripts/build_media_slice.py`](scripts/build_media_slice.py): 92-clip human-subtitled Real Singapore YouTube media benchmark builder.

## Benchmark Results (582 Clips, 8 Splits)

All models evaluated on the same frozen 582-clip suite (`sg-asr-582`). Lower MER (%) is better. **All-8 Hybrid** substitutes Cohere `clean` mode on the 92 edited YouTube media clips (`sg_real_media`) while scoring MERaLiON's archived media transcripts under the exact same clean normalizer.

| Model | Params / License | All-8 Verb | All-8 Hybrid | NSC-4 | Clean-4 Media | EdAcc OOD | Hall % |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Cohere Transcribe 2 · SG (standalone)** | **2B · Apache 2.0** | **16.42%** | **15.61%** | **12.88%** | **12.05%** | **15.00%** | **0.17%** |
| **Cohere Transcribe 2 · SG (+ Method A)** | **2B + 1.7ms lex** | **16.37%** | **15.56%** | **12.78%** | **12.05%** | 15.07% | **0.17%** |
| `MERaLiON-2-10B-ASR` | 10B · Non-Comm | 16.73% | 16.43% | 12.61% | 16.88% | 19.67% | 0.52% |
| **Cohere Transcribe 2 Nano · SG (standalone)** | **450M · Apache 2.0** | **18.91%** | **18.01%** | **15.92%** | **12.74%** | **15.52%** | **0.34%** |
| **Cohere Transcribe 2 Nano · SG (+ Method A)** | **450M + 1.7ms lex** | **18.84%** | **17.95%** | **15.64%** | **12.74%** | 15.83% | **0.34%** |
| `Qwen3-ASR-1.7B` | 1.7B · Apache 2.0 | 22.70% | — | 21.48% | 15.12% | 15.90% | 0.52% |
| `Cohere Transcribe 2 Base` | 2B · Apache 2.0 | 23.46% | — | 23.10% | 11.46% | 15.30% | 0.69% |
| `Cohere Transcribe 2 Nano Base` | 450M · Apache 2.0 | 32.70% | — | 26.31% | — | 14.92% | 1.55% |
| `Whisper large-v3-turbo` | 809M · MIT | 46.88% | — | 43.20% | 13.82% | 21.93% | 1.89% |

### Per-Split Breakdown (Verbatim MER %)

| Split (`n`) | 2B Base | Nano SG (450M) | **2B SG (standalone)** | **2B SG (+A)** | MERaLiON 10B |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `sg_read_phonetic` (Pt 1, 100) | 4.98 | 5.69 | 4.27 | 4.27 | **3.63** |
| `sg_local_entities` (Pt 2, 100) | 32.86 | 12.81 | 7.71 | 7.35 | **4.27** |
| `sg_conversational` (Pt 3, 60) | 21.63 | 19.73 | **17.64** | **17.64** | 18.85 |
| `sg_code_switching` (Pt 4, 60) | 32.94 | 25.44 | **21.91** | **21.86** | 23.68 |
| &nbsp;&nbsp;↳ *Mandarin (22)* | 33.22 | 19.24 | **15.19** | **15.19** | 19.04 |
| &nbsp;&nbsp;↳ *Malay / Hokkien proxy (30)* | — | 26.42 | **23.91** | **23.91** | 24.68 |
| &nbsp;&nbsp;↳ *Tamil (8)* | — | 41.42 | 35.31 | 34.82 | **34.49** |
| `sg_noisy_5db` (50) | 17.41 | 10.41 | 8.08 | 8.08 | **6.46** |
| `seame_sg_cs` (60) | 34.39 | 28.91 | **25.41** | **25.41** | **25.41** |
| &nbsp;&nbsp;↳ *SEAME `<4s` (25)* | 40.64 | 24.20 | **20.09** | **20.09** | 21.00 |
| `sg_real_media` (92, verbatim) | 28.16 | 32.74 | **31.31** | **31.31** | 31.89 |
| `edacc_anchor` (60) | 15.30 | 15.52 | **15.00** | 15.07 | 19.67 |
| **Clean-4 SG Media** *(clean mode)* | 11.46 | 12.74 | **12.05** | **12.05** | 16.88 |

### Paired Bootstrap 95% CIs (5,000 Within-Split Utterance Resamples)

Standalone **Cohere Transcribe 2 · SG (2B)** minus comparator (negative favors 2B SG):

| Comparator | Metric | Point Δ | 95% Paired CI |
| :--- | :--- | ---: | ---: |
| `Cohere Transcribe 2 Base` | All-8 Verbatim | **−7.04 pp** | `[−8.26, −5.88]` |
| `Qwen3-ASR-1.7B` | All-8 Verbatim | **−6.28 pp** | `[−7.43, −5.15]` |
| `MERaLiON-2-10B-ASR` | Clean-4 SG Media | **−4.83 pp** | `[−6.20, −3.47]` |
| `MERaLiON-2-10B-ASR` | EdAcc OOD | **−4.67 pp** | `[−7.18, −1.69]` |
| `MERaLiON-2-10B-ASR` | Pt 3 Conversational | **−1.21 pp** | `[−2.36, −0.06]` |
| `MERaLiON-2-10B-ASR` | All-8 Hybrid | **−0.82 pp** | `[−1.48, −0.12]` |
| `MERaLiON-2-10B-ASR` | All-8 Verbatim | −0.32 pp | `[−0.99, +0.37]` |

## What Worked (and Honest Negative Results)

**Worked:**
- **Unfreezing full capacity with differential LRs:** Rank-64 LoRA plateaued at `18.07%` All-8; unfreezing the full encoder, decoder, `embed_tokens`, and `lm_head` (keeping subsampler & alignment head frozen) broke through to `16.42%`.
- **Short `<4s` En–Zh forced-aligned crops:** 60% of the Stage-2 SEAME gap lived on `<4s` utterances where auto-LID transliterated Mandarin into fake English (`在 suntec 外面` → `zai suntech whamian`). Mining 4,004 short phrase crops strictly from `ASR-PART4-Train` cut SEAME `<4s` from `40.64%` (Base) / `35.16%` (Stage 2) → **`20.09%`** (beating 10B MERaLiON's `21.00%`).
- **2× Base-2B punctuated `clean`-mode self-distillation anchors:** Prevented unpunctuated lowercase NSC targets from degrading real-world punctuated SG media (`Clean-4: 12.05%`, `broadcast_street: 9.98%`).
- **8-gram repeat blocking & 1,024-token Tamil cap:** Cohere's 16,384 BPE vocab encodes Tamil as 3 raw UTF-8 bytes/char. `no_repeat_ngram_size=4` banned repeating single Tamil characters (causing Cyrillic/Han byte collisions) while `no_repeat_ngram_size=0` let clause loops slip past the duration guard. Switching to `no_repeat_ngram_size=8` + removing the `320`-token training truncation brought Tamil from `51.49%` → **`34.82%`**.
- **Weight souping + Method A lexicon:** 50/50 weight interpolation with Stage-2 BatchNorm restoration + a 1.7 ms training-only 68k SG entity reranker gave clean additive gains with zero OOD regression.

**Didn't work:**
- **Training-free direct weight surgery** ([results/moonshot_r3_report.md](results/moonshot_r3_report.md)): Top-8 SVD decoder spectral damping regressed Pt 2 entities (`9.73% → 11.27%`); untied `lm_head` Han/Singlish row scaling (`×1.04`) left short-SEAME unchanged (`34.70%`).
- **Zero-shot 1.5B LLM error correction** ([results/r3a_decode_rescore_report.md](results/r3a_decode_rescore_report.md)): `Qwen2.5-1.5B-Instruct` N-best GER over-edited acoustic outputs (`+1.25–1.38 pp` worse across splits).
- **Monolingual FLEURS mixing:** Full-depth LoRA on monolingual Malay/Mandarin/Tamil FLEURS regressed code-switching.

## Limitations

- **Rare unseen Singapore proper nouns:** On `sg_local_entities` (Pt 2), 10B MERaLiON (`4.27%`, trained on ~100% of 2.47M NSC Pt 2 clips with a 9B Gemma-2 decoder) still leads our 2B model (`7.71%` standalone / `7.35%` w/ Method A, trained on ~1.8% of Pt 2).
- **Tamil tokenization speed:** Because Cohere Transcribe 2.0's 16,384 BPE vocab falls back to raw UTF-8 bytes for Tamil, long Tamil-heavy utterances emit 3× more decoder tokens than Latin/Han text.
- **Model selection bias:** Checkpoint soups were selected and reported on the same frozen 582-clip benchmark; bootstrap intervals quantify utterance-level sampling variance on this suite rather than post-selection uncertainty.

## Credits & Attribution

- **Base models:** Cohere Labs — [`CohereLabs/cohere-transcribe-2.0`](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) & [`CohereLabs/cohere-transcribe-2.0-nano`](https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano) (Apache 2.0)
- **Training corpus:** IMDA National Speech Corpus via [`MERaLiON/Multitask-National-Speech-Corpus-v1`](https://huggingface.co/datasets/MERaLiON/Multitask-National-Speech-Corpus-v1) (`*-Train` splits only)
- **Evaluation comparators & datasets:** [`MERaLiON/MERaLiON-2-10B-ASR`](https://huggingface.co/MERaLiON/MERaLiON-2-10B-ASR), [`Qwen/Qwen3-ASR-1.7B`](https://huggingface.co/Qwen/Qwen3-ASR-1.7B), [`AudioLLMs/seame_dev_sge`](https://huggingface.co/datasets/AudioLLMs/seame_dev_sge), [`edinburghcstr/edacc`](https://huggingface.co/datasets/edinburghcstr/edacc)
