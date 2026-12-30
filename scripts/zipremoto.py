"""Legge un archivio .zip remoto scaricando solo i file che servono (richieste HTTP Range)."""
import struct, zlib, requests, io
import inflate64

UA = {"User-Agent": "firenze-3d-data-prep/1.0", "Accept-Encoding": "identity"}

class ZipRemoto:
    def __init__(self, url):
        self.url = url
        self.s = requests.Session()
        r = self.s.get(url, headers={**UA, "Range": "bytes=0-0"}, timeout=40)
        r.raise_for_status()
        self.size = int(r.headers["Content-Range"].split("/")[1])
        self.voci = self._indice()

    def _get(self, a, b):
        r = self.s.get(self.url, headers={**UA, "Range": f"bytes={a}-{b}"}, timeout=300)
        r.raise_for_status()
        return r.content

    def _indice(self):
        coda = self._get(max(0, self.size - 70000), self.size - 1)
        i = coda.rfind(b"PK\x05\x06")
        n, dim, off = struct.unpack("<HII", coda[i + 10:i + 20])
        if off == 0xFFFFFFFF or n == 0xFFFF:
            j = coda.rfind(b"PK\x06\x06")
            n, dim, off = struct.unpack("<QQQ", coda[j + 32:j + 56])
        cd = self._get(off, off + dim - 1)
        out, p = {}, 0
        while cd[p:p + 4] == b"PK\x01\x02":
            met, = struct.unpack("<H", cd[p + 10:p + 12])
            crc, cs, us, ln, le, lc = struct.unpack("<IIIHHH", cd[p + 16:p + 34])
            lo, = struct.unpack("<I", cd[p + 42:p + 46])
            nome = cd[p + 46:p + 46 + ln].decode("utf8", "replace")
            ex = cd[p + 46 + ln:p + 46 + ln + le]
            q = 0
            while q + 4 <= len(ex):
                hid, hl = struct.unpack("<HH", ex[q:q + 4])
                if hid == 1:
                    v = [struct.unpack("<Q", ex[q + 4 + k:q + 12 + k])[0] for k in range(0, hl - 7, 8)]
                    if us == 0xFFFFFFFF: us = v.pop(0)
                    if cs == 0xFFFFFFFF: cs = v.pop(0)
                    if lo == 0xFFFFFFFF: lo = v.pop(0)
                q += 4 + hl
            out[nome] = dict(metodo=met, crc=crc, compresso=cs, intero=us, off=lo)
            p += 46 + ln + le + lc
        return out

    def leggi(self, nome):
        v = self.voci[nome]
        h = self._get(v["off"], v["off"] + 29)
        ln, le = struct.unpack("<HH", h[26:30])
        a = v["off"] + 30 + ln + le
        d = self._get(a, a + v["compresso"] - 1)
        if v["metodo"] == 0: r = d
        elif v["metodo"] == 8: r = zlib.decompress(d, -15)
        elif v["metodo"] == 9: r = inflate64.Inflater().inflate(d)
        else: raise ValueError(f"compressione {v['metodo']} non gestita")
        if zlib.crc32(r) != v["crc"]:
            raise ValueError("file danneggiato: " + nome)
        return r
