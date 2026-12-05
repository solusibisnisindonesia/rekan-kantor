"""Pagu biaya bulanan.

Aturan tunggal dipakai bersama oleh server (penjaga sebelum pekerjaan berbayar), antarmuka
(lewat /api/state), dan uji otomatis. Pembukuan dalam dolar.

Aturan yang disengaja:
- Simulasi tidak pernah dihentikan: panggilan mode mock tidak menambah biaya, jadi pengguna
  tidak terkunci dari aplikasinya sendiri.
- Biaya yang belum diketahui tidak pernah diperlakukan sebagai nol; jumlahnya dilaporkan
  terpisah supaya tidak ada kesan "gratis".
"""
from . import config, db

KEADAAN_TANPA_BATAS = 'tanpa-batas'
KEADAAN_AMAN = 'aman'
KEADAAN_PERINGATAN = 'peringatan'
KEADAAN_PENUH = 'penuh'

LABEL_KEADAAN = {
    KEADAAN_TANPA_BATAS: 'Tanpa batas',
    KEADAAN_AMAN: 'Aman',
    KEADAAN_PERINGATAN: 'Mendekati batas',
    KEADAAN_PENUH: 'Batas tercapai',
}


class BudgetHabis(Exception):
    """Pekerjaan berbayar ditolak karena pagu biaya bulan ini sudah tercapai."""


def status(batas, terpakai, persen_peringatan=None):
    """Keadaan pagu dari batas dan pemakaian berjalan (keduanya dolar)."""
    ambang = persen_peringatan if persen_peringatan is not None else config.WARN_PERCENT_DEFAULT
    terpakai = max(0.0, float(terpakai or 0))
    if not batas:
        return {'batas': None, 'terpakai': terpakai, 'sisa': None, 'persen': None,
                'keadaan': KEADAAN_TANPA_BATAS, 'persen_peringatan': ambang}
    batas = float(batas)
    persen = terpakai / batas * 100 if batas else 0.0
    if terpakai >= batas:
        keadaan = KEADAAN_PENUH
    elif persen >= ambang:
        keadaan = KEADAAN_PERINGATAN
    else:
        keadaan = KEADAAN_AMAN
    return {'batas': batas, 'terpakai': terpakai, 'sisa': max(0.0, batas - terpakai),
            'persen': round(persen, 2), 'keadaan': keadaan, 'persen_peringatan': ambang}


def boleh_jalan(keadaan, mode='live'):
    """Boleh memulai pekerjaan baru? (mode 'mock'/'simulasi' tidak pernah dihentikan.)"""
    if str(mode or '').lower() in ('mock', 'simulasi'):
        return True, ''
    if keadaan == KEADAAN_PENUH:
        return False, ('Batas biaya bulan ini sudah tercapai. Pekerjaan berbayar baru dihentikan; '
                       'naikkan batas di Setelan untuk melanjutkan, atau pakai mode Simulasi.')
    return True, ''


def pesan_keadaan(hasil):
    """Kalimat pendek berbahasa awam untuk pengguna."""
    keadaan = hasil['keadaan']
    if keadaan == KEADAAN_TANPA_BATAS:
        return 'Belum ada batas biaya bulanan. Isi di Setelan bila ingin dibatasi.'
    batas, terpakai = hasil['batas'], hasil['terpakai']
    rupiah = lambda nilai: f'${nilai:,.2f}' if nilai >= 0 else '-'
    if keadaan == KEADAAN_PENUH:
        return (f'Batas biaya bulan ini sudah tercapai ({rupiah(terpakai)} dari {rupiah(batas)}). '
                'Pekerjaan berbayar baru dihentikan sampai batas dinaikkan.')
    if keadaan == KEADAAN_PERINGATAN:
        return (f'Biaya bulan ini sudah {hasil["persen"]:.0f}% dari batas '
                f'({rupiah(terpakai)} dari {rupiah(batas)}).')
    return f'Bulan ini terpakai {rupiah(terpakai)} dari batas {rupiah(batas)}.'


def sekarang(mode='live'):
    """Keadaan pagu saat ini, siap dipakai server maupun mesin agen."""
    try:
        batas = config.parse_usd_limit(db.get_setting('biaya_batas_usd', ''), None)
    except ValueError:
        batas = None
    try:
        ambang = config.parse_warn_percent(db.get_setting('biaya_peringatan_persen', ''),
                                           config.WARN_PERCENT_DEFAULT)
    except ValueError:
        ambang = config.WARN_PERCENT_DEFAULT
    bulan = db.usage_month()
    hasil = status(batas, bulan['terpakai'], ambang or config.WARN_PERCENT_DEFAULT)
    boleh, alasan = boleh_jalan(hasil['keadaan'], mode=mode)
    hasil.update({
        'boleh': boleh,
        'alasan': alasan,
        'pesan': alasan or pesan_keadaan(hasil),
        'label': LABEL_KEADAAN[hasil['keadaan']],
        'bulan': bulan['bulan'],
        'tercatat': bulan['tercatat'],
        'estimasi': bulan['estimasi'],
        'belum_diketahui': bulan['belum_diketahui'],
        'panggilan': bulan['panggilan'],
        'panggilan_simulasi': bulan['panggilan_simulasi'],
        'mode': mode,
        'catatan': config.USD_LIMIT_NOTE,
    })
    return hasil
