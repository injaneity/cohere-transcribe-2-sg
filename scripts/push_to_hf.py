#!/usr/bin/env python3
"""Push promoted checkpoints directly from Modal volume `sg-asr-eval-cache` to Hugging Face Hub.

Usage:
    HF_TOKEN="$(cat /path/to/token)" modal run scripts/push_to_hf.py
"""

from __future__ import annotations

import os
from pathlib import Path

import modal

app = modal.App("sg-asr-push-to-hf")
cache_vol = modal.Volume.from_name("sg-asr-eval-cache", create_if_missing=False)
image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install("huggingface_hub>=0.25", "hf-transfer>=0.1.8")
    .env({"HF_HUB_ENABLE_HF_TRANSFER": "1"})
)


@app.function(
    image=image,
    cpu=4,
    memory=8192,
    timeout=900,
    volumes={"/cache": cache_vol},
)
def upload_checkpoint(
    remote_dir: str,
    repo_id: str,
    hf_token: str,
    readme_text: str,
    license_text: str,
    extra_files: dict[str, bytes],
) -> dict:
    from huggingface_hub import HfApi

    api = HfApi(token=hf_token)
    api.create_repo(repo_id=repo_id, repo_type="model", exist_ok=True, private=False)

    src = Path(remote_dir)
    assert src.is_dir(), f"Missing checkpoint directory: {src}"

    # Upload all model checkpoint files (safetensors, config, tokenizer, alignment_tokenizer)
    api.upload_folder(
        folder_path=str(src),
        repo_id=repo_id,
        repo_type="model",
        commit_message="Upload promoted Apache-2.0 Singapore ASR checkpoint",
    )

    # Upload model card, LICENSE, charts, and optional SG gazetteer
    api.upload_file(
        path_or_fileobj=readme_text.encode("utf-8"),
        path_in_repo="README.md",
        repo_id=repo_id,
        repo_type="model",
        commit_message="Add model card",
    )
    api.upload_file(
        path_or_fileobj=license_text.encode("utf-8"),
        path_in_repo="LICENSE",
        repo_id=repo_id,
        repo_type="model",
        commit_message="Add Apache-2.0 license",
    )
    for rel_path, blob in extra_files.items():
        api.upload_file(
            path_or_fileobj=blob,
            path_in_repo=rel_path,
            repo_id=repo_id,
            repo_type="model",
            commit_message=f"Add {rel_path}",
        )

    files = sorted(api.list_repo_files(repo_id=repo_id, repo_type="model"))
    return {"repo_id": repo_id, "url": f"https://huggingface.co/{repo_id}", "files": files}


@app.local_entrypoint()
def main(
    readme_2b: str = "release/hf_cards/README_2b.md",
    readme_nano: str = "release/hf_cards/README_nano.md",
    license_path: str = "release/cohere-transcribe-2-sg/LICENSE",
    charts_dir: str = "release/cohere-transcribe-2-sg/assets",
    gazetteer_path: str = "experiments/r3_decode_rescore/gazetteer.json",
    repo_2b: str = "injaneity/cohere-transcribe-2.0-sg",
    repo_nano: str = "injaneity/cohere-transcribe-2.0-nano-sg",
):
    token = os.environ.get("HF_TOKEN", "").strip()
    assert token, "HF_TOKEN env var is required"

    license_text = Path(license_path).read_text(encoding="utf-8")
    extra_files: dict[str, bytes] = {}
    for p in sorted(Path(charts_dir).glob("*.png")):
        extra_files[f"assets/{p.name}"] = p.read_bytes()
    if Path(gazetteer_path).exists():
        extra_files["sg_gazetteer.json"] = Path(gazetteer_path).read_bytes()

    h2b = upload_checkpoint.spawn(
        remote_dir="/cache/checkpoints/cohere-2.0-r3-best",
        repo_id=repo_2b,
        hf_token=token,
        readme_text=Path(readme_2b).read_text(encoding="utf-8"),
        license_text=license_text,
        extra_files=extra_files,
    )
    hnano = upload_checkpoint.spawn(
        remote_dir="/cache/checkpoints/cohere-2.0-nano-r3-best",
        repo_id=repo_nano,
        hf_token=token,
        readme_text=Path(readme_nano).read_text(encoding="utf-8"),
        license_text=license_text,
        extra_files=extra_files,
    )
    res_2b = h2b.get()
    res_nano = hnano.get()
    print("2B uploaded:", res_2b["url"], f"({len(res_2b['files'])} files)")
    for f in res_2b["files"]:
        print("  ", f)
    print("Nano uploaded:", res_nano["url"], f"({len(res_nano['files'])} files)")
    for f in res_nano["files"]:
        print("  ", f)
