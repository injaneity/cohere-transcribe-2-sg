"""Budget-limited SGD pass over duration-bucketed, audited training data."""

import collections
import hashlib
import json
import math
import pickle
import random
import re
import shutil
import time
from pathlib import Path

import modal

from experiments.r3_mainline_2b.shared import ROOT, audit, pcm
from sg_asr_eval.modal_v3_battle import cache_vol, cohere_image

app = modal.App("sg-r5-nano-train")
image = cohere_image.add_local_file(
    Path(__file__).parents[1] / "r3_mainline_2b/shared.py",
    "/root/experiments/r3_mainline_2b/shared.py",
)
SOURCE = "/cache/checkpoints/cohere-2.0-nano-r2-best"


def augment(wav, rng):
    import numpy as np

    noise = rng.standard_normal(len(wav), dtype=np.float32)
    if rng.random() < 0.5:
        from scipy.fft import next_fast_len

        fft_len = next_fast_len(len(wav), real=True)
        freq = np.fft.rfftfreq(fft_len)
        spectrum = np.fft.rfft(noise, n=fft_len)
        spectrum[0] = 0
        spectrum[1:] /= np.sqrt(freq[1:])
        noise = np.fft.irfft(spectrum, n=fft_len)[: len(wav)].astype(np.float32)
    scale = np.sqrt(np.mean(wav**2) / max(1e-12, np.mean(noise**2)))
    return wav + noise * np.float32(scale * 10 ** (-rng.uniform(3, 15) / 20))


@app.function(
    image=image,
    gpu="H100",
    cpu=(4, 6),
    memory=(32768, 49152),
    timeout=1430,
    retries=0,
    volumes={"/cache": cache_vol},
)
def train():
    import numpy as np
    import torch
    from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor

    started = time.monotonic()
    torch.set_float32_matmul_precision("high")
    torch.set_num_threads(3)
    torch.manual_seed(322)
    rng = random.Random(322)
    nr = np.random.default_rng(322)
    ban, blocked, keys = audit()
    rows = []
    seen = set()
    counts = collections.Counter()
    sources = {}
    with (ROOT / "teacher.pkl").open("rb") as f:
        teacher = pickle.load(f)

    def append(r, sig):
        if sig in ban or keys(r["text"]) & blocked:
            counts["audit_excluded"] += 1
            return
        if sig in seen:
            counts["duplicates"] += 1
            return
        seen.add(sig)
        rows.append(r)

    for r in teacher:
        assert r["tag"] in {f"ASR-PART{k}-Train" for k in (1, 3, 6)}
        if keys(r["verbatim_text"]) & blocked:
            counts["audit_excluded"] += 1
            continue
        append(
            {
                "audio": r["audio"],
                "samples": len(r["audio"]),
                "mode": "clean",
                "text": r["clean_text"],
                "part": "clean",
            },
            hashlib.sha256(pcm(r["audio"])).hexdigest(),
        )
    del teacher
    for k in range(1, 7):
        local = Path("/tmp") / f"p{k}.pcm"
        shutil.copyfile(ROOT / local.name, local)
        sources[k] = np.memmap(local, mode="r", dtype="<i2")
        manifest = json.loads((ROOT / f"p{k}.json").read_text())
        for r in manifest["rows"]:
            append(r, r["sha"])
    short = json.loads((ROOT / "short.json").read_text())
    for r in short["rows"]:
        append(r, r["sha"])
    for i in range(300):
        wav = nr.normal(
            0, nr.choice([0, 0.0002, 0.001]), int(nr.uniform(1, 4) * 16000)
        ).astype(np.float32)
        append(
            {
                "audio": wav,
                "samples": len(wav),
                "mode": "clean" if i % 2 else "verbatim",
                "text": "",
                "part": "silence",
            },
            hashlib.sha256(pcm(wav)).hexdigest(),
        )
    print("manifest", len(rows), counts, flush=True)

    def get_audio(r):
        if "audio" in r:
            return r["audio"]
        off = r["offset"] // 2
        return sources[r["part"]][off : off + r["samples"]].astype(np.float32) / 32767

    proc = AutoProcessor.from_pretrained(SOURCE)
    model = AutoModelForSpeechSeq2Seq.from_pretrained(
        SOURCE, dtype=torch.float32, device_map="cuda"
    )
    model.train()
    assert (
        len(model.model.encoder.layers) == 24 and len(model.model.decoder.layers) == 4
    )
    model.model.encoder.subsampler.eval()
    model.alignment_head.eval()
    assert len(rows) == 76927 and counts["audit_excluded"] == 0
    assert all(r.get("parent_sha") not in ban for r in rows)
    out = Path("/cache/r5_nano_final")
    out.mkdir(exist_ok=True)
    groups = collections.defaultdict(list)
    for name, p in model.named_parameters():
        if "alignment_head" in name or "subsampler" in name:
            p.requires_grad_(False)
            continue
        layer = re.search(r"encoder.layers\.(\d+)", name)
        lr = (
            2e-5
            if layer and int(layer[1]) >= 6
            else 6e-6
            if "encoder" in name
            else 4e-5
        )
        groups[lr].append(p)
    opt = torch.optim.AdamW(
        [{"params": v, "lr": k} for k, v in groups.items()], fused=True
    )
    params = [p for v in groups.values() for p in v]
    assert model.get_input_embeddings().weight.requires_grad
    assert model.get_output_embeddings().weight.requires_grad
    assert all(not p.requires_grad for p in model.alignment_head.parameters())
    print(
        "Trainable parameters by LR",
        {lr: sum(p.numel() for p in group) for lr, group in groups.items()},
        flush=True,
    )
    ids = list(range(len(rows)))
    rng.shuffle(ids)
    batches = []
    for start in range(0, len(ids), 1024):
        window = sorted(ids[start : start + 1024], key=lambda i: rows[i]["samples"])
        while window:
            n = min(110, max(3, 640 * 16000 // rows[window[-1]]["samples"]))
            batches.append(window[-n:])
            del window[-n:]
    rng.shuffle(batches)
    history = []
    exposures = collections.Counter()
    visited = set()
    prompts = {mode: proc.apply_transcription_request(
        [np.zeros(16000, dtype=np.float32)], language=[None], transcript_mode=[mode]
    ).decoder_input_ids[0].tolist() for mode in ("clean", "verbatim")}
    extractor = proc.feature_extractor
    pad = torch.nn.utils.rnn.pad_sequence
    for step, batch in enumerate(batches, 1):
        examples = [rows[i] for i in batch]
        targets = proc.tokenizer([r["text"] for r in examples], add_special_tokens=False).input_ids
        pairs = [(r, t[:1024]) for r, t in zip(examples, targets, strict=True)]
        counts["over_target_limit"] += sum(len(t) > 1024 for t in targets)
        wavs = [torch.from_numpy(get_audio(r)) for r in examples]
        lengths = torch.tensor([len(w) for w in wavs], device="cuda")
        wave = pad(wavs, batch_first=True).cuda()
        valid = torch.arange(wave.shape[1], device="cuda")[None, :] < lengths[:, None]
        noise = torch.randn_like(wave)
        pink_ids = []
        snr_gain = []
        for j, r in enumerate(examples):
            gain = 0.0
            if r["part"] != "silence" and rng.random() < 0.28:
                gain = 10 ** (-rng.uniform(3, 15) / 20)
                if rng.random() < 0.5:
                    pink_ids.append(j)
            snr_gain.append(gain)
            visited.add(id(r))
            exposures[str("short" if "parent_sha" in r else r["part"])] += 1
        if pink_ids:
            fft_size = 1 << (wave.shape[1] - 1).bit_length()
            spectrum = torch.fft.rfft(noise[pink_ids], n=fft_size)
            freq = torch.fft.rfftfreq(fft_size, device="cuda")
            spectrum[:, 0] = 0
            spectrum[:, 1:] *= freq[1:].rsqrt()
            noise[pink_ids] = torch.fft.irfft(spectrum, n=fft_size)[:, :wave.shape[1]]
        noise *= valid
        scale = (wave.square().sum(1) / noise.square().sum(1).clamp_min(1e-12)).sqrt()
        wave += noise * (torch.tensor(snr_gain, device="cuda") * scale)[:, None]
        wave += torch.randn_like(wave) * extractor.dither * valid
        wave = torch.cat([wave[:, :1], wave[:, 1:] - extractor.preemphasis * wave[:, :-1]], 1) * valid
        features = extractor._torch_extract_fbank_features(wave, device="cuda")
        frame_lengths = lengths // extractor.hop_length
        attention = torch.arange(features.shape[1], device="cuda")[None, :] < frame_lengths[:, None]
        mask = attention[:, :, None]
        avg = (features * mask).sum(1) / frame_lengths[:, None]
        centered = features - avg[:, None, :]
        sd = ((centered.square() * mask).sum(1) / (frame_lengths - 1)[:, None]).sqrt()
        features = centered / (sd[:, None, :] + 1e-5) * mask
        for j, r in enumerate(examples):
            if r["part"] == "silence" or rng.random() >= 0.5:
                continue
            frames = len(wavs[j]) // extractor.hop_length
            for _ in range(2):
                width = rng.randint(10, 18)
                pos = rng.randint(0, features.shape[-1] - width)
                features[j, :frames, pos : pos + width] = 0
                width = rng.randint(0, int(0.09 * frames))
                pos = rng.randint(0, frames - width)
                features[j, pos : pos + width] = 0
        ds, ls = [], []
        for prompt, (_, target) in zip(
            [prompts[r["mode"]] for r in examples], pairs, strict=True
        ):
            ds.append(torch.tensor(prompt + target))
            ls.append(
                torch.tensor(
                    [-100] * (len(prompt) - 1) + target + [proc.tokenizer.eos_token_id]
                )
            )
        pad = torch.nn.utils.rnn.pad_sequence
        with torch.autocast("cuda", dtype=torch.bfloat16):
            loss = model(
                input_features=features.cuda(),
                attention_mask=attention,
                decoder_input_ids=pad(
                    ds, batch_first=True, padding_value=proc.tokenizer.pad_token_id
                ).cuda(),
                decoder_attention_mask=pad(
                    [torch.ones_like(d) for d in ds], batch_first=True
                ).cuda(),
                labels=pad(ls, batch_first=True, padding_value=-100).cuda(),
                use_cache=False,
            ).loss
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(params, 1.0, error_if_nonfinite=True)
        progress = step / len(batches)
        for g, lr in zip(opt.param_groups, groups, strict=True):
            g["lr"] = (
                lr
                * min(1, step / 40)
                * (0.15 + 0.85 * (1 + math.cos(math.pi * min(1, progress))) / 2)
            )
        opt.step()
        opt.zero_grad(set_to_none=True)
        if step == 1 or step % 25 == 0:
            history.append(
                {
                    "step": step,
                    "loss": float(loss.detach()),
                    "grad_norm": float(norm),
                    "elapsed": time.monotonic() - started,
                    "examples": sum(exposures.values()),
                }
            )
            print(history[-1], flush=True)
        if step % 1000 == 0:
            checkpoint = out / f"step-{step}"
            model.save_pretrained(checkpoint)
            proc.save_pretrained(checkpoint)
            shutil.copytree(Path(SOURCE) / "alignment_tokenizer", checkpoint / "alignment_tokenizer", dirs_exist_ok=True)
            (checkpoint / "history.json").write_text(json.dumps(history))
            cache_vol.commit()
            print("Committed", checkpoint, flush=True)
    assert len(visited) == len(rows)
    path = out / "final"
    for name, param in model.named_parameters():
        if "alignment_head" not in name:
            param.data = param.data.to(torch.bfloat16)
    model.save_pretrained(path)
    proc.save_pretrained(path)
    shutil.copytree(Path(SOURCE) / "alignment_tokenizer", path / "alignment_tokenizer", dirs_exist_ok=True)
    result = {
        "steps": step,
        "wall_sec": time.monotonic() - started,
        "history": history,
        "exposures": exposures,
        "unique_examples_presented": len(visited),
        "counts": counts,
        "checkpoint": str(path),
        "prepared": len(rows),
    }
    (out / "training.json").write_text(json.dumps(result))
    cache_vol.commit()
    return result


@app.local_entrypoint()
def main():
    Path(__file__).with_name("training.json").write_text(
        json.dumps(train.remote())
    )
