# Round 5B · Singapore ASR with 450M Nano

Best standalone checkpoint: `/cache/r5_nano_final/soup75`. Verified promotion: `/cache/checkpoints/cohere-2.0-nano-r3-best`.

Verbatim mixed error rate (%). Each macro average gives equal weight to its splits.

| Split | Untuned Nano | R2 Nano | Qwen3-ASR-1.7B | Cohere 2B Base | R5 Nano | R5 + Method A | 2B Soup75 |
|---|---:|---:|---:|---:|---:|---:|---:|
| sg_read_phonetic | 5.48 | 6.05 | 4.98 | 4.98 | 5.69 | 5.76 | 4.05 |
| sg_local_entities | 38.08 | 16.96 | 21.00 | 32.86 | 12.81 | 11.63 | 8.30 |
| sg_conversational | 24.14 | 22.31 | 23.81 | 21.63 | 19.73 | 19.73 | 18.26 |
| sg_code_switching | 37.54 | 28.49 | 36.11 | 32.94 | 25.44 | 25.44 | 23.06 |
| sg_noisy_5db | 23.52 | 11.13 | 13.64 | 17.41 | 10.41 | 10.59 | 8.26 |
| seame_sg_cs | 88.38 | 33.66 | 38.42 | 34.39 | 28.91 | 29.04 | 25.68 |
| sg_real_media | 29.56 | 32.54 | 27.74 | 28.16 | 32.74 | 32.74 | 31.54 |
| edacc_anchor | 14.92 | 15.83 | 15.90 | 15.30 | 15.52 | 15.83 | 14.09 |
| All-8 | 32.70 | 20.87 | 22.70 | 23.46 | 18.91 | 18.84 | 16.65 |
| NSC-4 | 26.31 | 18.45 | 21.47 | 23.10 | 15.92 | 15.64 | 13.42 |

| Candidate | All-8 | Hybrid | NSC-4 | Clean-4 | EdAcc | Hall % | Eligible |
|---|---:|---:|---:|---:|---:|---:|---|
| final | 18.38 | 17.49 | 14.04 | 13.21 | 19.52 | 0.17 | False |
| soup40 | 18.21 | 17.30 | 14.59 | 12.83 | 17.11 | 0.34 | False |
| soup60 | 18.50 | 17.69 | 15.14 | 13.44 | 16.73 | 0.34 | False |
| soup75 | 18.91 | 18.01 | 15.92 | 12.74 | 15.52 | 0.34 | True |

| Subset | R2 Nano | R5 Nano | R5 + Method A | 2B Soup75 |
|---|---:|---:|---:|---:|
| SEAME <4s | 36.53 | 24.20 | 25.11 | 20.55 |
| SEAME 4–10s | 32.33 | 29.31 | 29.31 | 25.22 |
| SEAME ≥10s | 33.65 | 29.93 | 29.93 | 27.28 |
| Tamil | 44.22 | 41.42 | 41.42 | 36.47 |
| Mandarin | 23.39 | 19.24 | 19.24 | 16.46 |
| Malay/Hokkien proxy | 28.70 | 26.42 | 26.42 | 24.95 |
| broadcast_street | 14.01 | 12.24 | 12.24 | 12.72 |
| podcast | 18.58 | 18.08 | 18.08 | 21.24 |
| podcast_interview | 15.98 | 15.01 | 15.01 | 15.98 |
| talk_singlish | 5.62 | 5.62 | 5.62 | 5.62 |
| hybrid | 20.07 | 18.01 | 17.95 | 16.04 |
| hall | 0.00 | 0.34 | 0.34 | 0.17 |
| clean4 | 13.55 | 12.74 | 12.74 | 13.89 |

The rescoring implementation matched all 674 archived Method A decisions. Candidate-specific Method A scores and predictions are in results.json.

The Malay/Hokkien proxy selects Part 4 references with neither Tamil nor Han script.

Paired 95% bootstrap intervals in percentage points, candidate minus comparator. Each of 5,000 draws resamples utterances within each split. Selection and evaluation used the same suite.

| Candidate | Comparator | All-8 | NSC-4 |
|---|---|---:|---:|
| standalone | Untuned Nano | -25.34 to -7.40 | -12.69 to -8.38 |
| standalone | R2 Nano | -2.43 to -1.50 | -3.17 to -1.93 |
| standalone | Qwen3-ASR-1.7B | -4.91 to -2.80 | -6.90 to -4.26 |
| standalone | Cohere 2B Base | -5.75 to -3.41 | -8.81 to -5.60 |
| standalone | 2B Soup75 | +1.67 to +2.89 | +1.84 to +3.20 |
| Method A | Untuned Nano | -25.44 to -7.46 | -12.95 to -8.66 |
| Method A | R2 Nano | -2.50 to -1.55 | -3.48 to -2.18 |
| Method A | Qwen3-ASR-1.7B | -4.98 to -2.84 | -7.18 to -4.54 |
| Method A | Cohere 2B Base | -5.82 to -3.48 | -9.07 to -5.93 |
| Method A | 2B Soup75 | +1.62 to +2.83 | +1.58 to +2.90 |

Hybrid All-8 paired difference versus R2 Nano (95% CI, pp): standalone -2.51 to -1.60, Method A -2.59 to -1.65. Hybrid scoring uses clean-mode output on all 92 media clips. Clean-4 averages four individual genre error rates.

The training manifest held 76,927 unique records after deduplicating the 3,200 teacher anchors against their MNSC originals. The H100 run reached 1,645 updates and 76,927 unique examples. The audit checked PCM hashes and normalized text against all 582 evaluation clips.

The run used single-weight clean anchors and GPU log-mel extraction. A preliminary CPU-frontend H100 run was stopped for throughput and restarted from R2. An earlier launch was stopped during initialization. The ledger includes all three app IDs. Encoder layers 0–5 used 6e−6 peak LR, layers 6–23 used 2e−5, and the four-layer decoder and embeddings used 4e−5. The subsampler and alignment head (boundary layer 18, timestamp layer 8) were frozen. Training used duration buckets, bf16 autocast, FP32 weights, masked spectrograms, additive noise and a 1,024-token target limit before EOS.

Decoding retained three beams with an eight-token n-gram block and 1,024-token cap. A hypothesis repetition or duration guard triggered a six-token block, penalty 1.15 and 768-token cap. Method A used the archived ASR-PART2-Train gazetteer and R3A scoring and edit thresholds.

Promotion required Clean-4 <14%, EdAcc ≤16%, hallucinations ≤1%, and paired upper 95% bounds below zero for both All-8 and NSC-4 versus R2 Nano.

Modal provider charges totaled $1.58773507. Per-app charges, per-file SHA-256 digests and individual clip scores are in results.json.

| Checkpoint | Weights SHA-256 |
|---|---|
| final/model.safetensors | `0d10222f748db8a14d3a034c5b36a368e2e19cb4acedb5a373014d9c5f32ef14` |
| soup40/model.safetensors | `d3ab07ede121067a4afe3e3e019a59c596e6b3c226bbdf844adcd813b112ed70` |
| soup60/model.safetensors | `1e62d99552fc855aa569af7366ec491b890da6f0bdc4df3ec27151aec1715da4` |
| soup75/model.safetensors | `06ad75a8989f97e4a4bc5b5062eae905cada1fbb32bd221b6f7054f50e57a196` |
