"""Halaman Keputusan: satu tempat berisi hal-hal yang menunggu keputusan manusia.

Empat macam isinya:
- naskah promosi yang belum disetujui;
- batas biaya bulanan yang mendekati atau sudah tercapai;
- rutinitas yang gagal atau terlambat;
- usulan memori yang belum disetujui.

Berkas ini MURNI: ia hanya menghitung dari data yang sudah diambil pemanggil — tanpa basis
data, tanpa jaringan — supaya aturannya mudah diuji dan sama persis di kedua salinan aplikasi
(privat multi-ruang dan publik satu usaha). Aplikasi tidak pernah memutuskan sendiri; ia hanya
menaruh hal yang menunggu tindakan manusia di satu tempat. Keputusan tetap milik pemilik usaha.
"""

TINGKAT = ('penting', 'perhatian', 'biasa')
_BOBOT_TINGKAT = {nama: i for i, nama in enumerate(TINGKAT)}
_BOBOT_JENIS = {'biaya': 0, 'rutin': 1, 'naskah': 2, 'memori': 3}
BATAS_TEKS = 160

LABEL_NASKAH = {'gagal': 'Penyusunan gagal', 'revisi': 'Revisi berjalan',
                'menunggu': 'Naskah menunggu persetujuan'}
KET_NASKAH = {
    'gagal': 'Versi terakhir belum berhasil disusun. Buka draf promosi untuk mencoba ulang.',
    'revisi': 'Permintaan revisi Anda belum selesai dan belum disetujui.',
    'menunggu': 'Versi terbaru siap ditinjau sebelum dipakai.',
}
TINGKAT_NASKAH = {'gagal': 'penting', 'revisi': 'perhatian', 'menunggu': 'biasa'}


def bersih(teks, batas=BATAS_TEKS):
    """Rapikan teks jadi satu baris; None/'' menjadi ''. Dipotong agar rapi di kartu."""
    return ' '.join(str(teks if teks is not None else '').split())[:batas]


def butir(jenis, tingkat, judul, keterangan):
    """Satu butir keputusan. Tingkat di luar daftar diturunkan ke 'biasa' supaya aman."""
    return {'jenis': jenis,
            'tingkat': tingkat if tingkat in _BOBOT_TINGKAT else 'biasa',
            'judul': bersih(judul, 120),
            'keterangan': bersih(keterangan)}


def dari_naskah(naskah):
    """Butir untuk tiap naskah yang belum disetujui.

    `naskah` adalah daftar {'judul', 'keadaan'} dengan keadaan 'gagal' | 'revisi' | 'menunggu'.
    Pemanggil sudah menyaring draf yang sudah disetujui — berkas ini tidak menyentuh basis data.
    """
    hasil = []
    for item in naskah or ():
        keadaan = str(item.get('keadaan') or 'menunggu').lower()
        if keadaan not in TINGKAT_NASKAH:
            keadaan = 'menunggu'
        judul = bersih(item.get('judul'), 80) or 'Tanpa judul'
        hasil.append(butir('naskah', TINGKAT_NASKAH[keadaan],
                           LABEL_NASKAH[keadaan] + ': ' + judul, KET_NASKAH[keadaan]))
    return hasil


def dari_rutin(rutin):
    """Butir untuk tiap rutinitas yang gagal (dihentikan) atau terlambat."""
    hasil = []
    for item in rutin or ():
        catatan = bersih(item.get('last_note'))
        judul = bersih(item.get('title'), 80) or 'Tanpa judul'
        if 'dihentikan' in catatan:
            hasil.append(butir('rutin', 'penting', 'Rutinitas gagal: ' + judul,
                               catatan or 'Rutinitas dihentikan sebelum menyusun naskah.'))
        elif 'terlambat' in catatan:
            hasil.append(butir('rutin', 'perhatian', 'Rutinitas terlambat: ' + judul,
                               catatan or 'Jadwal rutinitas ini terlewat.'))
    return hasil


def dari_biaya(pagu):
    """Butir tunggal bila pagu biaya mendekati (peringatan) atau tercapai (penuh)."""
    if not pagu:
        return []
    keadaan = str(pagu.get('keadaan') or '')
    pesan = bersih(pagu.get('pesan'))
    if keadaan == 'penuh':
        return [butir('biaya', 'penting', 'Batas biaya bulan ini tercapai',
                      pesan or 'Pekerjaan berbayar baru dihentikan sampai batas dinaikkan.')]
    if keadaan == 'peringatan':
        return [butir('biaya', 'perhatian', 'Biaya mendekati batas bulan ini',
                      pesan or 'Biaya bulan ini mendekati batas yang Anda tetapkan.')]
    return []


def dari_memori(memori):
    """Satu butir ringkas untuk usulan memori yang belum disetujui."""
    daftar = list(memori or ())
    if not daftar:
        return []
    nama = [bersih(item.get('key'), 60) for item in daftar]
    nama = [teks for teks in nama if teks]
    keterangan = ('Tim mengusulkan: ' + '; '.join(nama[:3]) + '.') if nama else 'Tim mengusulkan catatan baru.'
    return [butir('memori', 'biasa', str(len(daftar)) + ' usulan memori menunggu persetujuan', keterangan)]


def susun(*, naskah=(), rutin=(), pagu=None, memori=()):
    """Gabung keempat sumber menjadi satu daftar, yang paling mendesak lebih dulu."""
    semua = dari_biaya(pagu) + dari_rutin(rutin) + dari_naskah(naskah) + dari_memori(memori)
    semua.sort(key=lambda b: (_BOBOT_TINGKAT.get(b['tingkat'], 9),
                              _BOBOT_JENIS.get(b['jenis'], 9), b['judul']))
    return semua


def ringkas(butir_list):
    """Hitungan per tingkat + total, untuk kartu ringkasan dan lencana menu."""
    jumlah = {nama: 0 for nama in TINGKAT}
    for item in butir_list or ():
        if item.get('tingkat') in jumlah:
            jumlah[item['tingkat']] += 1
    return {'total': len(butir_list or ()), **jumlah}
