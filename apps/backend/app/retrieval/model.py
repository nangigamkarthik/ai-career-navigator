"""Pinned, local-only MiniLM inference. Only public model assets are cached."""

import hashlib
import os
from functools import lru_cache
from pathlib import Path

REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
MODEL = "model_quint8_avx2.onnx"
FILES = {
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    MODEL: "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21",
}


def checked(name, data):
    if hashlib.sha256(data).hexdigest() != FILES[name]:
        raise ValueError("Unexpected model asset")
    return data


@lru_cache(maxsize=1)
def load():
    folder = Path(os.environ.get("NAVIGATOR_MINILM", "/models/minilm"))
    assets = {name: checked(name, (folder / name).read_bytes()) for name in FILES}
    import onnxruntime as ort
    from tokenizers import Tokenizer

    tokenizer = Tokenizer.from_str(assets["tokenizer.json"].decode())
    tokenizer.enable_padding()
    tokenizer.enable_truncation(max_length=256)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    options.log_severity_level = 3
    session = ort.InferenceSession(
        assets[MODEL], sess_options=options, providers=["CPUExecutionProvider"]
    )
    return tokenizer, session


def embed(texts):
    tokenizer, session = load()
    import numpy as np

    encoded = tokenizer.encode_batch(texts)
    if any(e.overflowing for e in encoded):
        raise ValueError("Token budget exceeded")
    inputs = {
        name: np.asarray([getattr(e, attr) for e in encoded], dtype=np.int64)
        for name, attr in (
            ("input_ids", "ids"),
            ("attention_mask", "attention_mask"),
            ("token_type_ids", "type_ids"),
        )
    }
    hidden = session.run(None, inputs)[0]
    mask = inputs["attention_mask"][:, :, None]
    pooled = (hidden * mask).sum(axis=1) / mask.sum(axis=1)
    return pooled


def install():
    from urllib.request import urlopen

    folder = Path(__file__).resolve().parents[4] / ".tools" / "minilm"
    folder.mkdir(exist_ok=True, parents=True)
    for name in FILES:
        target = folder / name
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == FILES[name]:
            continue
        path = "onnx/" + name if name == MODEL else name
        url = f"https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/{REVISION}/{path}"
        with urlopen(url, timeout=90) as response:
            data = checked(name, response.read(25_000_000))
        temp = target.with_suffix(".part")
        temp.write_bytes(data)
        temp.replace(target)
    print("MiniLM assets verified.")


if __name__ == "__main__":
    install()
