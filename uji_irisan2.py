"""Irisan 2: blok LZ4 — diferensial dua arah vs lz4.block.
Jalankan dengan python venv wasit (ada lz4)."""
import random

import lz4.block

from lz4ku import pampat_blok, urai_blok

cek = 0


def periksa(kondisi, pesan):
    global cek
    cek += 1
    assert kondisi, pesan


acak = random.Random(62)
muatan = [
    b"",
    b"a",
    b"halo dunia",
    b"a" * 1000,
    b"0123456789" * 500,
    bytes(range(256)) * 40,
    bytes(acak.randrange(256) for _ in range(5000)),
    (b"pola berulang lz4 " * 3000),
    bytes(acak.choice(b"abcd") for _ in range(70000)),
]
for data in muatan:
    kecil = pampat_blok(data)
    balik = lz4.block.decompress(kecil, uncompressed_size=len(data))
    periksa(balik == data, f"blok saya -> liblz4 ({len(data)} byte)")
    balik2 = urai_blok(kecil, len(data))
    periksa(balik2 == data, f"blok saya -> saya ({len(data)} byte)")
    kecil_lib = lz4.block.compress(data, store_size=False)
    balik3 = urai_blok(kecil_lib, len(data))
    periksa(balik3 == data, f"blok liblz4 -> saya ({len(data)} byte)")
    if len(data) > 100:
        periksa(len(kecil) < len(data) or data == muatan[6],
                "data repetitif harus memampat")

print(f"IRISAN 2 LULUS: {cek} cek")
