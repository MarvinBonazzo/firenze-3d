"""legge un pacco .fz (solo filtri dei modelli): leggi(path) -> meta, dict di array"""
import json, struct, gzip, numpy as np
def leggi(path):
    d = gzip.decompress(open(path, "rb").read()); n = struct.unpack("<I", d[:4])[0]; j = json.loads(d[4:4 + n]); base = 4 + n; o = {}
    for k, (dt, sh, f, off, ln) in j["a"].items():
        b = d[base + off:base + off + ln]; dt = np.dtype("<" + dt)
        if "s" in f and dt.itemsize > 1: b = np.frombuffer(b, np.uint8).reshape(dt.itemsize, -1).T.tobytes()
        if "dd" in f: continue
        if "d" in f:
            u = np.frombuffer(b, f"<u{dt.itemsize}").astype(np.int64); u = u.reshape(sh[::-1]).T if len(sh) > 1 else u; v = (u >> 1) ^ -(u & 1); a = np.cumsum(v, 0); a = a.astype(np.int64) & ((1 << 8 * dt.itemsize) - 1); a = a.astype(f"u{dt.itemsize}").astype(dt)
        else: a = np.frombuffer(b, dt).reshape(sh)
        o[k] = a
    return j["m"], o
