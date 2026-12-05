"""Irisan 1: XXH32 — jangkar + diferensial xxhash.
Jalankan dengan python venv wasit (ada xxhash)."""
import random

import xxhash

from lz4ku import XXH32, xxh32

cek = 0


def periksa(kondisi, pesan):
    global cek
    cek += 1
    assert kondisi, pesan


# jangkar terkenal (dikonfirmasi xxhash sebelum diterima)
periksa(xxh32(b"") == 0x02CC5D05, "xxh32 kosong")
periksa(xxh32(b"a") == 0x550D7456, "xxh32 a")
periksa(xxh32(b"abc") == 0x32D153FF, "xxh32 abc")

acak = random.Random(61)
for _ in range(200):
    n = acak.choice([0, 1, 3, 4, 5, 15, 16, 17, 31, 32, 33, 64,
                     100, 1000])
    data = bytes(acak.randrange(256) for _ in range(n))
    seed = acak.choice([0, 1, 2654435761, 0xFFFFFFFF])
    periksa(xxh32(data, seed) == xxhash.xxh32(data, seed=seed).intdigest(),
            f"diferensial n={n} seed={seed}")
    # inkremental: potong acak
    h = XXH32(seed)
    pos = 0
    while pos < n:
        langkah = acak.randint(1, 17)
        h.update(data[pos:pos + langkah])
        pos += langkah
    periksa(h.digest() == xxh32(data, seed), "inkremental == one-shot")

print(f"IRISAN 1 LULUS: {cek} cek")
