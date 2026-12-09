import json
import pickle
import time
from pathlib import Path

import modal

from sg_asr_eval.modal_v3_battle import cache_vol, cohere_image

app = modal.App("sg-r5-2b-final-decode")
ROOT = Path(__file__).parent
CACHE = Path("/cache/r5_2b_final")


def beams(model, proc, rows, mode, fallback):
    import torch

    inp = proc.apply_transcription_request(
        [r["audio"] for r in rows], language=None, transcript_mode=mode
    )
    ix = inp.pop("audio_chunk_index")
    with torch.inference_mode():
        gen = model.generate(
            **inp.to(model.device, dtype=model.dtype),
            num_beams=3,
            num_return_sequences=3,
            return_dict_in_generate=True,
            output_scores=True,
            max_new_tokens=768 if fallback else 1024,
            no_repeat_ngram_size=6 if fallback else 8,
            repetition_penalty=1.15 if fallback else 1.0,
        )
    seq = gen.sequences.cpu()
    scores = gen.sequences_scores.cpu().tolist()
    out = []
    for i in range(len(rows)):
        chunks = [j for j, (sample, _) in enumerate(ix) if sample == i]
        paths = [(0.0, [])]
        for j in chunks:
            paths = sorted(
                [
                    (s + scores[j * 3 + k], ids + [j * 3 + k])
                    for s, ids in paths
                    for k in range(3)
                ],
                key=lambda p: -p[0],
            )[:3]
        choices = []
        for s, ids in paths:
            vals = proc.decode(
                seq[ids],
                skip_special_tokens=True,
                audio_chunk_index=[(0, ix[j][1]) for j in chunks],
            )
            choices.append(
                {
                    "text": vals if isinstance(vals, str) else vals[0],
                    "score": s / len(chunks),
                    "chunk_scores": [scores[n] for n in ids],
                }
            )
        out.append(choices)
    return out


@app.function(
    image=cohere_image,
    gpu="L40S",
    cpu=3,
    memory=20000,
    volumes={"/cache": cache_vol},
    timeout=185,
    retries=0,
)
def run(size):
    import torch
    from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor

    from sg_asr_eval.metrics import detect_hallucination
    from sg_asr_eval.normalizers import SinglishTextNormalizer, mixed_tokenize

    assert size in {"final", "soup50", "stage50", "stage65"}
    source = CACHE / size
    model = AutoModelForSpeechSeq2Seq.from_pretrained(
        source, dtype=torch.bfloat16, device_map="cuda"
    ).eval()
    proc = AutoProcessor.from_pretrained(source)
    with open("/cache/sg_eval_bundle_v2.pkl", "rb") as f:
        data = [
            {k: r[k] for k in ("sample_id", "audio", "duration_sec", "split")}
            for r in pickle.load(f)
        ]
    output = {}
    for mode in ("verbatim", "clean"):
        rows = sorted(
            [r for r in data if mode == "verbatim" or r["split"] == "sg_real_media"],
            key=lambda r: r["duration_sec"],
        )
        assert len(rows) == (582 if mode == "verbatim" else 92)
        norm = SinglishTextNormalizer(mode)
        output[mode] = {}
        for i in range(0, len(rows), 12):
            batch = rows[i : i + 12]
            t = time.monotonic()
            primary = beams(model, proc, batch, mode, False)
            latency = (time.monotonic() - t) / len(batch)
            for row, b in zip(batch, primary, strict=True):
                tokens = mixed_tokenize(norm(b[0]["text"]))
                flag = (
                    len(tokens) > max(25, 5.5 * row["duration_sec"] + 10)
                    or detect_hallucination([], tokens)[0]
                )
                t = time.monotonic()
                fb = beams(model, proc, [row], mode, True)[0] if flag else None
                output[mode][row["sample_id"]] = {
                    "primary": b,
                    "fallback": fb,
                    "seconds": latency + time.monotonic() - t,
                }
    CACHE.mkdir(exist_ok=True)
    (CACHE / f"nbest_{size}.json").write_text(json.dumps(output, ensure_ascii=False))
    cache_vol.commit()
    return output


@app.local_entrypoint()
def main(size: str = "final"):
    (ROOT / f"nbest_{size}.json").write_text(
        json.dumps(run.remote(size), ensure_ascii=False)
    )
