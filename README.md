# Build Your Own LZ4 Frame + XXH32 (Python)

Rangkaian kompresi LZ4 lengkap dari nol: hash XXH32,
codec blok LZ4, dan format Frame — dibuktikan dua arah
melawan pustaka lz4 (liblz4) dan xxhash.

## Cara menjalankan uji

Uji memakai python venv wasit di `../lz4-ref/venv`
(mengandung lz4 + xxhash):

```
../lz4-ref/venv/bin/python uji_irisan1.py   # XXH32
../lz4-ref/venv/bin/python uji_irisan2.py   # blok
../lz4-ref/venv/bin/python uji_irisan3.py   # frame
```

## Isi

- `lz4ku.py` — `xxh32` + kelas `XXH32` inkremental,
  `pampat_blok`/`urai_blok` (dengan dukungan riwayat
  untuk blok terhubung), `pampat` frame satu kali,
  dan `PenguraiFrame` streaming (frame yang bisa
  dilewati, frame berantai, semua checksum).
- `uji_irisan1.py` — jangkar XXH32 terverifikasi
  wasit + 200 kasus diferensial acak berbagai seed,
  inkremental vs one-shot.
- `uji_irisan2.py` — blok dua arah vs `lz4.block`:
  kosong, kecil, repetitif, acak, 70 KB.
- `uji_irisan3.py` — frame dua arah vs `lz4.frame`
  dalam matriks opsi (ukuran konten, checksum blok/
  konten, blok terhubung), streaming potongan acak,
  skippable + frame berantai, dan 5 penolakan korup.

## Hasil

**508 cek, semua lulus.**

## Catatan

Saat menulis, blok selalu mandiri dan tanpa DictID;
saat membaca, blok terhubung (riwayat 64 KB) tetap
didukung karena liblz4 memakainya secara bawaan.
Kompresor bloknya rakus sederhana (hash 4-byte) —
rasio bukan tujuan; kesesuaian formatlah yang diuji.
