"""Irisan 3: Frame LZ4 — diferensial dua arah vs lz4.frame,
streaming, skippable, berantai, dan penolakan korup.
Jalankan dengan python venv wasit (ada lz4)."""
import random
import struct

import lz4.frame

from lz4ku import GalatLZ4, PenguraiFrame, pampat, urai

cek = 0


def periksa(kondisi, pesan):
    global cek
    cek += 1
    assert kondisi, pesan


def harus_gagal(fn, pesan):
    global cek
    cek += 1
    try:
        fn()
    except GalatLZ4:
        return
    raise AssertionError("harusnya GalatLZ4: " + pesan)


acak = random.Random(63)
data_besar = (b"Lorem ipsum dolor sit amet, consectetur. " * 4000) \
    + bytes(acak.randrange(256) for _ in range(30000)) \
    + b"z" * 50000
muatan = [b"", b"x", b"halo lz4 frame", data_besar]

# dua arah, matriks opsi pustaka
for data in muatan:
    for kw in (dict(),
               dict(store_size=False),
               dict(content_checksum=True),
               dict(block_checksum=True),
               dict(block_linked=True),
               dict(block_linked=False, content_checksum=True,
                    block_checksum=True)):
        bingkai_lib = lz4.frame.compress(data, **kw)
        periksa(urai(bingkai_lib) == data,
                f"frame liblz4 -> saya ({len(data)}, {sorted(kw)})")
    for kw in (dict(),
               dict(checksum_konten=True),
               dict(checksum_blok=True),
               dict(checksum_konten=True, checksum_blok=True,
                    sertakan_ukuran=False),
               dict(kode_blok=5)):
        bingkai = pampat(data, **kw)
        periksa(lz4.frame.decompress(bingkai) == data,
                f"frame saya -> liblz4 ({len(data)}, {sorted(kw)})")
        periksa(urai(bingkai) == data, "frame saya -> saya")

# streaming: beri makan potongan acak, frame pustaka & saya
for bingkai in (lz4.frame.compress(data_besar, block_linked=True,
                                  content_checksum=True),
                pampat(data_besar, checksum_konten=True)):
    p = PenguraiFrame()
    hasil = bytearray()
    pos = 0
    while pos < len(bingkai):
        langkah = acak.randint(1, 1000)
        hasil += p.beri(bingkai[pos:pos + langkah])
        pos += langkah
    p.selesai()
    periksa(bytes(hasil) == data_besar, "streaming potongan acak")

# frame yg bisa dilewati + frame berantai
lewati = struct.pack("<I", 0x184D2A5A) + struct.pack("<I", 5) + b"lewat"
gabungan = lewati + pampat(b"pertama") + lewati \
    + lz4.frame.compress(b"kedua") + pampat(b"ketiga")
periksa(urai(gabungan) == b"pertamakeduaketiga",
        "skippable + berantai")

# penolakan korup
bingkai = bytearray(pampat(b"isi penting", checksum_konten=True))
rusak = bytearray(bingkai)
rusak[0] ^= 0xFF
harus_gagal(lambda: urai(bytes(rusak)), "magic rusak")
rusak = bytearray(bingkai)
rusak[6] ^= 0xFF  # byte HC
harus_gagal(lambda: urai(bytes(rusak)), "HC rusak")
rusak = bytearray(bingkai)
rusak[-1] ^= 0xFF  # checksum konten
harus_gagal(lambda: urai(bytes(rusak)), "checksum konten rusak")
harus_gagal(lambda: urai(bytes(bingkai[:-3])), "terpotong")
harus_gagal(lambda: urai(bytes(bingkai) + b"\xde\xad\xbe\xef"),
            "sampah ekor")

print(f"IRISAN 3 LULUS: {cek} cek")
