# Catatan Build 61 — LZ4 Frame + XXH32

## Irisan 1 — XXH32

Konsep inti: XXH32 mencampur dengan rotasi-geser dan
perkalian bilangan prima 32-bit; untuk masukan >= 16
byte, empat akumulator berjalan paralel atas lajur
4-byte lalu digabung dengan rotasi 1/7/12/18.

Temuan: nilai ingatan saya untuk XXH32("abc") salah
di ujung (0x44BC2CF5 vs nilai wasit 0x32D153FF) —
protokol jangkar (verifikasi ke wasit SEBELUM diterima)
menangkapnya sebelum jadi cek. Inkremental harus
menahan sisa < 16 byte persis seperti one-shot
memproses ekornya; menyamakan keduanya di 200 kasus
acak menutup celah itu.

## Irisan 2 — Blok

Konsep inti: blok = rangkaian (token, literal, offset
2-byte, panjang kecocokan-4); panjang 15 berarti
"lanjutkan membaca byte ekstensi".

Temuan: aturan ujung adalah bagian format yang tidak
tertulis besar-besar — kecocokan terakhir harus
berakhir >= 5 byte sebelum ujung blok dan pencarian
berhenti 12 byte sebelumnya (aturan encoder liblz4).
Mengikutinya membuat blok saya diterima
LZ4_decompress_safe tanpa kasus tepi.

## Irisan 3 — Frame

Konsep inti: frame = header bertanda tangan 1-byte
(HC = byte kedua XXH32 dari FLG..bidang opsional),
lalu blok-blok berukuran <= maksimum BD, EndMark
nol, dan checksum opsional di dua tingkat.

Temuan:
- Checksum blok menghash data blok SEBAGAIMANA
  TERSIMPAN (terkompresi), bukan hasil urai.
- Blok terhubung liblz4 (bawaan python-lz4) membuat
  dekompresor wajib memelihara jendela riwayat 64 KB
  lintas blok — dengan riwayat itu, blok mandiri dan
  terhubung terurai oleh jalur kode yang sama.
- Skippable frame (magic 0x184D2A50..5F) bisa muncul
  di mana pun di antara frame; mesin keadaan streaming
  menanganinya tanpa mengintip ke depan.
