"""Cohere Transcribe 2.0 (Singapore Edition) — 2B & 450M Nano inference and evaluation utilities."""

from .gazetteer import SingaporeGazetteer
from .inference import (
    DEFAULT_MODEL_2B,
    DEFAULT_MODEL_NANO,
    SingaporeTranscriber,
    transcribe,
)
from .metrics import detect_hallucination, score_utterance
from .normalizers import (
    CohereStandardNormalizer,
    SinglishTextNormalizer,
    mixed_tokenize,
)

__all__ = [
    "DEFAULT_MODEL_2B",
    "DEFAULT_MODEL_NANO",
    "SingaporeTranscriber",
    "SingaporeGazetteer",
    "transcribe",
    "CohereStandardNormalizer",
    "SinglishTextNormalizer",
    "mixed_tokenize",
    "detect_hallucination",
    "score_utterance",
]
