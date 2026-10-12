"""Day 1 - read raw transactions in chunks. Everything is read as TEXT so no value is silently changed."""
import pandas as pd
from .. import config as C


def load_transactions(path, chunksize=None):
    """chunksize=None -> one DataFrame. chunksize=N -> iterator of DataFrames (flat memory for big files).
    `_source_row` is the row number in the file (1-based), kept so every rejected row can be traced back."""
    kw = dict(dtype=str, keep_default_na=False, encoding="utf-8-sig")
    if chunksize is None:
        df = pd.read_csv(path, **kw)
        df.insert(0, "_source_row", range(1, len(df) + 1))
        return df

    def gen():
        start = 1
        for ch in pd.read_csv(path, chunksize=chunksize, **kw):
            ch.insert(0, "_source_row", range(start, start + len(ch)))
            start += len(ch)
            yield ch
    return gen()
