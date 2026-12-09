# Singapore ASR decoder and entity rescoring

The fixed decoder increased 2B All-8 MER by 0.24 percentage points (paired 95% CI −0.15 to +0.72). Clean-4 and Mandarin improved, while Tamil worsened by 11.39 points across eight clips. Neither checkpoint improved on its original All-8 score.

Method A lowered entity MER from 9.61% to 9.13% (−0.47 points, 95% CI −0.98 to −0.11). MERaLiON retained a 4.86-point lead. Method A preserved conversational and SEAME scores versus fixed 2B and passed the Clean-4 and EdAcc thresholds. Both LLM variants missed both thresholds and increased conversational, SEAME and entity MER.

All scores are percentages. All-8 and NSC-4 average split-level corpus MER. Hybrid substitutes pooled clean-mode MER for all 92 media clips. Clean-4 averages four genres and excludes vlog. MERaLiON has one archived output mode. Its four-genre score uses that output. Tables average unrounded corpus rates, which can shift the last decimal relative to older reports.

| Measure | R2 2B | Fixed 2B | R2 Nano | Fixed Nano | Method A | Method B | Gated B | MERaLiON |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| All-8 verbatim | 18.07 | 18.31 | 20.87 | 21.06 | 18.23 | 19.69 | 19.56 | 16.73 |
| All-8 hybrid | 17.31 | 17.47 | 20.07 | 20.28 | 17.39 | 18.84 | 18.72 | — |
| NSC-4 | 14.78 | 15.30 | 18.45 | 18.56 | 15.16 | 16.54 | 16.34 | 12.61 |
| sg_read_phonetic | 4.41 | 4.48 | 6.05 | 6.33 | 4.41 | 6.33 | 6.19 | 3.63 |
| sg_local_entities | 9.73 | 9.61 | 16.96 | 16.73 | 9.13 | 11.39 | 10.79 | 4.27 |
| sg_conversational | 19.84 | 20.61 | 22.31 | 20.92 | 20.61 | 21.38 | 21.32 | 18.85 |
| sg_code_switching | 25.13 | 26.48 | 28.49 | 30.25 | 26.50 | 27.06 | 27.06 | 23.68 |
| sg_noisy_5db | 10.05 | 10.05 | 11.13 | 11.13 | 10.05 | 13.46 | 13.11 | 6.46 |
| seame_sg_cs | 28.84 | 28.51 | 33.66 | 34.59 | 28.51 | 28.91 | 29.04 | 25.41 |
| sg_real_media | 31.93 | 32.38 | 32.54 | 32.74 | 32.38 | 33.35 | 33.26 | 31.89 |
| edacc_anchor | 14.62 | 14.32 | 15.83 | 15.83 | 14.24 | 15.60 | 15.67 | 19.67 |
| Mandarin | 18.63 | 17.11 | 23.39 | 22.99 | 17.16 | 17.72 | 17.72 | 19.04 |
| Tamil | 40.10 | 51.49 | 44.22 | 44.39 | 51.49 | 51.65 | 51.65 | 34.49 |
| Malay/Hokkien proxy | 26.57 | 27.77 | 28.70 | 32.48 | 27.77 | 28.43 | 28.43 | 24.68 |
| Clean-4 | 13.16 | 12.96 | 13.55 | 13.88 | 12.92 | 14.31 | 14.31 | 19.60 |
| Hall | 0.34 | 0.69 | 0.00 | 1.03 | 0.69 | 0.69 | 0.69 | 0.52 |
| Amortized ms/clip | — | 199.02 | — | 171.33 | 200.69 | 220.18 | 210.18 | — |

Latency includes blind fallback decoding and batched inference across 674 requests. Model loading, network, file I/O and scoring are excluded. The lexical stages share the same candidate preparation time.

## Paired differences

Each cell gives candidate minus comparator in percentage points and a paired 95% percentile interval from 5,000 utterance resamples. Aggregate metrics use draws within each constituent stratum.

| Measure | Fixed 2B minus R2 2B | Fixed Nano minus R2 Nano | Method A minus Fixed 2B | Method B minus Fixed 2B | Gated B minus Fixed 2B | Method A minus MERaLiON | Method B minus MERaLiON |
|---|---:|---:|---:|---:|---:|---:|---:|
| All-8 verbatim | +0.24 [-0.15, +0.72] | +0.19 [-0.23, +0.70] | -0.08 [-0.14, -0.02] | +1.38 [+1.02, +1.75] | +1.25 [+0.91, +1.60] | +1.50 [+0.71, +2.36] | +2.95 [+2.10, +3.84] |
| All-8 hybrid | +0.16 [-0.20, +0.60] | +0.20 [-0.22, +0.71] | -0.08 [-0.15, -0.02] | +1.36 [+1.00, +1.74] | +1.25 [+0.91, +1.59] | — | — |
| NSC-4 | +0.52 [-0.13, +1.33] | +0.11 [-0.59, +1.01] | -0.13 [-0.26, -0.03] | +1.24 [+0.79, +1.73] | +1.04 [+0.63, +1.48] | +2.56 [+1.53, +3.75] | +3.93 [+2.86, +5.16] |
| sg_read_phonetic | +0.07 [+0.00, +0.22] | +0.28 [+0.00, +0.79] | -0.07 [-0.22, +0.00] | +1.85 [+0.90, +2.84] | +1.71 [+0.85, +2.62] | +0.78 [-0.14, +1.72] | +2.70 [+1.50, +3.97] |
| sg_local_entities | -0.12 [-0.37, +0.00] | -0.24 [-0.61, +0.00] | -0.47 [-0.98, -0.11] | +1.78 [+0.23, +3.38] | +1.19 [-0.23, +2.57] | +4.86 [+2.87, +7.01] | +7.12 [+4.83, +9.44] |
| sg_conversational | +0.77 [-0.62, +3.02] | -1.39 [-2.31, -0.51] | +0.00 [+0.00, +0.00] | +0.77 [+0.54, +1.05] | +0.70 [+0.50, +0.96] | +1.76 [-0.28, +4.54] | +2.53 [+0.55, +5.32] |
| sg_code_switching | +1.35 [-0.66, +3.85] | +1.76 [-0.75, +5.40] | +0.02 [+0.00, +0.06] | +0.58 [+0.42, +0.75] | +0.58 [+0.42, +0.75] | +2.82 [+0.04, +6.06] | +3.38 [+0.61, +6.58] |
| sg_noisy_5db | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +3.41 [+1.43, +5.43] | +3.05 [+1.04, +5.15] | +3.59 [+0.50, +6.64] | +7.00 [+3.26, +10.53] |
| seame_sg_cs | -0.33 [-1.04, +0.39] | +0.92 [-0.35, +2.23] | +0.00 [+0.00, +0.00] | +0.40 [-0.07, +0.90] | +0.53 [+0.19, +0.99] | +3.10 [+0.71, +6.18] | +3.50 [+1.11, +6.50] |
| sg_real_media | +0.45 [-0.80, +2.32] | +0.19 [-0.66, +1.32] | +0.00 [+0.00, +0.00] | +0.97 [+0.47, +1.43] | +0.88 [+0.35, +1.35] | +0.49 [-1.29, +2.69] | +1.46 [-0.49, +3.78] |
| edacc_anchor | -0.30 [-0.66, +0.00] | +0.00 [-0.66, +0.60] | -0.08 [-0.26, +0.00] | +1.28 [+0.34, +2.22] | +1.36 [+0.81, +2.00] | -5.43 [-7.26, -3.76] | -4.07 [-6.00, -2.16] |
| Mandarin | -1.52 [-3.43, +0.15] | -0.41 [-1.50, +0.57] | +0.05 [+0.00, +0.16] | +0.61 [+0.35, +0.88] | +0.61 [+0.35, +0.88] | -1.87 [-3.97, +0.22] | -1.32 [-3.45, +0.82] |
| Tamil | +11.39 [-0.89, +27.80] | +0.17 [-3.94, +4.49] | +0.00 [+0.00, +0.00] | +0.17 [+0.00, +0.47] | +0.17 [+0.00, +0.47] | +17.00 [-0.43, +38.70] | +17.16 [-0.15, +38.71] |
| Malay/Hokkien proxy | +1.20 [-0.68, +3.34] | +3.79 [-0.91, +10.60] | +0.00 [+0.00, +0.00] | +0.66 [+0.42, +0.92] | +0.66 [+0.42, +0.92] | +3.09 [+0.53, +6.16] | +3.75 [+1.17, +6.82] |
| Clean-4 | -0.19 [-0.99, +0.66] | +0.33 [-0.40, +1.39] | -0.04 [-0.14, +0.00] | +1.35 [+0.95, +1.78] | +1.35 [+0.95, +1.78] | — | — |
| Hall | +0.34 [+0.00, +0.86] | +1.03 [+0.34, +1.89] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.17 [-0.34, +0.69] | +0.17 [-0.34, +0.69] |

## Scope of the comparisons

Pt 4 contains 22 Mandarin-script clips, eight Tamil-script clips, and 30 remaining clips grouped as a Malay/Hokkien proxy. The last group comes from script flags and does not have independently verified language labels. The confidence intervals condition on these benchmark clips. Paired MER differences use candidate minus comparator, so negative values favor the candidate.

## Protocol

Before fallback, 2B and Nano scored 26.37% and 45.33% All-8. None of the eight 2B Tamil clips triggered fallback. Tamil MER was already 51.49% on the primary pass. These are joint changes to repeat blocking, generation length and fallback. Duration-sorted batches can also affect beam selection.

Three beams used a 1,024-token cap with repeat blocking disabled. Only the specified hypothesis-only loop or duration guard triggered a second three-beam decode with an eight-token repeat block, penalty 1.15 and 768-token cap. Chunked utterances use the three best combinations by mean chunk sequence score. Both passes are retained in the N-best files.

Fallback counts by mode were {"Fixed 2B": {"verbatim": 7, "clean": 0}, "Fixed Nano": {"verbatim": 12, "clean": 1}}.

The lexicon used 204,189 answer rows from 60 pinned ASR-PART2-Train shards and seven generic acronyms. Its 68,161 entries were generated independently of benchmark references.

Method A adds 0.035 per gazetteer-covered word, capped at four, to the beam score. It may apply one substitution with matching phonetic keys and at least 92% normalized edit similarity over eight or more characters.

Gated B runs the same model in separate batches only when a retrieved hint exists and the beams disagree (277/674 invocations). Bypassed requests use beam 1.

Method B applies Apache-2.0 Qwen2.5-1.5B-Instruct to all 674 requests. The next token is constrained to a digit selecting a beam or a single retrieved spelling edit. This limits paraphrasing. It receives up to eight hints. The policies and thresholds were set before scoring.

Modal provider charges total **$0.23739582**. Resources and app IDs are recorded in results.json.
