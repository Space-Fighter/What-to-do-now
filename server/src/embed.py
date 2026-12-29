"""Turns a text into 384 numbers that stand for its meaning. Runs on our own machine."""
import os
from functools import cache
from pathlib import Path

import numpy as np

SIZE = 384
MOST_TOKENS = 256  # the model ignores everything after that


@cache
def model():
    """Loaded once, at the first use: it takes about 90 MB of memory."""
    import onnxruntime
    from tokenizers import Padding, Tokenizer, Truncation

    folder = Path(os.environ.get("EMBED_MODEL", "/models/all-MiniLM-L6-v2"))
    tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
    tokenizer.truncation = Truncation(MOST_TOKENS)
    tokenizer.padding = Padding()  # as long as the longest text of the batch
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = 2
    return tokenizer.compile(), onnxruntime.InferenceSession(
        str(folder / "model.onnx"), options, providers=["CPUExecutionProvider"])


def embed(texts: list[str]) -> np.ndarray:
    tokenizer, network = model()
    pieces = tokenizer.encode_batch(texts)
    ids = np.array([p.ids for p in pieces], dtype=np.int64)
    real = np.array([p.attention_mask for p in pieces], dtype=np.int64)
    per_token = network.run(None, {
        "input_ids": ids, "attention_mask": real, "token_type_ids": np.zeros_like(ids)})[0]

    # The meaning of the text is the average over its real tokens, without the filling.
    weights = real[:, :, None].astype(np.float32)
    average = (per_token * weights).sum(axis=1) / weights.sum(axis=1)
    # Length 1 for all, so only the direction counts.
    return average / np.linalg.norm(average, axis=1, keepdims=True)
