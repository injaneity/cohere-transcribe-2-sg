"""Command-line interface for Cohere Transcribe 2.0 (Singapore Edition)."""

from __future__ import annotations

import argparse
import json
import sys

from .inference import DEFAULT_MODEL_2B, DEFAULT_MODEL_NANO, SingaporeTranscriber


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cohere-transcribe-sg",
        description="Transcribe Singaporean English, Singlish, and code-switching audio.",
    )
    parser.add_argument("audio", nargs="+", help="Path(s) to audio files (.wav, .flac, .mp3, etc.)")
    parser.add_argument("--nano", action="store_true", help="Use the 450M Nano model instead of 2B")
    parser.add_argument("--model", default=None, help="Override Hugging Face model ID or local path")
    parser.add_argument(
        "--mode",
        choices=("clean", "verbatim"),
        default="clean",
        help="clean for punctuated/dictation output, verbatim for filler-preserving ASR (default: clean)",
    )
    parser.add_argument(
        "--gazetteer",
        action="store_true",
        help="Enable 1.7 ms zero-LLM Singapore entity N-best reranking (Method A)",
    )
    parser.add_argument("--beams", type=int, default=3, help="Beam width (default: 3)")
    parser.add_argument("--json", action="store_true", help="Print JSON output with beams and metadata")
    args = parser.parse_args(argv)

    model_id = args.model or (DEFAULT_MODEL_NANO if args.nano else DEFAULT_MODEL_2B)
    transcriber = SingaporeTranscriber(model_id=model_id, use_gazetteer=args.gazetteer)

    for path in args.audio:
        res = transcriber.transcribe(
            path,
            mode=args.mode,
            num_beams=args.beams,
            return_beams=args.json,
        )
        if args.json:
            print(json.dumps({"file": path, **res}, ensure_ascii=False))
        else:
            if len(args.audio) > 1:
                print(f"[{path}] {res}")
            else:
                print(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
