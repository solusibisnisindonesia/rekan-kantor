# Rekan Kantor — Asisten usaha untuk UMKM

Buat naskah promosi dari informasi usaha Anda, periksa hasilnya, lalu salin atau unduh untuk digunakan. Rekan Kantor berbahasa Indonesia dan berjalan di komputer sendiri: **satu instalasi untuk satu usaha, tanpa membuat akun pelanggan**.

**Versi 1.4.0 · Aplikasi lokal SolusiBisnis.com · Gratis dipakai, lisensi MIT**

![Uji](https://github.com/solusibisnisindonesia/rekan-kantor/actions/workflows/uji.yml/badge.svg)

![Ruang usaha UMKM: profil usaha dan naskah promosi yang sudah ditinjau — data contoh, bukan usaha pelanggan](docs/tampilan-usaha-v1.3.jpg)

## Mulai di Windows

1. Pasang **Python 3.12 atau lebih baru** dari [situs resmi Python](https://www.python.org/downloads/windows/). Aktifkan pilihan **Add Python to PATH** saat pemasangan.
2. Di halaman repositori ini, pilih **Code → Download ZIP**, kemudian ekstrak ZIP ke folder di komputer. Buka folder yang berisi `install.bat`.
3. Klik dua kali **`install.bat`**. Persiapan pertama memerlukan internet untuk mengunduh paket Python. Tunggu sampai muncul pesan selesai.
4. Klik dua kali **`run.bat`**. Browser membuka [ruang usaha Anda](http://127.0.0.1:8765) setelah aplikasi siap.

Untuk pemakaian berikutnya cukup buka `run.bat`. Biarkan jendela server terbuka; tekan **Ctrl+C** untuk berhenti. Mode awal adalah **contoh simulasi**, sehingga Anda bisa mencoba tanpa kunci API atau biaya AI.

Jika Python baru dipasang tetapi belum ditemukan, tutup jendela pemasangan lalu coba kembali. Jika port dipakai versi aplikasi lama, hentikan server lama terlebih dahulu. Launcher tidak menghentikan program lain.

## Promosi pertama dalam tiga langkah

1. **Kenalkan usaha.** Isi nama, produk/jasa, calon pembeli, gaya bahasa, dan kontak opsional. Klik **Simpan profil usaha**.
2. **Buat promosi.** Pilih WhatsApp, Instagram, atau deskripsi produk toko online. Tulis tujuan dan fakta seperti harga, wilayah layanan, atau periode penawaran.
3. **Tinjau dan gunakan.** Periksa naskah. Jika diubah, klik **Simpan revisi**, lalu **Setujui naskah**. Tombol **Salin teks** dan **Unduh .txt** aktif setelah persetujuan.

Contoh latihan: usaha *Dapur Bu Rina*, produk *nasi kotak rumahan*, calon pembeli *karyawan di Bekasi*, informasi *Rp25.000 per kotak, pesan H-1*. Semua data pada tangkapan layar adalah data contoh.

Promosi tersimpan dapat dibuka kembali. Revisi membuat versi baru dan meminta persetujuan ulang. Versi terdahulu tetap dapat dibaca. Perubahan profil usaha berlaku untuk promosi baru, sementara promosi lama menyimpan profil saat dibuat.

## Kirim lewat WhatsApp

Setelah naskah **disetujui**, tekan **Kirim lewat WhatsApp**. WhatsApp terbuka di tab baru dengan naskah sudah terisi, Anda memilih kontak atau grup tujuan, memeriksa sekali lagi, lalu menekan **Kirim** di WhatsApp.

- Yang terkirim hanya bagian **"Naskah siap ditinjau"** — catatan kerja di dalam draf (ringkasan brief, petunjuk kanal, kelengkapan data) **tidak** ikut dikirim ke pelanggan.
- Penanda markdown dirapikan agar enak dibaca di WhatsApp: judul jadi teks biasa, tebal memakai gaya WhatsApp (`*tebal*`).
- **Tidak ada pengiriman otomatis**: aplikasi tidak menghubungi WhatsApp API, tidak memerlukan kunci tambahan, dan tidak menambah biaya. Andalah yang menekan Kirim.

## Contoh gaya saya

Sudah punya naskah yang Anda suka? Setujui versi itu, lalu tekan **Pakai sebagai contoh gaya**. Naskah berikutnya menyusun gaya tulisan mengikuti contoh tersebut — panjang kalimat, sapaan, dan kerangkanya mirip — tanpa menyalin isinya.

- Maksimal **5 contoh**, terlama dipakai lebih dulu.
- Hanya versi yang **sudah disetujui** yang bisa dijadikan contoh; ini menjaga agar acuannya benar-benar naskah yang Anda setujui.
- **Cabut** kapan saja. Mencabut contoh tidak menghapus naskahnya.
- Contoh gaya ikut dikirim ke penyedia AI saat membuat naskah mode Live, karena itu **gunakan contoh yang tidak memuat data rahasia**.

## Rutinitas: Sobis menyiapkan, Anda menyetujui

Di halaman usaha ada bagian **Rutinitas**. Isi judul, kanal, tujuan, dan informasi yang harus disebutkan,
lalu pilih jadwalnya:

- **satu kali per periode** — sekali sehari, sekali seminggu, atau sekali sebulan;
- jadwal yang **terlewat dikejar sekali** saat aplikasi dibuka lagi dan ditandai *terlambat*
  (aplikasi ini hanya hidup saat dibuka, tidak berjalan diam-diam di belakang);
- naskah hasil rutin masuk ke daftar draf dan **tetap menunggu persetujuan Anda** — tidak ada
  naskah yang terkirim atau disetujui sendiri;
- **tanpa biaya diam-diam**: rutin hanya memakai API berbayar bila Anda memberi izin pada rutin itu.
  Tanpa izin, naskahnya disusun dengan mode contoh. **Batas biaya bulanan** tetap berlaku, dan bila
  batas tercapai rutin berhenti dengan alasan yang dicatat di kartunya.

Tombol **Jalankan sekarang** berguna untuk mencoba tanpa menunggu jadwal, dan **Ubah/Hapus** ada di
setiap kartu rutin.

## Batas biaya AI

Mode Live memakai kunci API dan saldo Anda sendiri. Supaya tagihan tidak membengkak tanpa terasa, isi batas bulanan di **Kantor & pengaturan AI → Setelan → Batas biaya bulanan**:

- **Batas biaya bulanan (USD)** — kosongkan bila tidak ingin dibatasi.
- **Mulai memperingatkan pada (%)** — bawaan 80%.

Cara kerjanya:

- Biaya dihitung dari **catatan pemakaian bulan berjalan** (bulan kalender).
- Di 80% batas, halaman usaha dan panel Pemakaian menampilkan peringatan berwarna.
- Di **100% batas**, pembuatan promosi berbayar baru **dihentikan** dengan pesan yang jelas. Naikkan batas atau pindah ke mode contoh untuk melanjutkan.
- **Mode contoh/simulasi tidak pernah dihentikan** dan tidak menambah biaya.
- Biaya yang **belum diketahui** (data lama atau tarif yang belum terverifikasi) dihitung **terpisah** dan tidak diperlakukan sebagai nol, supaya tidak ada kesan "gratis".

## Mode contoh dan AI

| Mode | Cara kerja |
|---|---|
| **Contoh simulasi** | Menyusun pola teks sederhana dari isian Anda. Tidak memanggil AI, tidak memerlukan akun penyedia, dan tidak menalar tujuan promosi. Hasil selalu diberi label contoh. |
| **AI / Live** | Mengirim profil usaha dan arahan promosi ke OpenRouter dengan kunci API milik Anda. Membutuhkan internet, model yang tersedia, saldo penyedia, dan persetujuan biaya. |

Untuk mengaktifkan AI, buka **Kantor & pengaturan AI → Setelan**. Isi kunci OpenRouter sendiri, simpan, pilih Live, dan konfirmasi penggunaan berbayar. Menyimpan kunci saja tidak mengaktifkan AI. Kembali ke beranda usaha melalui **Kembali ke usaha saya**, lalu tekan **Perbarui** jika mode belum berubah. Setiap pembuatan promosi dalam mode Live juga meminta persetujuan biaya.

Daftar model memakai snapshot manual dari [endpoint resmi OpenRouter](https://openrouter.ai/api/v1/models), diperiksa pada 23 November 2026. Ketersediaan dan tarif dapat berubah; Anda bisa memasukkan ID model sendiri. Mode Live telah diuji dengan transport sintetis, **belum dengan panggilan berbayar sungguhan**. Pemakaian tercatat di menu **Pemakaian**, dengan biaya tercatat, estimasi, dan biaya belum diketahui dipisahkan. Permintaan gagal pun mungkin dikenakan biaya oleh penyedia.

Jika server dijalankan dengan `LLM_MODE=mock`, Live dikunci sampai server dihentikan dan variabel tersebut dihapus. Mode contoh tetap tersedia tanpa jaringan setelah dependensi terpasang.

## Data Anda

- Profil, promosi, versi naskah, percakapan, dan pemakaian disimpan dalam SQLite di `data/kantor_sobis.db`.
- Kunci API yang diisi melalui Setelan disimpan di database lokal dan **belum dienkripsi sebagai vault**. Jangan membagikan database, `.env`, atau cadangan privat.
- Untuk mencadangkan, **hentikan aplikasi terlebih dahulu**, kemudian salin seluruh folder `data` ke tempat privat. Untuk memulihkan, hentikan aplikasi dan kembalikan folder cadangan dari versi yang cocok.
- Aplikasi mendengarkan `127.0.0.1` secara default. Aplikasi ini ditujukan untuk komputer pribadi dan belum untuk akses internet publik.
- Jawaban API **tidak disimpan di cache peramban** (memuat data usaha Anda), dan halamannya **menolak ditampilkan di dalam bingkai** situs lain (anti-clickjacking).

GitHub publik membagikan kode aplikasi. Setiap orang menjalankan salinannya sendiri. Tidak ada pendaftaran pelanggan, langganan, atau konsol pengelola pelanggan pada versi ini.

## Fitur tambahan: konsol kantor

[Konsol kantor](http://127.0.0.1:8765/kantor) menyediakan kantor virtual, tim agen, chat, papan tugas, usulan memori, dan rincian pemakaian. Fitur ini opsional untuk pengguna yang ingin mengatur pekerjaan lebih jauh. Promosi pada beranda memiliki riwayat sendiri; tidak otomatis menjadi tugas pada papan agen.

### Tim agen: peran jelas, izin terkendali

Setiap agen punya peran, model, dan batas tindakan sendiri. Anda menentukan siapa yang boleh mengusulkan dan siapa yang boleh bertindak.

![Tim agen dengan peran, model, dan batas tindakan — data contoh](docs/tampilan-tim-agen-v1.3.jpg)

### Ruang kerja: mendelegasikan pekerjaan

Beri arahan dalam percakapan tim. Pesan umum diteruskan ke koordinator, yang membagikannya menjadi tugas. Kantor virtual menampilkan keadaan setiap agen: siap, bekerja, atau gagal.

![Ruang kerja: kantor virtual dan percakapan tim — data contoh](docs/tampilan-ruang-kerja-v1.3.jpg)

### Papan tugas: memantau hasil

Status kartu berasal dari mesin pekerjaan, bukan pemindahan kartu manual. Setiap tugas bergerak dari **Mengantre**, **Dikerjakan**, **Selesai**, hingga **Gagal**, dengan jejak hasil dan alasan kegagalan bila ada.

![Papan tugas dengan empat kolom status — data contoh](docs/tampilan-papan-tugas-v1.3.jpg)

Versi awal konsol dapat dilihat di [tangkapan layar v1.1](docs/tampilan-v1.1.png). Catatan rilis tersedia di [CHANGELOG.md](CHANGELOG.md).

## Untuk pengembang

FastAPI, SQLite, JavaScript tanpa proses build, dan Server-Sent Events pada konsol agen. Beranda usaha menggunakan endpoint `/api/business`, profil lokal tunggal, serta versi naskah yang disimpan secara transaksional.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:LLM_MODE = 'mock'
.\.venv\Scripts\python.exe launcher.py
```

Tes backend memakai database sementara dan memblokir transport jaringan pada kontrak yang relevan. Tes Live menggunakan kredensial sintetis, tanpa panggilan AI berbayar. Node.js diperlukan untuk tes konsol.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py'
.\.venv\Scripts\python.exe tests\check.py
node --test tests/test_ui_contract.js tests/test_office.js
```

## Kalau ingin dibantu

Kode ini gratis (MIT) dan bisa Anda jalankan sendiri di komputer Anda. Kalau lebih suka dibantu, SolusiBisnis.com menyediakan:

- **Pemasangan** di komputer atau server Anda sampai aplikasi jalan dan siap dipakai.
- **Pelatihan** pemakaian untuk Anda dan tim: alur promosi, gaya bahasa, dan kebiasaan meninjau hasil sebelum dibagikan.
- **Operasi & perawatan**: pembaruan versi, cadangan terjadwal, dan penanganan gangguan.
- **Pemisahan data banyak usaha**: bila Anda mengelola beberapa usaha atau beberapa klien, kami siapkan versi yang memisahkan data setiap usaha, lengkap dengan akun, peran Pemilik/Pegawai, dan konsol pengendali.

Yang ditawarkan adalah **jasa**, bukan lisensi: kodenya tetap bebas dipakai, diubah, dan dibagikan ulang oleh siapa pun.

## Lisensi

MIT. Silakan pakai, ubah, dan bagikan ulang kode ini, termasuk untuk usaha Anda sendiri. Ketentuan lengkap ada di [LICENSE](LICENSE).

## Batas versi ini

Fokus pertama adalah promosi teks. Aplikasi belum membuat gambar/video, mengirim WhatsApp, atau menerbitkan posting secara otomatis. Salin atau unduh hasil, lalu bagikan sendiri setelah diperiksa. Mode contoh hanya membantu mencoba alur; mutu naskah AI bergantung pada model dan isian pengguna.
