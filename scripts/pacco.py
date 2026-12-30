"""Formato binario del sito (.fz): gzip di [u32 lunghezza][JSON][dati allineati a 4 byte].
Filtri: 'd' = differenze lungo l'ultima dimensione, 'dd' = previsione dal vicino sinistro/alto, 's' = byte alti e bassi separati."""
import json, struct, gzip, numpy as np
def scrivi(path, arr, meta=None, liv=9):
    voci, corpo, off = {}, [], 0
    for k, v in arr.items():
        a, f = v if isinstance(v, tuple) else (v, "")
        a = np.ascontiguousarray(a); d = a
        if "dd" in f:
            i = a.astype(np.int64); p = i.copy()
            p[1:, 1:] -= i[1:, :-1] + i[:-1, 1:] - i[:-1, :-1]; p[0, 1:] -= i[0, :-1]; p[1:, 0] -= i[:-1, 0]
            u = np.dtype(f"i{a.dtype.itemsize}"); d = (p & (2 ** (8 * a.dtype.itemsize) - 1)).astype(f"u{a.dtype.itemsize}")
            # zigzag per tenere bassi i byte alti
            s = d.astype(u).astype(np.int64); d = (((s << 1) ^ (s >> 63)) & (2 ** (8 * a.dtype.itemsize) - 1)).astype(f"u{a.dtype.itemsize}")
        elif "d" in f:                               # per colonne: vertici (N,k), differenza lungo N
            i = a.astype(np.int64); p = i.copy(); p[1:] -= i[:-1]
            n = 8 * a.dtype.itemsize; s = ((p + (1 << (n - 1))) & ((1 << n) - 1)) - (1 << (n - 1))
            d = (((s << 1) ^ (s >> 63)) & ((1 << n) - 1)).astype(f"u{a.dtype.itemsize}")
            if d.ndim > 1: d = d.T.copy()
        b = d.tobytes()
        if "s" in f and a.dtype.itemsize > 1:
            b = np.frombuffer(b, np.uint8).reshape(-1, a.dtype.itemsize).T.tobytes()
        while off % 4: corpo.append(b"\0"); off += 1
        voci[k] = [a.dtype.str[1:], list(a.shape), f, off, len(b)]; corpo.append(b); off += len(b)
    j = json.dumps({"m": meta or {}, "a": voci}, separators=(",", ":"), ensure_ascii=False).encode()
    j += b" " * (-(len(j) + 4) % 4)
    dati = gzip.compress(struct.pack("<I", len(j)) + j + b"".join(corpo), liv, mtime=0)
    open(path, "wb").write(dati); return len(dati)
