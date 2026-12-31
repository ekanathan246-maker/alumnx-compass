from pathlib import Path
from functools import lru_cache


@lru_cache(maxsize=1)
def runtime():
    import onnxruntime as ort
    from tokenizers import Tokenizer

    folder = Path(__file__).parent / "weights"
    tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
    tokenizer.enable_truncation(512)
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    opts.inter_op_num_threads = 1
    model = ort.InferenceSession(
        str(folder / "model_optimized.onnx"), opts, providers=["CPUExecutionProvider"]
    )
    return tokenizer, model


def embed(text):
    import numpy as np

    tokenizer, model = runtime()
    t = tokenizer.encode(text)
    data = {
        "input_ids": t.ids,
        "attention_mask": t.attention_mask,
        "token_type_ids": t.type_ids,
    }
    v = model.run(
        None, {k: np.asarray([value], dtype=np.int64) for k, value in data.items()}
    )[0][0]
    if v.ndim == 2:
        v = v[0]
    return v / np.linalg.norm(v)
