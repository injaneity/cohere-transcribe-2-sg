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
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import modal

from experiments.r3_mainline_2b.shared import ROOT, audit, pcm
from sg_asr_eval.modal_v3_battle import cache_vol, cohere_image

app = modal.App("sg-r5-2b-final-train")
image = cohere_image.add_local_file(
    Path(__file__).parent.parent / "r3_mainline_2b/shared.py",
    "/root/experiments/r3_mainline_2b/shared.py",
)
SOURCE = "/cache/r4_2b_champion/soup75"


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
    timeout=2050,
    retries=0,
    volumes={"/cache": cache_vol},
)
def train():
    import numpy as np
    import torch
    from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor

    started = time.monotonic()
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
    model.gradient_checkpointing_enable(
        gradient_checkpointing_kwargs={"use_reentrant": False}
    )
    model.train()
    groups = collections.defaultdict(list)
    for name, p in model.named_parameters():
        if "alignment_head" in name or "subsampler" in name:
            p.requires_grad_(False)
            continue
        layer = re.search(r"encoder.layers\.(\d+)", name)
        lr = (
            8e-6
            if layer and int(layer[1]) >= 12
            else 2.5e-6
            if "encoder" in name
            else 1.8e-5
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
    # Let rare CS crops and non-Mandarin Part 4 speech recur across the shuffled pass.
    ids.extend(
        i
        for i, r in enumerate(rows)
        if "parent_sha" in r
        or (
            r["part"] == 4
            and not re.search(r"[\u4e00-\u9fff]", r["text"])
            and rng.random() < 0.25
        )
    )
    rng.shuffle(ids)
    batches = []
    for start in range(0, len(ids), 384):
        window = sorted(ids[start : start + 384], key=lambda i: rows[i]["samples"])
        while window:
            n = min(48, max(3, 250 * 16000 // rows[window[-1]]["samples"]))
            batches.append(window[-n:])
            del window[-n:]
    rng.shuffle(batches)
    # Reconstruct the seeded R3B order before modifying any batches.
    previous = json.loads((ROOT / "training.json").read_text())
    assert len(rows) == previous["prepared"] == 76927
    assert counts["audit_excluded"] == 0
    previous_ids = {i for batch in batches[: previous["steps"]] for i in batch}
    # Token-ineligible rows never contributed gradients in either run.
    used = {
        i
        for i in previous_ids
        if len(proc.tokenizer(rows[i]["text"], add_special_tokens=False).input_ids)
        <= 1024
    }
    assert len(used) == previous["unique_examples_presented"] == 39609
    new_ids = set(range(len(rows))) - used
    assert len(new_ids) == 37318
    clean = [i for i, r in enumerate(rows) if r["part"] == "clean"]
    silence = [i for i, r in enumerate(rows) if r["part"] == "silence"]
    crops = [i for i, r in enumerate(rows) if "parent_sha" in r]
    assert len(clean) == 3200 and len(crops) >= 2000
    ids = sorted(new_ids - set(clean) - set(silence))
    ids += silence + rng.sample(crops, 2000)
    rng.shuffle(ids)
    rng.shuffle(clean)
    anchors = clean * 2
    mixed = []
    for start in range(0, len(ids), 384):
        end = min(start + 384, len(ids))
        mixed.extend(ids[start:end])
        mixed.extend(
            anchors[start * len(anchors) // len(ids) : end * len(anchors) // len(ids)]
        )
    ids = mixed
    batches = []
    for start in range(0, len(ids), 768):
        window = sorted(ids[start : start + 768], key=lambda i: rows[i]["samples"])
        while window:
            n = min(120, max(3, 650 * 16000 // rows[window[-1]]["samples"]))
            batches.append(window[-n:])
            del window[-n:]
    row_index = {id(row): i for i, row in enumerate(rows)}
    print("epoch", len(batches), "steps", len(ids), "presentations", flush=True)
    history = []
    exposures = collections.Counter()
    visited = set()

    def snapshot(label, step):
        out = Path("/cache/r5_2b_final")
        path = out / label
        state = {
            name: value.detach().to(
                device="cpu",
                dtype=torch.bfloat16
                if value.is_floating_point() and "alignment_head" not in name
                else value.dtype,
            )
            for name, value in model.state_dict().items()
        }
        model.save_pretrained(path, state_dict=state)
        proc.save_pretrained(path)
        shutil.copytree(
            Path(SOURCE) / "alignment_tokenizer",
            path / "alignment_tokenizer",
            dirs_exist_ok=True,
        )
        result = {
            "steps": step,
            "new_examples_seen": sum(row_index[i] in new_ids for i in visited),
            "unseen_pool": len(new_ids),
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

    def prepare_batch(batch):
        examples = [rows[i] for i in batch]
        pairs = [
            (r, proc.tokenizer(r["text"], add_special_tokens=False).input_ids)
            for r in examples
        ]
        truncated = sum(len(t) > 1024 for r, t in pairs)
        pairs = [(r, t[:1024]) for r, t in pairs]
        assert pairs
        wavs = []
        for r, _ in pairs:
            w = get_audio(r)
            wavs.append(
                augment(w, nr) if r["part"] != "silence" and rng.random() < 0.28 else w
            )
        x = proc.apply_transcription_request(
            wavs,
            language=[None] * len(wavs),
            transcript_mode=[r["mode"] for r, _ in pairs],
        )
        features = x.input_features
        for j, (r, _) in enumerate(pairs):
            if r["part"] == "silence" or rng.random() >= 0.5:
                continue
            frames = int(x.attention_mask[j].sum())
            for _ in range(2):
                width = rng.randint(10, 18)
                pos = rng.randint(0, features.shape[-1] - width)
                features[j, :frames, pos : pos + width] = 0
                width = rng.randint(0, int(0.09 * frames))
                pos = rng.randint(0, frames - width)
                features[j, pos : pos + width] = 0
        ds, ls = [], []
        for prompt, (_, target) in zip(
            x.decoder_input_ids.tolist(), pairs, strict=True
        ):
            ds.append(torch.tensor(prompt + target))
            ls.append(
                torch.tensor(
                    [-100] * (len(prompt) - 1) + target + [proc.tokenizer.eos_token_id]
                )
            )
        return features, x.attention_mask, ds, ls, truncated

    executor = ThreadPoolExecutor(max_workers=1)
    prepared = executor.submit(prepare_batch, batches[0])
    pad = torch.nn.utils.rnn.pad_sequence
    for step in range(1, len(batches) + 1):
        features, mask, ds, ls, truncated = prepared.result()
        counts["targets_truncated"] += truncated
        for i in batches[step - 1]:
            r = rows[i]
            visited.add(id(r))
            exposures[str("short" if "parent_sha" in r else r["part"])] += 1
        if step < len(batches):
            prepared = executor.submit(prepare_batch, batches[step])
        with torch.autocast("cuda", dtype=torch.bfloat16):
            loss = model(
                input_features=features.cuda(),
                attention_mask=mask.cuda(),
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
        warmup = math.ceil(0.05 * len(batches))
        progress = max(0, step - warmup) / (len(batches) - warmup)
        for g, lr in zip(opt.param_groups, groups, strict=True):
            g["lr"] = (
                lr * min(1, step / warmup) * (1 + math.cos(math.pi * progress)) / 2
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
        if step % 600 == 0:
            snapshot(f"step_{step}", step)
    assert len({row_index[i] for i in visited} & new_ids) == 37318
    assert exposures["clean"] == 6400
    return snapshot("final", step)


@app.local_entrypoint()
def main():
    result = train.remote()
    Path(__file__).with_name("training.json").write_text(json.dumps(result))
