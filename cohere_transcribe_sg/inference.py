"""Drop-in inference wrapper for Cohere Transcribe 2.0 (Singapore Edition)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

import librosa
import numpy as np
import soundfile as sf
import torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor

from .gazetteer import SingaporeGazetteer
from .metrics import detect_hallucination
from .normalizers import SinglishTextNormalizer, mixed_tokenize

DEFAULT_MODEL_2B = "injaneity/cohere-transcribe-2.0-sg"
DEFAULT_MODEL_NANO = "injaneity/cohere-transcribe-2.0-nano-sg"


def load_audio_16k(audio: str | Path | np.ndarray, sample_rate: int = 16000) -> np.ndarray:
    """Load an audio file or resample an array to mono 16 kHz float32."""
    if isinstance(audio, (str, Path)):
        wav, sr = sf.read(str(audio), dtype="float32", always_2d=False)
        if wav.ndim == 2:
            wav = wav.mean(axis=1)
        if sr != 16000:
            wav = librosa.resample(wav, orig_sr=sr, target_sr=16000)
        return np.asarray(wav, dtype=np.float32)
    wav = np.asarray(audio, dtype=np.float32)
    if wav.ndim == 2:
        wav = wav.mean(axis=1)
    if sample_rate != 16000:
        wav = librosa.resample(wav, orig_sr=sample_rate, target_sr=16000)
    return wav


class SingaporeTranscriber:
    """Cohere Transcribe 2.0 SG runner with blind 3-beam decoding and optional SG entity reranking."""

    def __init__(
        self,
        model_id: str = DEFAULT_MODEL_2B,
        device: str | None = None,
        dtype: torch.dtype | None = None,
        use_gazetteer: bool = False,
        gazetteer_path: str | Path | None = None,
    ):
        self.model_id = model_id
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        if dtype is None:
            dtype = torch.bfloat16 if self.device.startswith("cuda") else torch.float32
        self.dtype = dtype

        self.processor = AutoProcessor.from_pretrained(model_id)
        self.model = AutoModelForSpeechSeq2Seq.from_pretrained(
            model_id,
            dtype=dtype,
            device_map=self.device if self.device.startswith("cuda") else None,
        ).eval()
        if not self.device.startswith("cuda"):
            self.model.to(self.device)

        self.gazetteer: SingaporeGazetteer | None = None
        if gazetteer_path is not None:
            self.gazetteer = SingaporeGazetteer.from_json(gazetteer_path)
        elif use_gazetteer:
            self.gazetteer = SingaporeGazetteer.from_hub(repo_id=model_id)

    def _decode_beams(
        self,
        wavs: list[np.ndarray],
        mode: Literal["clean", "verbatim"],
        language: str | None,
        num_beams: int,
        fallback: bool,
    ) -> list[list[dict[str, Any]]]:
        inputs = self.processor.apply_transcription_request(
            wavs,
            language=language,
            transcript_mode=mode,
        )
        chunk_index = inputs.pop("audio_chunk_index", None)
        if chunk_index is None:
            chunk_index = [(i, 0) for i in range(len(wavs))]

        model_inputs = {
            k: v.to(self.model.device, dtype=self.model.dtype) if torch.is_floating_point(v) else v.to(self.model.device)
            for k, v in inputs.items()
        }
        with torch.inference_mode():
            gen = self.model.generate(
                **model_inputs,
                num_beams=num_beams,
                num_return_sequences=num_beams,
                return_dict_in_generate=True,
                output_scores=True,
                max_new_tokens=768 if fallback else 1024,
                no_repeat_ngram_size=6 if fallback else 8,
                repetition_penalty=1.15 if fallback else 1.0,
            )

        seq = gen.sequences.cpu()
        scores = (
            gen.sequences_scores.cpu().tolist()
            if getattr(gen, "sequences_scores", None) is not None
            else [0.0] * len(seq)
        )

        out: list[list[dict[str, Any]]] = []
        for i in range(len(wavs)):
            chunks = [j for j, (sample, _) in enumerate(chunk_index) if sample == i]
            paths: list[tuple[float, list[int]]] = [(0.0, [])]
            for j in chunks:
                paths = sorted(
                    [
                        (s + scores[j * num_beams + k], ids + [j * num_beams + k])
                        for s, ids in paths
                        for k in range(num_beams)
                    ],
                    key=lambda p: -p[0],
                )[:num_beams]

            choices: list[dict[str, Any]] = []
            for s, ids in paths:
                decoded = self.processor.decode(
                    seq[ids],
                    skip_special_tokens=True,
                    audio_chunk_index=[(0, chunk_index[j][1]) for j in chunks],
                )
                text = decoded if isinstance(decoded, str) else decoded[0]
                choices.append(
                    {
                        "text": text,
                        "score": s / max(1, len(chunks)),
                    }
                )
            out.append(choices)
        return out

    def transcribe(
        self,
        audio: str | Path | np.ndarray,
        sample_rate: int = 16000,
        mode: Literal["clean", "verbatim"] = "clean",
        language: str | None = None,
        num_beams: int = 3,
        blind_guard: bool = True,
        return_beams: bool = False,
    ) -> str | dict[str, Any]:
        """Transcribe an audio clip using blind 8-gram 3-beam search and optional SG lexicon reranking."""
        wav = load_audio_16k(audio, sample_rate=sample_rate)
        duration_sec = len(wav) / 16000.0
        beams = self._decode_beams([wav], mode=mode, language=language, num_beams=num_beams, fallback=False)[0]

        used_fallback = False
        if blind_guard and beams:
            norm = SinglishTextNormalizer(mode=mode)
            tokens = mixed_tokenize(norm(beams[0]["text"]))
            flagged = (
                len(tokens) > max(25, 5.5 * duration_sec + 10)
                or detect_hallucination([], tokens)[0]
            )
            if flagged:
                beams = self._decode_beams([wav], mode=mode, language=language, num_beams=num_beams, fallback=True)[0]
                used_fallback = True

        if self.gazetteer is not None and beams:
            text = self.gazetteer.rerank(beams)
        else:
            text = beams[0]["text"] if beams else ""

        if return_beams:
            return {
                "text": text,
                "beams": beams,
                "used_fallback": used_fallback,
                "duration_sec": duration_sec,
            }
        return text


def transcribe(
    audio: str | Path | np.ndarray,
    model_id: str = DEFAULT_MODEL_2B,
    mode: Literal["clean", "verbatim"] = "clean",
    use_gazetteer: bool = False,
    **kwargs: Any,
) -> str | dict[str, Any]:
    """One-liner helper to load a model and transcribe a single audio file."""
    runner = SingaporeTranscriber(model_id=model_id, use_gazetteer=use_gazetteer)
    return runner.transcribe(audio, mode=mode, **kwargs)
