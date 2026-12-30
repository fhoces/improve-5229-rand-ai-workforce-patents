"""A small stand-in for the language model, for tests only: words hashed into 64 counts. It is not the model of the study."""
import zlib
import numpy as np


def embed(texts):
    out = np.zeros((len(texts), 64))
    for i, t in enumerate(texts):
        for w in t.lower().split():
            out[i, zlib.crc32(w.encode()) % 64] += 1.0
    return out
