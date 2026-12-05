"""LZ4 Frame + blok + XXH32 dari nol (build 61).

Mengikuti doc/lz4_Frame_format.md & lz4_Block_format.md.
Wasit: pustaka lz4 (liblz4) dan xxhash.
"""
import struct

_MASK = 0xFFFFFFFF


def _rotl(x, r):
    return ((x << r) | (x >> (32 - r))) & _MASK


# ================= XXH32 =================
_P1, _P2, _P3, _P4, _P5 = (2654435761, 2246822519, 3266489917,
                           668265263, 374761393)


def _xxh32_putaran(v, jalur):
    v = (v + jalur * _P2) & _MASK
    return (_rotl(v, 13) * _P1) & _MASK


def _xxh32_ekor(h, data, pos):
    n = len(data)
    while pos + 4 <= n:
        jalur = int.from_bytes(data[pos:pos + 4], "little")
        h = (_rotl((h + jalur * _P3) & _MASK, 17) * _P4) & _MASK
        pos += 4
    while pos < n:
        h = (_rotl((h + data[pos] * _P5) & _MASK, 11) * _P1) & _MASK
        pos += 1
    return h


def _xxh32_longsor(h):
    h ^= h >> 15
    h = (h * _P2) & _MASK
    h ^= h >> 13
    h = (h * _P3) & _MASK
    h ^= h >> 16
    return h


def xxh32(data, seed=0):
    n = len(data)
    pos = 0
    if n >= 16:
        v1 = (seed + _P1 + _P2) & _MASK
        v2 = (seed + _P2) & _MASK
        v3 = seed & _MASK
        v4 = (seed - _P1) & _MASK
        while pos + 16 <= n:
            v1 = _xxh32_putaran(
                v1, int.from_bytes(data[pos:pos + 4], "little"))
            v2 = _xxh32_putaran(
                v2, int.from_bytes(data[pos + 4:pos + 8], "little"))
            v3 = _xxh32_putaran(
                v3, int.from_bytes(data[pos + 8:pos + 12], "little"))
            v4 = _xxh32_putaran(
                v4, int.from_bytes(data[pos + 12:pos + 16], "little"))
            pos += 16
        h = (_rotl(v1, 1) + _rotl(v2, 7) + _rotl(v3, 12)
             + _rotl(v4, 18)) & _MASK
    else:
        h = (seed + _P5) & _MASK
    h = (h + n) & _MASK
    h = _xxh32_ekor(h, data, pos)
    return _xxh32_longsor(h)


class XXH32:
    """XXH32 inkremental (utk checksum konten streaming)."""

    def __init__(self, seed=0):
        self.seed = seed & _MASK
        self.total = 0
        self.sisa = bytearray()
        self.v1 = (self.seed + _P1 + _P2) & _MASK
        self.v2 = (self.seed + _P2) & _MASK
        self.v3 = self.seed
        self.v4 = (self.seed - _P1) & _MASK
        self.besar = False  # sudah >= 16 byte total?

    def update(self, data):
        self.total += len(data)
        buf = bytes(self.sisa) + data
        if self.total >= 16:
            self.besar = True
        pos = 0
        while pos + 16 <= len(buf):
            self.v1 = _xxh32_putaran(
                self.v1, int.from_bytes(buf[pos:pos + 4], "little"))
            self.v2 = _xxh32_putaran(
                self.v2, int.from_bytes(buf[pos + 4:pos + 8], "little"))
            self.v3 = _xxh32_putaran(
                self.v3, int.from_bytes(buf[pos + 8:pos + 12], "little"))
            self.v4 = _xxh32_putaran(
                self.v4, int.from_bytes(buf[pos + 12:pos + 16], "little"))
            pos += 16
        self.sisa = bytearray(buf[pos:])

    def digest(self):
        if self.besar:
            h = (_rotl(self.v1, 1) + _rotl(self.v2, 7)
                 + _rotl(self.v3, 12) + _rotl(self.v4, 18)) & _MASK
        else:
            h = (self.seed + _P5) & _MASK
        h = (h + self.total) & _MASK
        h = _xxh32_ekor(h, bytes(self.sisa), 0)
        return _xxh32_longsor(h)


# ================= Blok LZ4 =================
class GalatLZ4(Exception):
    pass


def _tulis_panjang_ext(out, n):
    """Panjang ekstensi: byte 255 berulang + sisa."""
    while n >= 255:
        out.append(255)
        n -= 255
    out.append(n)


def pampat_blok(data):
    """Kompresi satu blok LZ4 (rakus, hash 4-byte).
    Mengikuti aturan ujung liblz4: kecocokan terakhir
    berakhir >= 5 byte sebelum ujung; pencarian berhenti
    12 byte sebelum ujung."""
    n = len(data)
    out = bytearray()
    if n < 13:
        out.append((n << 4) if n < 15 else 0xF0)
        if n >= 15:
            _tulis_panjang_ext(out, n - 15)
        out += data
        return bytes(out)
    tabel = {}
    jangkar = 0
    pos = 0
    batas_cari = n - 12
    batas_akhir_kecocokan = n - 5
    while pos < batas_cari:
        seq = data[pos:pos + 4]
        h = (int.from_bytes(seq, "little") * 2654435761) >> 20
        calon = tabel.get(h)
        tabel[h] = pos
        if calon is None or pos - calon > 65535 \
                or data[calon:calon + 4] != seq:
            pos += 1
            continue
        # perluas kecocokan
        panjang = 4
        while pos + panjang < batas_akhir_kecocokan \
                and data[calon + panjang] == data[pos + panjang]:
            panjang += 1
        lit = pos - jangkar
        token_pos = len(out)
        out.append(0)  # token, diisi sesudah tahu panjang
        if lit >= 15:
            out[token_pos] = 0xF0
            _tulis_panjang_ext(out, lit - 15)
        else:
            out[token_pos] = lit << 4
        out += data[jangkar:pos]
        out += (pos - calon).to_bytes(2, "little")
        sisa_kec = panjang - 4
        if sisa_kec >= 15:
            out[token_pos] |= 0x0F
            _tulis_panjang_ext(out, sisa_kec - 15)
        else:
            out[token_pos] |= sisa_kec
        pos += panjang
        jangkar = pos
        # sisipkan posisi di dalam ekor kecocokan (seperti liblz4)
        if pos - 2 >= 0 and pos < batas_cari:
            seq2 = data[pos - 2:pos + 2]
            if len(seq2) == 4:
                h2 = (int.from_bytes(seq2, "little")
                      * 2654435761) >> 20
                tabel[h2] = pos - 2
    # literal terakhir
    lit = n - jangkar
    token_pos = len(out)
    out.append(0)
    if lit >= 15:
        out[token_pos] = 0xF0
        _tulis_panjang_ext(out, lit - 15)
    else:
        out[token_pos] = lit << 4
    out += data[jangkar:]
    return bytes(out)


def urai_blok(data, maks_keluar, riwayat=b""):
    """Dekompresi satu blok. riwayat: byte keluaran
    sebelumnya (utk blok terhubung); kecocokan boleh
    menunjuk ke sana. -> byte hasil blok ini saja."""
    out = bytearray()
    basis = len(riwayat)
    pos = 0
    n = len(data)

    def ambil_byte(idx):
        """idx absolut di (riwayat + out)."""
        if idx < basis:
            return riwayat[idx]
        return out[idx - basis]

    while pos < n:
        token = data[pos]
        pos += 1
        lit = token >> 4
        if lit == 15:
            while True:
                b = data[pos]
                pos += 1
                lit += b
                if b != 255:
                    break
        if pos + lit > n:
            raise GalatLZ4("literal meluber")
        out += data[pos:pos + lit]
        pos += lit
        if pos >= n:
            break
        if pos + 2 > n:
            raise GalatLZ4("offset terpotong")
        offset = int.from_bytes(data[pos:pos + 2], "little")
        pos += 2
        if offset == 0:
            raise GalatLZ4("offset nol")
        ml = token & 0x0F
        if ml == 15:
            while True:
                b = data[pos]
                pos += 1
                ml += b
                if b != 255:
                    break
        ml += 4
        total = basis + len(out)
        if offset > total:
            raise GalatLZ4("offset melampaui riwayat")
        mulai = total - offset
        for i in range(ml):
            out.append(ambil_byte(mulai + i))
        if len(out) > maks_keluar:
            raise GalatLZ4("keluaran melebihi batas blok")
    if len(out) > maks_keluar:
        raise GalatLZ4("keluaran melebihi batas blok")
    return bytes(out)


# ================= Frame =================
MAGIC = 0x184D2204
MAGIC_SKIP_AWAL = 0x184D2A50
MAGIC_SKIP_AKHIR = 0x184D2A5F
UKURAN_BLOK = {4: 65536, 5: 262144, 6: 1048576, 7: 4194304}


def _kepala_frame(ukuran_konten, kode_blok, checksum_konten,
                  checksum_blok):
    flg = 0x40  # versi 01
    flg |= 0x20  # blok mandiri (selalu, saat menulis)
    if checksum_blok:
        flg |= 0x10
    if ukuran_konten is not None:
        flg |= 0x08
    if checksum_konten:
        flg |= 0x04
    kepala = bytearray([flg, kode_blok << 4])
    if ukuran_konten is not None:
        kepala += struct.pack("<Q", ukuran_konten)
    hc = (xxh32(bytes(kepala)) >> 8) & 0xFF
    return struct.pack("<I", MAGIC) + bytes(kepala) + bytes([hc])


def pampat(data, kode_blok=4, checksum_konten=False,
           checksum_blok=False, sertakan_ukuran=True):
    """Kompresi satu frame LZ4 utuh -> bytes."""
    maks_blok = UKURAN_BLOK[kode_blok]
    out = bytearray(_kepala_frame(
        len(data) if sertakan_ukuran else None,
        kode_blok, checksum_konten, checksum_blok))
    hash_konten = XXH32()
    hash_konten.update(data)
    for pos in range(0, len(data), maks_blok):
        potong = data[pos:pos + maks_blok]
        kecil = pampat_blok(potong)
        if len(kecil) >= len(potong):
            out += struct.pack("<I", len(potong) | 0x80000000)
            out += potong
            terkompres = potong
        else:
            out += struct.pack("<I", len(kecil))
            out += kecil
            terkompres = kecil
        if checksum_blok:
            out += struct.pack("<I", xxh32(terkompres))
    out += struct.pack("<I", 0)
    if checksum_konten:
        out += struct.pack("<I", hash_konten.digest())
    return bytes(out)


class PenguraiFrame:
    """Dekompresor frame streaming: beri makan potongan
    byte sembarang, terima byte hasil. Menangani frame
    yg bisa dilewati, frame berantai, blok terhubung
    maupun mandiri, dan semua checksum."""

    def __init__(self):
        self.buf = bytearray()
        self.selesai_satu_frame = False
        self._reset_frame()

    def _reset_frame(self):
        self.keadaan = "magic"
        self.maks_blok = 0
        self.checksum_blok = False
        self.checksum_konten = False
        self.ukuran_konten = None
        self.terbaca_konten = 0
        self.hash_konten = XXH32()
        self.riwayat = bytearray()
        self.sisa_lewati = 0

    def beri(self, data):
        self.buf += data
        hasil = bytearray()
        self._proses(hasil)
        return bytes(hasil)

    def _ambil(self, n):
        potong = bytes(self.buf[:n])
        del self.buf[:n]
        return potong

    def _proses(self, hasil):
        while True:
            if self.keadaan == "magic":
                if len(self.buf) < 4:
                    return
                magic = struct.unpack("<I", self.buf[:4])[0]
                if MAGIC_SKIP_AWAL <= magic <= MAGIC_SKIP_AKHIR:
                    self._ambil(4)
                    self.keadaan = "lewati_ukuran"
                elif magic == MAGIC:
                    self._ambil(4)
                    self.keadaan = "flg"
                else:
                    raise GalatLZ4(f"magic asing: {magic:#x}")
            elif self.keadaan == "lewati_ukuran":
                if len(self.buf) < 4:
                    return
                self.sisa_lewati = struct.unpack(
                    "<I", self._ambil(4))[0]
                self.keadaan = "lewati_isi"
            elif self.keadaan == "lewati_isi":
                ambil = min(len(self.buf), self.sisa_lewati)
                self._ambil(ambil)
                self.sisa_lewati -= ambil
                if self.sisa_lewati:
                    return
                self.keadaan = "magic"
            elif self.keadaan == "flg":
                if len(self.buf) < 2:
                    return
                flg, bd = self.buf[0], self.buf[1]
                if flg >> 6 != 1:
                    raise GalatLZ4("versi frame bukan 01")
                self.blok_mandiri = bool(flg & 0x20)
                self.checksum_blok = bool(flg & 0x10)
                punya_ukuran = bool(flg & 0x08)
                self.checksum_konten = bool(flg & 0x04)
                punya_dict = bool(flg & 0x01)
                kode = (bd >> 4) & 0x7
                if kode not in UKURAN_BLOK:
                    raise GalatLZ4("kode ukuran blok asing")
                self.maks_blok = UKURAN_BLOK[kode]
                butuh = 2 + (8 if punya_ukuran else 0) \
                    + (4 if punya_dict else 0) + 1
                if len(self.buf) < butuh:
                    return
                mentah = self._ambil(butuh)
                hc = mentah[-1]
                if (xxh32(mentah[:-1]) >> 8) & 0xFF != hc:
                    raise GalatLZ4("checksum kepala (HC) salah")
                posx = 2
                if punya_ukuran:
                    self.ukuran_konten = struct.unpack(
                        "<Q", mentah[posx:posx + 8])[0]
                    posx += 8
                self.keadaan = "blok_ukuran"
            elif self.keadaan == "blok_ukuran":
                if len(self.buf) < 4:
                    return
                mentah = self._ambil(4)
                ukuran = struct.unpack("<I", mentah)[0]
                if ukuran == 0:
                    self.keadaan = "cek_konten" \
                        if self.checksum_konten else "magic"
                    if not self.checksum_konten:
                        self._tutup_frame()
                    continue
                self.blok_mentah = bool(ukuran & 0x80000000)
                self.ukuran_blok_ini = ukuran & 0x7FFFFFFF
                if self.ukuran_blok_ini > self.maks_blok:
                    raise GalatLZ4("blok melebihi ukuran maksimum")
                self.keadaan = "blok_isi"
            elif self.keadaan == "blok_isi":
                if len(self.buf) < self.ukuran_blok_ini:
                    return
                mentah = self._ambil(self.ukuran_blok_ini)
                self.blok_terakhir = mentah
                if self.checksum_blok:
                    self.keadaan = "blok_cek"
                else:
                    self._olah_blok(mentah, hasil)
                    self.keadaan = "blok_ukuran"
            elif self.keadaan == "blok_cek":
                if len(self.buf) < 4:
                    return
                cek = struct.unpack("<I", self._ambil(4))[0]
                if xxh32(self.blok_terakhir) != cek:
                    raise GalatLZ4("checksum blok salah")
                self._olah_blok(self.blok_terakhir, hasil)
                self.keadaan = "blok_ukuran"
            elif self.keadaan == "cek_konten":
                if len(self.buf) < 4:
                    return
                cek = struct.unpack("<I", self._ambil(4))[0]
                if self.hash_konten.digest() != cek:
                    raise GalatLZ4("checksum konten salah")
                self._tutup_frame()
                self.keadaan = "magic"
            else:
                raise GalatLZ4("keadaan asing")

    def _olah_blok(self, mentah, hasil):
        if self.blok_mentah:
            keluar = mentah
        else:
            riwayat = b"" if self.blok_mandiri else bytes(self.riwayat)
            keluar = urai_blok(mentah, self.maks_blok, riwayat)
        hasil += keluar
        self.hash_konten.update(keluar)
        self.terbaca_konten += len(keluar)
        self.riwayat += keluar
        if len(self.riwayat) > 65536 * 2:
            del self.riwayat[:len(self.riwayat) - 65536]

    def _tutup_frame(self):
        if self.ukuran_konten is not None \
                and self.terbaca_konten != self.ukuran_konten:
            raise GalatLZ4("ukuran konten tak cocok")
        self.selesai_satu_frame = True
        self._reset_frame()

    def selesai(self):
        """Panggil di akhir aliran: pastikan tak ada
        frame menggantung."""
        if self.keadaan != "magic" or self.buf:
            raise GalatLZ4("aliran berakhir di tengah frame")


def urai(data):
    """Dekompresi semua frame dalam data -> bytes."""
    p = PenguraiFrame()
    hasil = p.beri(data)
    p.selesai()
    return hasil
