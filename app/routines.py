"""Rutinitas: kerja berulang terjadwal di satu ruang usaha.

Aturan yang disengaja:
- Rutinitas hanya **menyiapkan naskah**. Persetujuan tetap milik manusia, dan pagu biaya
  tetap berlaku; mode Simulasi tidak pernah dihentikan.
- **Sekali per periode**: harian = sekali sehari, mingguan = sekali seminggu, bulanan = sekali
  sebulan. Rutin tidak menumpuk walau aplikasi lama tidak dibuka.
- Aplikasi lokal hanya hidup saat dibuka. Jadwal terlewat dijalankan **sekali** saat aplikasi hidup
  lagi dan ditandai "terlambat" — bukan beberapa kali mengejar hari yang bolong.
- Berkas ini murni hitungan waktu (tanpa basis data, tanpa jaringan) supaya mudah diuji.
"""
from datetime import datetime, timedelta

JENIS = ('harian', 'mingguan', 'bulanan')
HARI_NAMA = ('Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu')
TOLERANSI_MENIT = 15          # lewat dari ini dianggap "terlambat", bukan tepat waktu
BENTUK_WAKTU = '%Y-%m-%d %H:%M:%S'
JAM_BAWAAN = '07:30'


def baca_waktu(text):
    """Baca waktu tersimpan ('YYYY-MM-DD HH:MM:SS'); None bila kosong/tidak terbaca."""
    bersih = str(text or '').strip()
    if not bersih:
        return None
    try:
        return datetime.strptime(bersih[:19], BENTUK_WAKTU)
    except ValueError:
        return None


def parse_jam(text):
    """'07:30' -> (7, 30). Titik juga diterima ('07.30') supaya ramah orang awam."""
    bersih = str(text or '').strip().replace('.', ':')
    bagian = bersih.split(':')
    if len(bagian) != 2 or not all(b.isdigit() for b in bagian):
        raise ValueError('Jam harus dalam bentuk HH:MM, misalnya 07:30.')
    jam, menit = int(bagian[0]), int(bagian[1])
    if not (0 <= jam <= 23 and 0 <= menit <= 59):
        raise ValueError('Jam harus antara 00:00 dan 23:59.')
    return jam, menit


def _ke_angka(nilai):
    """Ubah isian pengguna menjadi angka bulat; galat jelas bila bukan angka."""
    teks = str(nilai if nilai is not None else '').strip()
    if not teks or not teks.lstrip('-').isdigit():
        raise ValueError('bukan angka')
    return int(teks)


def validasi(jenis, jam, hari=None):
    """Periksa satu jadwal; kembalikan (jenis, jam, hari) yang sudah rapi."""
    jenis = str(jenis or '').strip().lower()
    if jenis not in JENIS:
        raise ValueError('Jadwal harus harian, mingguan, atau bulanan.')
    jam = str(jam or '').strip() or JAM_BAWAAN
    parse_jam(jam)
    if jenis == 'mingguan':
        try:
            hari = _ke_angka(hari)
        except ValueError:
            raise ValueError('Pilih hari untuk jadwal mingguan (0=Senin sampai 6=Minggu).') from None
        if not 0 <= hari <= 6:
            raise ValueError('Hari mingguan harus 0 (Senin) sampai 6 (Minggu).')
    elif jenis == 'bulanan':
        try:
            hari = _ke_angka(hari)
        except ValueError:
            raise ValueError('Isi tanggal untuk jadwal bulanan (1 sampai 28).') from None
        if not 1 <= hari <= 28:
            raise ValueError('Tanggal bulanan harus 1 sampai 28, supaya selalu ada di setiap bulan.')
    else:
        hari = None
    return jenis, jam, hari


def _periode(jenis, waktu):
    """Kunci periode sebuah waktu: harian = tanggal, mingguan = (tahun, minggu), bulanan = (tahun, bulan)."""
    if jenis == 'harian':
        return (waktu.year, waktu.month, waktu.day)
    if jenis == 'mingguan':
        iso = waktu.isocalendar()
        return (iso[0], iso[1])
    return (waktu.year, waktu.month)


def jam_di(waktu, jam):
    """Waktu yang sama dengan jam:menit rutin."""
    jam_int, menit = parse_jam(jam)
    return waktu.replace(hour=jam_int, minute=menit, second=0, microsecond=0)


def jadwal_di_periode(jenis, jam, hari, sekarang):
    """Waktu jam rutin pada periode `sekarang`; None bila periode ini tidak memuat jam itu.

    Contoh: rutin mingguan hari Senin, diperiksa pada hari Selasa — minggu ini sudah lewat;
    jadwal_berikut yang menggesernya ke minggu depan.
    """
    if jenis == 'harian':
        return jam_di(sekarang, jam)
    if jenis == 'mingguan':
        geser = _ke_angka(hari) - sekarang.weekday()
        kandidat = jam_di(sekarang + timedelta(days=geser), jam)
        return kandidat if _periode('mingguan', kandidat) == _periode('mingguan', sekarang) else None
    kandidat = jam_di(sekarang.replace(day=_ke_angka(hari)), jam)
    return kandidat if _periode('bulanan', kandidat) == _periode('bulanan', sekarang) else None


def jadwal_berikut(jenis, jam, hari, dari):
    """Waktu jalan berikutnya setelah `dari` (dipakai tampilan + pengejaran ketinggalan)."""
    kandidat = jadwal_di_periode(jenis, jam, hari, dari)
    if kandidat is not None and kandidat > dari:
        return kandidat
    if jenis == 'harian':
        lanjut = dari + timedelta(days=1)
    elif jenis == 'mingguan':
        lanjut = dari + timedelta(days=7)
    else:
        bulan, tahun = dari.month + 1, dari.year
        if bulan > 12:
            bulan, tahun = 1, tahun + 1
        lanjut = dari.replace(year=tahun, month=bulan, day=1)
    kandidat = jadwal_di_periode(jenis, jam, hari, lanjut)
    if kandidat is not None:
        return kandidat
    for _ in range(7):                      # mingguan: geser sampai hari yang diminta ketemu
        lanjut += timedelta(days=1)
        kandidat = jadwal_di_periode(jenis, jam, hari, lanjut)
        if kandidat is not None:
            return kandidat
    return jam_di(lanjut, jam)


def perlu_jalan(rutin, sekarang, toleransi_menit=TOLERANSI_MENIT):
    """(perlu_jalan, terlambat) untuk satu rutin pada waktu `sekarang`.

    Sekali per periode: bila rutin sudah dijalankan pada periode ini (hari/minggu/bulan yang sama),
    ia tidak dijalankan lagi sampai periode berikutnya.
    """
    if not rutin.get('aktif', True):
        return False, False
    jenis = str(rutin.get('jenis') or 'harian')
    slot = jadwal_di_periode(jenis, rutin.get('jam'), rutin.get('hari'), sekarang)
    if slot is None or sekarang < slot:
        return False, False
    periode_sekarang = _periode(jenis, sekarang)
    terakhir = baca_waktu(rutin.get('last_run_at'))
    if terakhir is not None and _periode(jenis, terakhir) == periode_sekarang:
        return False, False
    dibuat = baca_waktu(rutin.get('created_at'))
    if terakhir is None and dibuat is not None and dibuat > slot:
        return False, False          # dibuat setelah jamnya lewat → mulai periode berikutnya
    return True, (sekarang - slot) > timedelta(minutes=toleransi_menit)


def ringkas_jadwal(rutin):
    """Kalimat pendek berbahasa awam, mis. 'Setiap Senin, 07:30'."""
    jenis = str(rutin.get('jenis') or 'harian')
    jam = str(rutin.get('jam') or JAM_BAWAAN)
    if jenis == 'mingguan':
        hari = rutin.get('hari')
        nama = HARI_NAMA[_ke_angka(hari)] if str(hari or '').strip().isdigit() and 0 <= _ke_angka(hari) <= 6 else 'Senin'
        return f'Setiap {nama}, {jam}'
    if jenis == 'bulanan':
        return f'Setiap tanggal {_ke_angka(rutin.get('hari') or 1)}, {jam}'
    return f'Setiap hari, {jam}'


def jadwal_berikut_teks(rutin, sekarang, toleransi_menit=TOLERANSI_MENIT):
    """Kapan ia akan jalan berikutnya (teks ramah), atau '-' bila tidak aktif."""
    if not rutin.get('aktif', True):
        return '-'
    berikut = jadwal_berikut(str(rutin.get('jenis') or 'harian'), rutin.get('jam'), rutin.get('hari'), sekarang)
    return berikut.strftime('%Y-%m-%d %H:%M')
