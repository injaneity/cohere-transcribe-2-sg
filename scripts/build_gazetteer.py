"""Read only the answer column using HTTP ranges on pinned Part 2 training shards."""

import io
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import sleep

import pyarrow.parquet as pq
import requests
from huggingface_hub import HfApi, get_token, hf_hub_url

REPO = "MERaLiON/Multitask-National-Speech-Corpus-v1"
REV = "d169debbce4a2dc07f7293360d3eed33c06793b9"
ROOT = Path(__file__).parent


class RangeFile(io.RawIOBase):
    def __init__(self, path, size):
        self.url = hf_hub_url(REPO, path, repo_type="dataset", revision=REV)
        self.size = size
        self.pos = 0
        self.session = requests.Session()

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = (0, self.pos, self.size)[whence] + offset
        return self.pos

    def read(self, n=-1):
        end = self.size if n < 0 else min(self.size, self.pos + n)
        if end <= self.pos:
            return b""
        headers = {"Range": f"bytes={self.pos}-{end - 1}"}
        if get_token():
            headers["Authorization"] = "Bearer " + get_token()
        for attempt in range(5):
            try:
                res = self.session.get(
                    self.url,
                    params={"range": f"{self.pos}-{end}"},
                    headers=headers,
                    timeout=45,
                )
                res.raise_for_status()
                assert res.status_code == 206 and len(res.content) == end - self.pos
                self.pos = end
                return res.content
            except (requests.RequestException, AssertionError):
                if attempt == 4:
                    raise
                sleep(2**attempt)


def extract(file):
    f = RangeFile(file.path, file.size)
    spans = Counter()
    count = 0
    try:
        for batch in pq.ParquetFile(f).iter_batches(columns=["answer"]):
            for s in batch.column(0).to_pylist():
                count += 1
                for m in re.finditer(
                    r"\b[A-Z][A-Za-z'-]*(?: +[A-Z][A-Za-z'-]*){0,5}\b", s
                ):
                    name = m[0].strip()
                    if (
                        len(name) >= 3
                        and (m.start() > 0 or " " in name)
                        and " I " not in " " + name + " "
                    ):
                        spans[name] += 1
    finally:
        f.session.close()
    return file.path, count, spans


if __name__ == "__main__":
    files = sorted(
        HfApi().list_repo_tree(
            REPO, path_in_repo="ASR-PART2-Train", repo_type="dataset", revision=REV
        ),
        key=lambda f: f.path,
    )
    files = [f for f in files if f.path.endswith(".parquet")][:60]
    counts = Counter()
    shards = {}
    with ThreadPoolExecutor(max_workers=12) as pool:
        for path, n, c in pool.map(extract, files):
            counts.update(c)
            shards[path] = n
            print(len(shards), sum(shards.values()), flush=True)
    counts.update(["MRT", "HDB", "CPF", "PIE", "AYE", "CTE", "ECP"])
    (ROOT / "gazetteer.json").write_text(
        json.dumps(
            {"repo": REPO, "revision": REV, "shards": shards, "counts": counts},
            sort_keys=True,
        )
    )
