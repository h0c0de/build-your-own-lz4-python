# Rencana Build 61 — LZ4 Frame + XXH32

Panduan: spesifikasi resmi lz4 — doc/lz4_Frame_format.md
& lz4_Block_format.md (repo lz4/lz4, di ../lz4-ref/).
Wasit: pustaka lz4 (python-lz4, liblz4) untuk blok &
frame; xxhash untuk XXH32.

Lingkup: XXH32 (one-shot + inkremental), codec blok
LZ4 (kompresor rakus hash-table + dekompresor yg
menerima blok liblz4 termasuk blok terhubung), dan
format Frame lengkap: header (FLG/BD/ContentSize/HC),
blok mandiri, checksum blok & konten (XXH32), frame
yg bisa dilewati (skippable), frame berantai, API
streaming. Di luar lingkup: DictID kustom, XXH64/128,
blok terhubung saat MENULIS (tulis selalu mandiri;
membaca blok terhubung tetap didukung).

## Irisan

1. **XXH32** — vektor resmi + diferensial xxhash
   (acak, berbagai seed, inkremental vs one-shot).
2. **Blok LZ4** — diferensial dua arah vs lz4.block:
   blok saya dibaca liblz4, blok liblz4 dibaca saya
   (kosong, kecil, repetitif, acak, >64KB).
3. **Frame** — diferensial dua arah vs lz4.frame
   (kombinasi opsi: ukuran konten, checksum blok/
   konten, blok terhubung dari pustaka), streaming
   per-potongan, skippable frame, frame berantai,
   dan penolakan korup (magic/HC/checksum salah).

## Pagar selesai

- [x] Irisan 1 lulus uji
- [x] Irisan 2 lulus uji
- [x] Irisan 3 lulus uji
- [x] README + CATATAN lengkap
- [x] Total 508 cek, semua lulus
