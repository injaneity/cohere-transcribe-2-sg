# Moonshot R3 — direct weight surgery on Cohere Transcribe 2.0

The control is the promoted Stage 2 checkpoint. Every candidate uses three beams, automatic language selection and 1,024 new tokens with repeat blocking disabled. A hypothesis-only repetition check or a length check against audio duration can trigger one retry with an eight-gram block, repetition penalty 1.15 and 768 new tokens. Scoring uses reference texts after decoding. Each candidate transcribes all 582 clips in verbatim mode and all 92 media clips again in clean mode.

Both experiments start independently from R2. The edits use model parameters and tokenizer strings only, and run before the evaluation bundle is opened. No training examples, teacher outputs, or evaluation-derived directions enter either edit. MERaLiON predictions are used solely as an archived evaluation comparator.

* **Spectral damping.** The checkpoint ancestry goes through hc-mainline-1 to CohereLabs/cohere-transcribe-2.0 at revision 48365bd792a8542f8a833ee468c261106a9dc80d. Its model digest begins fa297096 and differs from 987bd3e1 for cohere-transcribe-03-2026. The delta therefore uses the 2.0 training ancestor. For each changed non-cross-attention decoder layer matrix, a randomized rank-16 SVD with four power iterations estimates the eight strongest singular directions. The edit subtracts 65% of those eight components from R2. It tests whether the largest decoder adaptation directions account for clean-media forgetting. It does not fit a Fisher matrix.
* **Output row scaling.** The tokenizer selects non-special IDs decoding to an all-Han string or an exact Singlish particle (lah, leh, lor, hor, sia, walao), ignoring surrounding whitespace and particle case. The edit scales their lm_head rows by 1.04, leaving other rows alone. This scales the row's signed dot product, so an increase in Han predictions is an empirical question. Vocabulary and tokenization are identical across runs.

Selection requires a lower verbatim All-8 MER than fixed R2, clean four-genre MER below 13.5%, EdAcc at most 15.5%, and flagged verbatim clips at most 1.0%. Effects are exploratory on this frozen bundle.

## Findings

Fixed R2 remains the best 2B checkpoint among these three runs. Both edits passed the three preservation gates, but neither lowered verbatim or mixed-mode All-8 MER. On the eight Tamil clips the corrected baseline reached 51.49% MER, versus 40.10% in the old R2 report. Both the allowed length and the repetition policy changed between evaluations, so that difference cannot be attributed to a single setting.

The weight inspection found nonzero deltas in 448 of 1,681 named parameter tensors. All 360 changed encoder matrices were in layers 12–47, and all 88 changed decoder matrices were in layers 0–7. Convolution, embeddings and the tied output projection had no measured delta at bfloat16 precision. The JSON contains every named parameter's base and delta Frobenius norms. The table pools squared norms across each family before taking the square root.

| Family | Changed matrices | Delta norm | Share of delta energy in estimated top eight |
|---|---:|---:|---:|
| Encoder first feed-forward | 108 | 13.452 | — |
| Encoder self-attention | 144 | 8.598 | — |
| Encoder second feed-forward | 108 | 13.199 | — |
| Decoder self-attention | 32 | 3.154 | 35.56% |
| Decoder cross-attention | 32 | 3.574 | — |
| Decoder MLP | 24 | 6.335 | 41.95% |

Damping the dominant directions in 56 decoder matrices changed 266 verbatim hypotheses. Conversational MER improved from 20.61% to 19.69%, while entity MER rose from 9.73% to 11.27% and Clean-4 from 12.96% to 13.45%. These directions carry useful entity adaptation. Their magnitude alone was a poor selector for clean-media recovery.

The output edit untied the head from the input embeddings and scaled 1,331 Han rows and five particle rows. It changed 22 verbatim hypotheses but left short-SEAME MER at 34.70% and entity MER at 9.73%. Scaling already representable tokens at this strength did not rescue short-clip code-switching. Neither experiment added Tamil tokens or tested an audio-conditioned language intervention.

## Benchmark

| MER (%) or flagged clips (%) | n | Fixed R2 | Spectral | Output rows | MERaLiON 10B |
|---|---:|---:|---:|---:|---:|
| sg_read_phonetic | 100 | 4.48 | 4.62 | 4.48 | 3.63 |
| sg_local_entities | 100 | 9.73 | 11.27 | 9.73 | 4.27 |
| sg_conversational | 60 | 20.61 | 19.69 | 20.61 | 18.85 |
| sg_code_switching | 60 | 26.52 | 26.25 | 26.56 | 23.68 |
| sg_noisy_5db | 50 | 10.05 | 10.41 | 10.05 | 6.46 |
| seame_sg_cs | 60 | 28.25 | 29.17 | 28.38 | 25.41 |
| sg_real_media | 92 | 31.89 | 32.61 | 31.89 | 31.89 |
| edacc_anchor | 60 | 14.32 | 14.54 | 14.32 | 19.67 |
| Mandarin | 22 | 17.52 | 17.92 | 17.67 | 19.04 |
| Tamil | 8 | 51.49 | 51.98 | 51.49 | 34.49 |
| Malay/Hokkien proxy | 30 | 27.54 | 26.57 | 27.50 | 24.68 |
| SEAME <4s | 25 | 34.70 | 36.07 | 34.70 | 21.00 |
| media clean | 92 | 25.71 | 26.10 | 25.71 | 29.47 |
| broadcast_street | 20 | 11.76 | 11.76 | 11.76 | 14.17 |
| podcast | 20 | 20.35 | 22.50 | 20.35 | 26.80 |
| podcast_interview | 16 | 15.79 | 15.59 | 15.79 | 20.08 |
| talk_singlish | 16 | 3.96 | 3.96 | 3.96 | 6.46 |
| All-8 verbatim | — | 18.23 | 18.57 | 18.25 | 16.73 |
| All-8 clean media | — | 17.46 | 17.76 | 17.48 | 16.43 |
| NSC-4 | — | 15.33 | 15.46 | 15.34 | 12.61 |
| Clean-4 | — | 12.96 | 13.45 | 12.96 | 16.88 |
| Hallucinations | — | 0.69 | 0.86 | 0.69 | 0.52 |

MER pools token edit counts within each split. All-8 and NSC-4 average split MERs equally. The mixed-mode All-8 replaces only the media split with pooled clean-mode MER. Clean-4 averages the four media genres equally. MERaLiON has one archived transcript per clip, used for both media columns. The archived MERaLiON Clean-4 is 19.60% under its original normalization. Here its fixed hypotheses are rescored with the same clean normalizer as Cohere for paired clean-mode comparisons. The Latin-script Pt4 group is a Malay/Hokkien proxy.

## Paired differences

Candidate minus comparator in percentage points. Percentile intervals use 5,000 paired utterance resamples within split (within genre for Clean-4). The same benchmark serves for selection and comparison. Full subgroup intervals are in results.json.

| Edit | Comparator | All-8 verbatim | All-8 clean media | NSC-4 | Clean-4 |
|---|---|---:|---:|---:|---:|
| baseline | meralion-2-10b-asr | [+0.74, +2.37] | [+0.27, +1.92] | [+1.69, +3.92] | [-5.46, -2.21] |
| spectral | baseline | [-0.07, +0.81] | [-0.07, +0.71] | [-0.52, +0.83] | [-0.08, +1.28] |
| spectral | meralion-2-10b-asr | [+0.99, +2.81] | [+0.53, +2.26] | [+1.78, +4.15] | [-5.03, -1.63] |
| head | baseline | [-0.04, +0.09] | [-0.04, +0.09] | [-0.06, +0.10] | [+0.00, +0.00] |
| head | meralion-2-10b-asr | [+0.77, +2.39] | [+0.29, +1.94] | [+1.70, +3.94] | [-5.46, -2.21] |

Selected edit: none. Modal provider total: $0.35739881.
