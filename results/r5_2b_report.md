# Round 5A Singapore ASR

4 of 4 planned standalone candidates passed all three preservation gates.

Selection uses lowest standalone All-8 verbatim MER among candidates with Clean-4 below 13.5%, EdAcc at most 15.5%, and hallucinations at most 1.0%.

soup50 had the lowest eligible standalone verbatim MER (16.42%). It scored 12.05% on Clean-4, 15.00% on EdAcc and 0.17% on hallucination rate. Its short SEAME score was 20.09% against the secondary target of 20% or lower.

Promoted soup50 to `/cache/checkpoints/cohere-2.0-r3-best` on `sg-asr-eval-cache`. Independent source and destination reads matched for all 9 files, including both alignment-tokenizer files.

## Standalone

| Metric (%) | Stage 2 | MERaLiON 10B | soup75 | final | soup50 | stage50 | stage65 |
|---|---:|---:|---:|---:|---:|---:|---:|
| All-8 verbatim | 18.07 | 16.73 | 16.65 | 17.00 | 16.42 | 16.43 | 16.47 |
| All-8 hybrid | 17.31 | 16.43 | 16.04 | 16.14 | 15.61 | 15.67 | 15.68 |
| NSC-4 | 14.78 | 12.61 | 13.42 | 13.29 | 12.88 | 13.20 | 13.25 |
| Clean-4 | 13.16 | 16.88 | 13.89 | 12.13 | 12.05 | 12.23 | 12.86 |
| Hall | 0.34 | 0.52 | 0.17 | 0.00 | 0.17 | 0.17 | 0.17 |
| sg_read_phonetic | 4.41 | 3.63 | 4.05 | 4.41 | 4.27 | 4.05 | 3.91 |
| sg_local_entities | 9.73 | 4.27 | 8.30 | 7.95 | 7.71 | 8.30 | 8.07 |
| sg_conversational | 19.84 | 18.85 | 18.26 | 18.10 | 17.64 | 17.95 | 18.67 |
| sg_code_switching | 25.13 | 23.68 | 23.06 | 22.69 | 21.91 | 22.51 | 22.34 |
| sg_noisy_5db | 10.05 | 6.46 | 8.26 | 8.26 | 8.08 | 7.72 | 8.08 |
| seame_sg_cs | 28.84 | 25.41 | 25.68 | 27.33 | 25.41 | 25.21 | 25.35 |
| sg_real_media | 31.93 | 31.89 | 31.54 | 31.99 | 31.31 | 30.95 | 31.83 |
| edacc_anchor | 14.62 | 19.67 | 14.09 | 15.30 | 15.00 | 14.69 | 13.49 |
| <4s | 35.16 | 21.00 | 20.55 | 22.37 | 20.09 | 20.09 | 21.92 |
| 4–10s | 26.51 | 24.78 | 25.22 | 27.16 | 24.78 | 25.00 | 26.08 |
| ≥10s | 28.49 | 26.92 | 27.28 | 28.73 | 27.16 | 26.68 | 25.84 |
| Mandarin | 18.63 | 19.04 | 16.46 | 16.51 | 15.19 | 15.49 | 15.80 |
| Tamil | 40.10 | 34.49 | 36.47 | 36.63 | 35.31 | 35.97 | 34.49 |
| Malay/Hokkien proxy | 26.57 | 24.68 | 24.95 | 24.14 | 23.91 | 24.72 | 24.49 |
| broadcast_street | 12.88 | 14.17 | 12.72 | 11.11 | 9.98 | 11.43 | 11.76 |
| podcast | 19.60 | 26.80 | 21.24 | 18.20 | 17.83 | 17.70 | 18.71 |
| podcast_interview | 15.98 | 20.08 | 15.98 | 14.42 | 15.59 | 15.01 | 16.18 |
| talk_singlish | 4.17 | 6.46 | 5.62 | 4.79 | 4.79 | 4.79 | 4.79 |

## Checkpoint plus Method A

| Metric (%) | Stage 2 | MERaLiON 10B | soup75 + A | final + A | soup50 + A | stage50 + A | stage65 + A |
|---|---:|---:|---:|---:|---:|---:|---:|
| All-8 verbatim | 18.07 | 16.73 | 16.61 | 16.93 | 16.37 | 16.41 | 16.46 |
| All-8 hybrid | 17.31 | 16.43 | 15.99 | 16.06 | 15.56 | 15.66 | 15.67 |
| NSC-4 | 14.78 | 12.61 | 13.33 | 13.13 | 12.78 | 13.16 | 13.22 |
| Clean-4 | 13.16 | 16.88 | 13.89 | 12.13 | 12.05 | 12.23 | 12.86 |
| Hall | 0.34 | 0.52 | 0.17 | 0.00 | 0.17 | 0.17 | 0.17 |
| sg_read_phonetic | 4.41 | 3.63 | 4.05 | 4.55 | 4.27 | 4.05 | 3.91 |
| sg_local_entities | 9.73 | 4.27 | 8.07 | 7.24 | 7.35 | 8.19 | 7.95 |
| sg_conversational | 19.84 | 18.85 | 18.26 | 18.10 | 17.64 | 17.95 | 18.67 |
| sg_code_switching | 25.13 | 23.68 | 22.96 | 22.61 | 21.86 | 22.46 | 22.34 |
| sg_noisy_5db | 10.05 | 6.46 | 8.26 | 8.08 | 8.08 | 7.72 | 8.08 |
| seame_sg_cs | 28.84 | 25.41 | 25.68 | 27.33 | 25.41 | 25.21 | 25.35 |
| sg_real_media | 31.93 | 31.89 | 31.54 | 32.06 | 31.31 | 30.95 | 31.83 |
| edacc_anchor | 14.62 | 19.67 | 14.09 | 15.45 | 15.07 | 14.77 | 13.56 |
| <4s | 35.16 | 21.00 | 20.55 | 22.37 | 20.09 | 20.09 | 21.92 |
| 4–10s | 26.51 | 24.78 | 25.22 | 27.16 | 24.78 | 25.00 | 26.08 |
| ≥10s | 28.49 | 26.92 | 27.28 | 28.73 | 27.16 | 26.68 | 25.84 |
| Mandarin | 18.63 | 19.04 | 16.46 | 16.51 | 15.19 | 15.49 | 15.80 |
| Tamil | 40.10 | 34.49 | 35.64 | 35.97 | 34.82 | 35.48 | 34.49 |
| Malay/Hokkien proxy | 26.57 | 24.68 | 24.95 | 24.14 | 23.91 | 24.72 | 24.49 |
| broadcast_street | 12.88 | 14.17 | 12.72 | 11.11 | 9.98 | 11.43 | 11.76 |
| podcast | 19.60 | 26.80 | 21.24 | 18.20 | 17.83 | 17.70 | 18.71 |
| podcast_interview | 15.98 | 20.08 | 15.98 | 14.42 | 15.59 | 15.01 | 16.18 |
| talk_singlish | 4.17 | 6.46 | 5.62 | 4.79 | 4.79 | 4.79 | 4.79 |

Hybrid substitutes clean-mode MER on all 92 media clips. For MERaLiON the archived hypotheses were scored again with clean normalization. Clean-4 gives equal weight to four genres and excludes vlog. Malay/Hokkien is a script-based proxy.

## Paired differences in percentage points

Within each split, 5,000 paired utterance resamples were used for percentile intervals. Selection on this benchmark is descriptive.

| Candidate | Comparator | Verbatim Δ [95% CI] | Hybrid Δ [95% CI] |
|---|---|---:|---:|
| final | Stage 2 | -1.07 [-1.68, -0.47] | -1.16 [-1.76, -0.56] |
| final | MERaLiON 10B | +0.27 [-0.41, +1.00] | -0.29 [-0.99, +0.44] |
| final | soup75 | +0.35 [-0.21, +0.94] | +0.11 [-0.43, +0.69] |
| final | soup75 + A | +0.39 [-0.16, +0.97] | +0.15 [-0.39, +0.72] |
| final + A | Stage 2 | -1.14 [-1.76, -0.53] | -1.25 [-1.85, -0.63] |
| final + A | MERaLiON 10B | +0.19 [-0.50, +0.92] | -0.37 [-1.06, +0.36] |
| final + A | soup75 | +0.27 [-0.29, +0.86] | +0.02 [-0.53, +0.61] |
| final + A | soup75 + A | +0.31 [-0.24, +0.90] | +0.07 [-0.48, +0.64] |
| soup50 | Stage 2 | -1.65 [-2.20, -1.11] | -1.70 [-2.24, -1.16] |
| soup50 | MERaLiON 10B | -0.32 [-0.99, +0.40] | -0.82 [-1.49, -0.10] |
| soup50 | soup75 | -0.24 [-0.70, +0.26] | -0.43 [-0.88, +0.06] |
| soup50 | soup75 + A | -0.20 [-0.66, +0.30] | -0.39 [-0.84, +0.09] |
| soup50 + A | Stage 2 | -1.69 [-2.24, -1.15] | -1.74 [-2.28, -1.20] |
| soup50 + A | MERaLiON 10B | -0.36 [-1.03, +0.36] | -0.87 [-1.53, -0.14] |
| soup50 + A | soup75 | -0.28 [-0.75, +0.22] | -0.47 [-0.92, +0.02] |
| soup50 + A | soup75 + A | -0.24 [-0.70, +0.26] | -0.43 [-0.88, +0.05] |
| stage50 | Stage 2 | -1.64 [-2.15, -1.13] | -1.64 [-2.14, -1.13] |
| stage50 | MERaLiON 10B | -0.31 [-0.97, +0.39] | -0.76 [-1.43, -0.04] |
| stage50 | soup75 | -0.23 [-0.66, +0.26] | -0.36 [-0.80, +0.12] |
| stage50 | soup75 + A | -0.19 [-0.61, +0.30] | -0.32 [-0.75, +0.16] |
| stage50 + A | Stage 2 | -1.66 [-2.17, -1.14] | -1.65 [-2.15, -1.14] |
| stage50 + A | MERaLiON 10B | -0.32 [-0.97, +0.38] | -0.77 [-1.44, -0.07] |
| stage50 + A | soup75 | -0.24 [-0.68, +0.25] | -0.38 [-0.81, +0.11] |
| stage50 + A | soup75 + A | -0.20 [-0.63, +0.29] | -0.34 [-0.76, +0.15] |
| stage65 | Stage 2 | -1.60 [-2.02, -1.22] | -1.63 [-2.05, -1.24] |
| stage65 | MERaLiON 10B | -0.27 [-0.89, +0.39] | -0.75 [-1.40, -0.09] |
| stage65 | soup75 | -0.19 [-0.50, +0.15] | -0.36 [-0.65, -0.05] |
| stage65 | soup75 + A | -0.15 [-0.45, +0.19] | -0.32 [-0.61, -0.01] |
| stage65 + A | Stage 2 | -1.61 [-2.02, -1.23] | -1.64 [-2.06, -1.24] |
| stage65 + A | MERaLiON 10B | -0.27 [-0.90, +0.39] | -0.76 [-1.40, -0.09] |
| stage65 + A | soup75 | -0.19 [-0.50, +0.14] | -0.36 [-0.65, -0.05] |
| stage65 + A | soup75 + A | -0.15 [-0.46, +0.18] | -0.32 [-0.61, -0.01] |

## Training and decoding

Three beams use an eight-token repeat block and a 1,024-token limit. The blind fallback uses a six-token block, penalty 1.15 and a 768-token limit. Method A uses R3A’s frozen training-only lexicon and unchanged thresholds.

The 582-clip evaluation bundle was excluded using quantized 16 kHz PCM SHA-256 and normalized transcript keys. The seeded replay found 39,609 previously visited rows. R5 included every remaining row, with two presentations per clean anchor in windows throughout the epoch. The 3,003 short-crop presentations comprise 1,003 unseen rows and 2,000 supplemental presentations.

Training used FP32 master weights, bf16 autocast, gradient checkpointing, and AdamW. The encoder learning rates were 2.5e-6 for layers 0–11 and 8e-6 for layers 12–47. Decoder and embedding weights used 1.8e-5. The subsampler and alignment head were frozen. The run used 5% warmup followed by cosine decay to zero, 28% additive pink or white noise at 3–15 dB, and two time and frequency masks with 50% probability. Weights and tokenizer assets were committed at step 600 and the final step.

All three blends restore Stage 2 BatchNorm statistics. The soup50 blend averages R5 and R4 soup75 equally. The stage50 and stage65 blends use 50% and 65% Stage 2, respectively.

The first H100 attempt was stopped for low throughput. Training restarted from soup75 using larger duration buckets and a CPU thread to prepare the next batch. Both attempts are included in billing.

Training reached 948 optimizer steps and 37,318 unseen rows. Exposures by source: {'3': 4567, '4': 4530, '6': 2004, 'clean': 6400, '5': 469, '2': 22677, '1': 318, 'short': 3003, 'silence': 300}. Audit exclusions: 0. Targets truncated before EOS: 4.

## Modal billing

| Operation | App | Posted USD |
|---|---|---:|
| blend_soup50 | ap-i7h53hDwD5eQ0l9ZnzcDT3 | 0.00522396 |
| blend_stage50 | ap-lhCSzyB6RE9rKGbuRizHjw | 0.00586902 |
| blend_stage65 | ap-YCf1AtXyHpZEixoMtpkoN4 | 0.00601266 |
| eval_final | ap-plpXRKNEAaqg2muoX425w0 | 0.06367947 |
| eval_soup50 | ap-bs736lFNHhAx8CxaKCl0kO | 0.07237941 |
| eval_stage50 | ap-In3fHYA0FQsS8ocmihF4bk | 0.08136173 |
| eval_stage65 | ap-QICm62EIYz36ScIh5qRduq | 0.08781974 |
| hashes | ap-KNPLj3uBA588WauIHW5RxG | 0.00136934 |
| train | ap-jEIsKmXpM1UouS0VUhKQU1 | 1.49073480 |
| train_initial | ap-cMtTm2YvpNpd0DgZR8cJf2 | 0.46851490 |

Posted total: $2.28296503. Budget: $3.50.

## Checkpoint SHA-256

Each digest was computed by reading the checkpoint file from the volume.

| Checkpoint | File | SHA-256 |
|---|---|---|
| final | alignment_tokenizer/tokenizer.json | `f8cc0473d6eddf38289a2084c3a12bbf211911ff95819fe5f3ee43c113bb1587` |
| final | alignment_tokenizer/tokenizer_config.json | `9d00b38e59f3457d99bbf682591f4a018260c3a3747131c5873bb36b80674fdd` |
| final | chat_template.jinja | `54a355aeca36937a3152140f93316847497717c68bdcbd534ec0db154812746c` |
| final | config.json | `b9dab30dc17b06e96297b659df5ddea9bd4162c6c97a964fda89aacef0aeb40a` |
| final | generation_config.json | `55913d0847a30aa0e7086f9b9abe5f1cca9e6dabe5e71036a26aac04c0e414ff` |
| final | model.safetensors | `b270d91ab26b184a90cb79b65d6f9c769b156b0716f31ca4a5c2f803c6703338` |
| final | processor_config.json | `21c6aae7fec5de8e036425055ff92a6978b781eff62328307e3d7bcbb42005b5` |
| final | tokenizer.json | `abd5081aa6bc2ac09d2ed1bbff6d5b8ac8d1e85bfe6aab3fb36906beb67619a2` |
| final | tokenizer_config.json | `37c0f9acfe287e2baccf666243ca2c80f35a5c26d45d50a65cf133cd4e845af1` |
| soup50 | alignment_tokenizer/tokenizer.json | `f8cc0473d6eddf38289a2084c3a12bbf211911ff95819fe5f3ee43c113bb1587` |
| soup50 | alignment_tokenizer/tokenizer_config.json | `9d00b38e59f3457d99bbf682591f4a018260c3a3747131c5873bb36b80674fdd` |
| soup50 | chat_template.jinja | `54a355aeca36937a3152140f93316847497717c68bdcbd534ec0db154812746c` |
| soup50 | config.json | `3a08c119c6dcb876816a9c3285840800bf431ab7b7a7385206c8185b9f6c2dac` |
| soup50 | generation_config.json | `55913d0847a30aa0e7086f9b9abe5f1cca9e6dabe5e71036a26aac04c0e414ff` |
| soup50 | model.safetensors | `3da32a9649e82da80e241f1af9e0438da880e18bcd8991222b2a00802548ea1d` |
| soup50 | processor_config.json | `21c6aae7fec5de8e036425055ff92a6978b781eff62328307e3d7bcbb42005b5` |
| soup50 | tokenizer.json | `abd5081aa6bc2ac09d2ed1bbff6d5b8ac8d1e85bfe6aab3fb36906beb67619a2` |
| soup50 | tokenizer_config.json | `37c0f9acfe287e2baccf666243ca2c80f35a5c26d45d50a65cf133cd4e845af1` |
| stage50 | alignment_tokenizer/tokenizer.json | `f8cc0473d6eddf38289a2084c3a12bbf211911ff95819fe5f3ee43c113bb1587` |
| stage50 | alignment_tokenizer/tokenizer_config.json | `9d00b38e59f3457d99bbf682591f4a018260c3a3747131c5873bb36b80674fdd` |
| stage50 | chat_template.jinja | `54a355aeca36937a3152140f93316847497717c68bdcbd534ec0db154812746c` |
| stage50 | config.json | `3a08c119c6dcb876816a9c3285840800bf431ab7b7a7385206c8185b9f6c2dac` |
| stage50 | generation_config.json | `55913d0847a30aa0e7086f9b9abe5f1cca9e6dabe5e71036a26aac04c0e414ff` |
| stage50 | model.safetensors | `556295b6cdc68521c755a5c89ae1604f4e54b4f25ce7ac7ee472bfe75d14ff6f` |
| stage50 | processor_config.json | `21c6aae7fec5de8e036425055ff92a6978b781eff62328307e3d7bcbb42005b5` |
| stage50 | tokenizer.json | `abd5081aa6bc2ac09d2ed1bbff6d5b8ac8d1e85bfe6aab3fb36906beb67619a2` |
| stage50 | tokenizer_config.json | `37c0f9acfe287e2baccf666243ca2c80f35a5c26d45d50a65cf133cd4e845af1` |
| stage65 | alignment_tokenizer/tokenizer.json | `f8cc0473d6eddf38289a2084c3a12bbf211911ff95819fe5f3ee43c113bb1587` |
| stage65 | alignment_tokenizer/tokenizer_config.json | `9d00b38e59f3457d99bbf682591f4a018260c3a3747131c5873bb36b80674fdd` |
| stage65 | chat_template.jinja | `54a355aeca36937a3152140f93316847497717c68bdcbd534ec0db154812746c` |
| stage65 | config.json | `3a08c119c6dcb876816a9c3285840800bf431ab7b7a7385206c8185b9f6c2dac` |
| stage65 | generation_config.json | `55913d0847a30aa0e7086f9b9abe5f1cca9e6dabe5e71036a26aac04c0e414ff` |
| stage65 | model.safetensors | `694013ea8d52712d250381fe221d0e51c77c876021bb8ab04a1efb24fd03ce41` |
| stage65 | processor_config.json | `21c6aae7fec5de8e036425055ff92a6978b781eff62328307e3d7bcbb42005b5` |
| stage65 | tokenizer.json | `abd5081aa6bc2ac09d2ed1bbff6d5b8ac8d1e85bfe6aab3fb36906beb67619a2` |
| stage65 | tokenizer_config.json | `37c0f9acfe287e2baccf666243ca2c80f35a5c26d45d50a65cf133cd4e845af1` |
| /cache/checkpoints/cohere-2.0-r3-best | alignment_tokenizer/tokenizer.json | `f8cc0473d6eddf38289a2084c3a12bbf211911ff95819fe5f3ee43c113bb1587` |
| /cache/checkpoints/cohere-2.0-r3-best | alignment_tokenizer/tokenizer_config.json | `9d00b38e59f3457d99bbf682591f4a018260c3a3747131c5873bb36b80674fdd` |
| /cache/checkpoints/cohere-2.0-r3-best | chat_template.jinja | `54a355aeca36937a3152140f93316847497717c68bdcbd534ec0db154812746c` |
| /cache/checkpoints/cohere-2.0-r3-best | config.json | `3a08c119c6dcb876816a9c3285840800bf431ab7b7a7385206c8185b9f6c2dac` |
| /cache/checkpoints/cohere-2.0-r3-best | generation_config.json | `55913d0847a30aa0e7086f9b9abe5f1cca9e6dabe5e71036a26aac04c0e414ff` |
| /cache/checkpoints/cohere-2.0-r3-best | model.safetensors | `3da32a9649e82da80e241f1af9e0438da880e18bcd8991222b2a00802548ea1d` |
| /cache/checkpoints/cohere-2.0-r3-best | processor_config.json | `21c6aae7fec5de8e036425055ff92a6978b781eff62328307e3d7bcbb42005b5` |
| /cache/checkpoints/cohere-2.0-r3-best | tokenizer.json | `abd5081aa6bc2ac09d2ed1bbff6d5b8ac8d1e85bfe6aab3fb36906beb67619a2` |
| /cache/checkpoints/cohere-2.0-r3-best | tokenizer_config.json | `37c0f9acfe287e2baccf666243ca2c80f35a5c26d45d50a65cf133cd4e845af1` |
