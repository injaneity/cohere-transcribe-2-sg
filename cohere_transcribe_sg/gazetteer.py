"""Zero-LLM Singapore entity N-best reranker and phonetic spelling corrector (Method A)."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from typing import Any, Sequence

from rapidfuzz.distance import Levenshtein

WORDS = re.compile(r"\b[A-Za-z]+(?:[-'][A-Za-z]+)*\b")
GROUPS = dict(zip("bfpvcgjkqsxzdtlmnr", "111122222222334556"))


def phonetic_key(word: str) -> str:
    """Compact Soundex-style phonetic key for English/Malay/Singaporean entity spans."""
    codes = [GROUPS.get(c, "0") for c in word.lower()]
    return (
        word[0].lower()
        + "".join(
            c for i, c in enumerate(codes[1:], 1) if c != "0" and c != codes[i - 1]
        )[:4]
    )


def span_key(words: Sequence[str]) -> tuple[str, ...]:
    return tuple(phonetic_key(w) for w in words)


class SingaporeGazetteer:
    """Fast (~1.7 ms/clip) lexicon-aware N-best reranker built strictly from IMDA NSC Part 2 Train."""

    def __init__(self, counts: dict[str, int]):
        self.index: dict[tuple[str, ...], list[str]] = defaultdict(list)
        self.exact: set[str] = set()
        for name in sorted(counts, key=lambda n: (-counts[n], n)):
            words = name.lower().split()
            if 1 <= len(words) <= 5 and all(WORDS.fullmatch(w) for w in words):
                self.index[span_key(words)].append(name)
                self.exact.add(" ".join(words))

    @classmethod
    def from_json(cls, path: str | Path) -> "SingaporeGazetteer":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        counts = payload["counts"] if "counts" in payload else payload
        return cls(counts)

    @classmethod
    def from_hub(
        cls,
        repo_id: str = "injaneity/cohere-transcribe-2.0-sg",
        filename: str = "sg_gazetteer.json",
    ) -> "SingaporeGazetteer":
        from huggingface_hub import hf_hub_download

        local_path = hf_hub_download(repo_id=repo_id, filename=filename)
        return cls.from_json(local_path)

    @lru_cache(maxsize=50000)
    def near(self, words: tuple[str, ...]) -> list[tuple[float, str]]:
        original = " ".join(words)
        candidates = self.index.get(span_key(words), [])
        return sorted(
            (
                (Levenshtein.normalized_similarity(original, c.lower()), c)
                for c in candidates
                if original != c.lower()
            ),
            reverse=True,
        )[:2]

    def inspect(self, text: str) -> tuple[int, list[tuple[float, int, int, str]]]:
        words = list(WORDS.finditer(text))
        hits: list[tuple[int, int]] = []
        edits: list[tuple[float, int, int, str]] = []
        for i in range(len(words)):
            for j in range(i + 1, min(len(words), i + 5) + 1):
                start, end = words[i].start(), words[j - 1].end()
                span = text[start:end].lower()
                tokens = tuple(w[0].lower() for w in words[i:j])
                if span != " ".join(tokens):
                    continue
                if span in self.exact:
                    hits.append((i, j))
                elif len(span) >= 6:
                    for sim, name in self.near(tokens):
                        if sim >= 0.75:
                            edits.append((sim, start, end, name))
        covered = {n for i, j in hits for n in range(i, j)}
        return len(covered), sorted(edits, reverse=True)

    def rerank(
        self,
        beams: Sequence[dict[str, Any]],
        bonus_per_word: float = 0.035,
        max_bonus_words: int = 4,
        min_edit_similarity: float = 0.92,
        min_edit_chars: int = 8,
    ) -> str:
        """Select best beam with a capped lexicon bonus and apply at most one high-precision spelling fix."""
        if not beams:
            return ""
        examined = {b["text"]: self.inspect(b["text"]) for b in beams}
        best = max(
            beams,
            key=lambda b: float(b["score"])
            + bonus_per_word * min(max_bonus_words, examined[b["text"]][0]),
        )["text"]
        edits = examined[best][1]
        if edits:
            sim, start, end, name = edits[0]
            if sim >= min_edit_similarity and min(len(best[start:end]), len(name)) >= min_edit_chars:
                best = best[:start] + name + best[end:]
        return best
