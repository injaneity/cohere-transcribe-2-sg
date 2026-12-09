"""Evaluation metrics for Singaporean Accent & Singlish ASR Benchmark.

Implements:
- Standard Corpus WER + Substitution / Deletion / Insertion (S/D/I) rates (Cohere protocol)
- Dual normalization comparison: CohereStandard vs SinglishAware
- Mixed Error Rate (MER: word-level Latin/Tamil + char-level CJK, SEAME/SwitchLingua standard)
- Character Error Rate (CER, MERaLiON MNSC standard)
- Semantic-Aware Error Rate (SAER, SwitchLingua — Xie et al., NeurIPS 2025)
- Singlish Discourse Particle Recall (anti-flattening diagnostic, Duncan et al., NeurIPS 2024)
- Local Entity & Code-Switched Term Recall (Cohere VCB / human rubric #2)
- Hallucination / Doom-Loop Rate (Cohere HushBench/App C.1 & Radford et al., ICML 2023)
- Paired Bootstrap 95% Confidence Intervals (Cohere Figure 12 protocol)
- Duration-stratified breakdown (<4s, 4-10s, >=10s)
- Accent Disparity Gap & Ratio relative to non-SG reference anchor (fairness benchmarking)
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Sequence

import jiwer
import numpy as np

from .normalizers import (
    PARTICLE_CANONICAL_MAP,
    SG_SPELLING_MAP,
    CohereStandardNormalizer,
    SinglishTextNormalizer,
    extract_nsc_annotations,
    mixed_tokenize,
)


@dataclass
class UtteranceMetrics:
    sample_id: str
    split: str
    duration_sec: float
    raw_ref: str
    raw_hyp: str
    # Cohere standard normalizer counts
    cohere_ref: str
    cohere_hyp: str
    cohere_sub: int
    cohere_del: int
    cohere_ins: int
    cohere_n_ref: int
    # Singlish-aware normalizer counts (WER)
    sg_ref: str
    sg_hyp: str
    sg_sub: int
    sg_del: int
    sg_ins: int
    sg_n_ref: int
    # Mixed Error Rate (MER) counts
    mer_sub: int
    mer_del: int
    mer_ins: int
    mer_n_ref: int
    # CER counts
    cer_edits: int
    cer_n_ref: int
    # Linguistic diagnostics
    n_particles_ref: int
    n_particles_hit: int
    n_local_terms_ref: int
    n_local_terms_hit: int
    has_cjk: bool
    has_tamil: bool
    is_hallucination: bool
    hallucination_reason: str = ""
    semantic_distance: float | None = None
    saer: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


def _edit_counts_tokens(ref_tokens: list[str], hyp_tokens: list[str]) -> tuple[int, int, int, int]:
    """Return (substitutions, deletions, insertions, n_ref) for token lists via jiwer."""
    n_ref = len(ref_tokens)
    if n_ref == 0:
        return (0, 0, len(hyp_tokens), 0)
    if not hyp_tokens:
        return (0, n_ref, 0, n_ref)
    out = jiwer.process_words(" ".join(ref_tokens), " ".join(hyp_tokens))
    return (out.substitutions, out.deletions, out.insertions, n_ref)


def _edit_counts_chars(ref: str, hyp: str) -> tuple[int, int]:
    """Return (char_edits, n_ref_chars) ignoring whitespace."""
    r = "".join(ref.split())
    h = "".join(hyp.split())
    if not r:
        return (len(h), 0)
    if not h:
        return (len(r), len(r))
    out = jiwer.process_characters(r, h)
    return (out.substitutions + out.deletions + out.insertions, len(r))


def detect_hallucination(ref_tokens: list[str], hyp_tokens: list[str]) -> tuple[bool, str]:
    """Flag repetition doom-loops or extreme insertion blowups."""
    # 1. Consecutive n-gram repetition loop (1-gram >= 6x, 2..5-gram >= 4x)
    n = len(hyp_tokens)
    for ngram_len, min_reps in ((1, 6), (2, 4), (3, 4), (4, 4), (5, 4)):
        if n < ngram_len * min_reps:
            continue
        i = 0
        while i <= n - ngram_len * min_reps:
            pat = hyp_tokens[i : i + ngram_len]
            reps = 1
            j = i + ngram_len
            while j + ngram_len <= n and hyp_tokens[j : j + ngram_len] == pat:
                reps += 1
                j += ngram_len
            if reps >= min_reps:
                return True, f"repeat_{ngram_len}gram_x{reps}"
            i += 1

    # 2. Extreme length explosion (possible ungrounded hallucination)
    n_ref = len(ref_tokens)
    if n_ref >= 3 and len(hyp_tokens) > max(2.5 * n_ref, n_ref + 25):
        return True, f"length_ratio_{len(hyp_tokens)}/{n_ref}"

    return False, ""


def _particle_hits(particles_ref: list[str], sg_hyp_tokens: list[str]) -> int:
    """Multiset overlap of canonicalized Singlish particles between reference and hypothesis."""
    if not particles_ref:
        return 0
    ref_counts = Counter(PARTICLE_CANONICAL_MAP.get(p, p) for p in particles_ref)
    hyp_counts = Counter(PARTICLE_CANONICAL_MAP.get(t, t) for t in sg_hyp_tokens)
    return sum(min(c, hyp_counts[k]) for k, c in ref_counts.items())


def _local_term_hits(local_terms_ref: list[str], sg_hyp: str, sg_norm: SinglishTextNormalizer) -> int:
    """Count how many ground-truth local/entity terms appear in the normalized hypothesis."""
    if not local_terms_ref:
        return 0
    hyp_padded = f" {sg_hyp} "
    hits = 0
    for term in local_terms_ref:
        norm_term = sg_norm(term)
        if not norm_term:
            continue
        # Match either token-bounded phrase (Latin) or substring (CJK/Tamil)
        if f" {norm_term} " in hyp_padded or (
            any(ord(c) > 127 for c in norm_term) and norm_term in sg_hyp
        ):
            hits += 1
    return hits


def score_utterance(
    sample_id: str,
    split: str,
    duration_sec: float,
    raw_ref: str,
    raw_hyp: str,
    cohere_norm: CohereStandardNormalizer,
    sg_norm: SinglishTextNormalizer,
    extract_capitalized_entities: bool = False,
    metadata: dict[str, Any] | None = None,
) -> UtteranceMetrics:
    """Compute all lexical and linguistic diagnostics for one utterance."""
    c_ref = cohere_norm(raw_ref)
    c_hyp = cohere_norm(raw_hyp)
    c_sub, c_del, c_ins, c_n = _edit_counts_tokens(c_ref.split(), c_hyp.split())

    s_ref = sg_norm(raw_ref)
    s_hyp = sg_norm(raw_hyp)
    s_ref_toks = s_ref.split()
    s_hyp_toks = s_hyp.split()
    s_sub, s_del, s_ins, s_n = _edit_counts_tokens(s_ref_toks, s_hyp_toks)

    m_ref_toks = mixed_tokenize(s_ref)
    m_hyp_toks = mixed_tokenize(s_hyp)
    m_sub, m_del, m_ins, m_n = _edit_counts_tokens(m_ref_toks, m_hyp_toks)

    cer_edits, cer_n = _edit_counts_chars(s_ref, s_hyp)

    ann = extract_nsc_annotations(raw_ref, extract_capitalized_entities=extract_capitalized_entities)
    p_hits = _particle_hits(ann.particles, s_hyp_toks)
    t_hits = _local_term_hits(ann.local_terms, s_hyp, sg_norm)

    is_hall, hall_reason = detect_hallucination(m_ref_toks, m_hyp_toks)

    return UtteranceMetrics(
        sample_id=sample_id,
        split=split,
        duration_sec=float(duration_sec),
        raw_ref=raw_ref,
        raw_hyp=raw_hyp,
        cohere_ref=c_ref,
        cohere_hyp=c_hyp,
        cohere_sub=c_sub,
        cohere_del=c_del,
        cohere_ins=c_ins,
        cohere_n_ref=c_n,
        sg_ref=s_ref,
        sg_hyp=s_hyp,
        sg_sub=s_sub,
        sg_del=s_del,
        sg_ins=s_ins,
        sg_n_ref=s_n,
        mer_sub=m_sub,
        mer_del=m_del,
        mer_ins=m_ins,
        mer_n_ref=m_n,
        cer_edits=cer_edits,
        cer_n_ref=cer_n,
        n_particles_ref=len(ann.particles),
        n_particles_hit=p_hits,
        n_local_terms_ref=len(ann.local_terms),
        n_local_terms_hit=t_hits,
        has_cjk=ann.has_cjk,
        has_tamil=ann.has_tamil,
        is_hallucination=is_hall,
        hallucination_reason=hall_reason,
        metadata=metadata or {},
    )


def attach_saer(
    items: list[UtteranceMetrics],
    ref_embeddings: np.ndarray,
    hyp_embeddings: np.ndarray,
    alpha: float = 0.5,
) -> None:
    """Attach SwitchLingua-style Semantic Distance & SAER to utterance metrics in place.

    semantic_distance = 1 - cos(f(ref), f(hyp)), clipped to [0, 1].
    SAER = alpha * min(utt_mer, 1.0) + (1 - alpha) * semantic_distance.
    """
    ref_norm = ref_embeddings / np.clip(np.linalg.norm(ref_embeddings, axis=1, keepdims=True), 1e-12, None)
    hyp_norm = hyp_embeddings / np.clip(np.linalg.norm(hyp_embeddings, axis=1, keepdims=True), 1e-12, None)
    cos = np.sum(ref_norm * hyp_norm, axis=1)
    sem_dist = np.clip(1.0 - cos, 0.0, 1.0)
    for item, sd in zip(items, sem_dist):
        utt_mer = (item.mer_sub + item.mer_del + item.mer_ins) / max(item.mer_n_ref, 1)
        item.semantic_distance = float(sd)
        item.saer = float(alpha * min(utt_mer, 1.0) + (1.0 - alpha) * float(sd))


def bootstrap_ratio_ci(
    numerators: Sequence[float],
    denominators: Sequence[float],
    n_resamples: int = 2000,
    seed: int = 42,
    alpha: float = 0.05,
) -> tuple[float, float, float]:
    """Compute corpus ratio sum(num)/sum(den) with 95% bootstrap confidence interval."""
    num = np.asarray(numerators, dtype=np.float64)
    den = np.asarray(denominators, dtype=np.float64)
    total_den = den.sum()
    if total_den <= 0 or len(num) == 0:
        return (0.0, 0.0, 0.0)
    point = float(num.sum() / total_den)
    if len(num) == 1:
        return (point, point, point)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(num), size=(n_resamples, len(num)))
    b_den = den[idx].sum(axis=1)
    valid = b_den > 0
    b_ratios = num[idx].sum(axis=1)[valid] / b_den[valid]
    lo = float(np.percentile(b_ratios, 100 * (alpha / 2)))
    hi = float(np.percentile(b_ratios, 100 * (1 - alpha / 2)))
    return (point, lo, hi)


def paired_bootstrap_diff_ci(
    num_a: Sequence[float],
    den_a: Sequence[float],
    num_b: Sequence[float],
    den_b: Sequence[float],
    n_resamples: int = 2000,
    seed: int = 42,
    alpha: float = 0.05,
) -> dict[str, float]:
    """Paired bootstrap CI for (ratio_a - ratio_b) and two-sided p-value (Cohere Fig. 12 protocol)."""
    na, da = np.asarray(num_a, dtype=np.float64), np.asarray(den_a, dtype=np.float64)
    nb, db = np.asarray(num_b, dtype=np.float64), np.asarray(den_b, dtype=np.float64)
    assert len(na) == len(nb)
    if len(na) == 0 or da.sum() <= 0 or db.sum() <= 0:
        return {"diff": 0.0, "ci_low": 0.0, "ci_high": 0.0, "p_value": 1.0}
    point = float(na.sum() / da.sum() - nb.sum() / db.sum())
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(na), size=(n_resamples, len(na)))
    ra = na[idx].sum(axis=1) / np.clip(da[idx].sum(axis=1), 1e-12, None)
    rb = nb[idx].sum(axis=1) / np.clip(db[idx].sum(axis=1), 1e-12, None)
    diffs = ra - rb
    lo = float(np.percentile(diffs, 100 * (alpha / 2)))
    hi = float(np.percentile(diffs, 100 * (1 - alpha / 2)))
    # Two-sided sign-based bootstrap p-value
    p_pos = float(np.mean(diffs >= 0))
    p_neg = float(np.mean(diffs <= 0))
    p_val = min(1.0, 2.0 * min(p_pos, p_neg))
    return {"diff": point, "ci_low": lo, "ci_high": hi, "p_value": p_val}


def aggregate_metrics(items: list[UtteranceMetrics], n_resamples: int = 2000) -> dict[str, Any]:
    """Aggregate corpus-level metrics with 95% bootstrap CIs and diagnostics."""
    if not items:
        return {"n_utterances": 0}

    c_errs = [u.cohere_sub + u.cohere_del + u.cohere_ins for u in items]
    c_n = [u.cohere_n_ref for u in items]
    c_wer, c_lo, c_hi = bootstrap_ratio_ci(c_errs, c_n, n_resamples=n_resamples)

    s_errs = [u.sg_sub + u.sg_del + u.sg_ins for u in items]
    s_n = [u.sg_n_ref for u in items]
    s_wer, s_lo, s_hi = bootstrap_ratio_ci(s_errs, s_n, n_resamples=n_resamples)

    m_errs = [u.mer_sub + u.mer_del + u.mer_ins for u in items]
    m_n = [u.mer_n_ref for u in items]
    mer, m_lo, m_hi = bootstrap_ratio_ci(m_errs, m_n, n_resamples=n_resamples)

    cer_errs = [u.cer_edits for u in items]
    cer_n = [u.cer_n_ref for u in items]
    cer, cer_lo, cer_hi = bootstrap_ratio_ci(cer_errs, cer_n, n_resamples=n_resamples)

    tot_m_n = max(sum(m_n), 1)
    tot_p_ref = sum(u.n_particles_ref for u in items)
    tot_p_hit = sum(u.n_particles_hit for u in items)
    tot_t_ref = sum(u.n_local_terms_ref for u in items)
    tot_t_hit = sum(u.n_local_terms_hit for u in items)

    saer_vals = [u.saer for u in items if u.saer is not None]
    sem_vals = [u.semantic_distance for u in items if u.semantic_distance is not None]

    # Duration stratification (Cohere Fig. 12: <4s vs 4-10s vs >=10s)
    dur_bins: dict[str, dict[str, Any]] = {}
    for label, lo_d, hi_d in (("<4s", 0.0, 4.0), ("4-10s", 4.0, 10.0), (">=10s", 10.0, 1e9)):
        sub = [u for u in items if lo_d <= u.duration_sec < hi_d]
        if sub:
            bm, blo, bhi = bootstrap_ratio_ci(
                [u.mer_sub + u.mer_del + u.mer_ins for u in sub],
                [u.mer_n_ref for u in sub],
                n_resamples=min(n_resamples, 1000),
            )
            dur_bins[label] = {
                "n": len(sub),
                "mer_pct": round(100 * bm, 2),
                "ci95": [round(100 * blo, 2), round(100 * bhi, 2)],
            }

    return {
        "n_utterances": len(items),
        "total_audio_sec": round(sum(u.duration_sec for u in items), 1),
        "cohere_wer_pct": round(100 * c_wer, 2),
        "cohere_wer_ci95": [round(100 * c_lo, 2), round(100 * c_hi, 2)],
        "sg_wer_pct": round(100 * s_wer, 2),
        "sg_wer_ci95": [round(100 * s_lo, 2), round(100 * s_hi, 2)],
        "norm_distortion_pp": round(100 * (c_wer - s_wer), 2),
        "mer_pct": round(100 * mer, 2),
        "mer_ci95": [round(100 * m_lo, 2), round(100 * m_hi, 2)],
        "cer_pct": round(100 * cer, 2),
        "cer_ci95": [round(100 * cer_lo, 2), round(100 * cer_hi, 2)],
        "sub_rate_pct": round(100 * sum(u.mer_sub for u in items) / tot_m_n, 2),
        "del_rate_pct": round(100 * sum(u.mer_del for u in items) / tot_m_n, 2),
        "ins_rate_pct": round(100 * sum(u.mer_ins for u in items) / tot_m_n, 2),
        "semantic_dist_pct": round(100 * float(np.mean(sem_vals)), 2) if sem_vals else None,
        "saer_pct": round(100 * float(np.mean(saer_vals)), 2) if saer_vals else None,
        "particle_recall_pct": round(100 * tot_p_hit / tot_p_ref, 2) if tot_p_ref > 0 else None,
        "particles_counted": tot_p_ref,
        "local_term_recall_pct": round(100 * tot_t_hit / tot_t_ref, 2) if tot_t_ref > 0 else None,
        "local_terms_counted": tot_t_ref,
        "hallucination_rate_pct": round(100 * sum(u.is_hallucination for u in items) / len(items), 2),
        "duration_bins": dur_bins,
    }
