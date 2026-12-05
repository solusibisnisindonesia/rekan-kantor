# Perubahan Rekan Kantor

## Halaman Keputusan — "Perlu keputusan Anda"

- **Kartu baru "Perlu keputusan Anda"** di halaman usaha: satu tempat berisi hal yang menunggu
  tindakan Anda — **naskah** yang belum disetujui, **batas biaya** bulanan yang mendekati/tercapai,
  **rutinitas** yang gagal atau terlambat, dan **usulan memori**.
- Tiap butir diberi label tingkat (**Penting / Perhatikan / Biasa**) dan punya tautan ke tempat
  tindakannya (Tinjau & gunakan, Rutinitas, Promosi, atau Memori). Kartu hanya **membaca** data:
  tidak menyetujui, tidak mengirim, tidak memakai API berbayar, dan tidak menayangkan harga.
- Kartu muncul hanya bila memang ada yang menunggu; bila tidak ada, kartu disembunyikan.
- Uji: `tests/test_keputusan.py` + kontrak antarmuka kartu Keputusan.

## Rutinitas — kerja berulang terjadwal

- **Bagian baru "Rutinitas"** di halaman usaha: atur **judul**, **kanal**, **tujuan**, dan **informasi yang
  harus disebutkan**, lalu pilih jadwal **setiap hari / setiap minggu / setiap bulan** beserta jamnya.
  Pada jadwal itu aplikasi menyiapkan naskah promosi sendiri — hasilnya masuk daftar draf dan **tetap
  menunggu persetujuan Anda**, persis seperti pembuatan promosi manual.
- **Sekali per periode.** Rutin berjalan sekali sehari, sekali seminggu, atau sekali sebulan. Tidak ada
  penumpukan naskah walau aplikasi lama tidak dibuka.
- **Jadwal terlewat dikejar sekali.** Aplikasi ini hanya hidup saat dibuka; jadwal yang bolong dijalankan
  sekali saat aplikasi hidup lagi dan ditandai **terlambat** pada kartunya — bukan berkali-kali berturut-turut.
- **Tanpa biaya diam-diam.** Rutin hanya memakai API berbayar bila Anda **memberi izin** pada rutin itu
  (kotak centang di formulirnya). Tanpa izin, naskah disusun **mode contoh** (tanpa biaya) dan kartunya
  menyatakan *Mode contoh (tanpa biaya)*. **Batas biaya bulanan** tetap berlaku: bila batas tercapai,
  rutin dihentikan dan alasannya dicatat di kartu — dan penolakan itu **bukan** berarti sudah dijalankan.
- Tombol **Jalankan sekarang** untuk mencoba tanpa menunggu jadwal, plus **Ubah** dan **Hapus**.
- Uji bertambah: **71 uji Python** (15 khusus Rutinitas), **40 pemeriksaan** `tests/check.py`, dan
  **37 uji antarmuka Node**.

## 1.4.0 — Pagu biaya bulanan, contoh gaya, uji otomatis

## 1.4.0 — Pagu biaya bulanan, contoh gaya, uji otomatis

- **Batas biaya bulanan (pagu).** Isi di **Kantor & pengaturan AI → Setelan → Batas biaya bulanan**: batas dalam dolar dan persen kapan peringatan muncul (bawaan 80%). Pada 100% batas, pembuatan promosi berbayar baru **dihentikan** sampai batas dinaikkan; **mode contoh/simulasi tidak pernah dihentikan**, jadi Anda tidak terkunci dari aplikasinya sendiri. Biaya dihitung dari catatan pemakaian bulan berjalan; biaya yang belum diketahui dilaporkan terpisah dan **tidak** dianggap nol. Keadaannya tampil di panel **Pemakaian** dan di halaman usaha.
- **Contoh gaya saya.** Setujui satu versi naskah, lalu tekan **Pakai sebagai contoh gaya**. Naskah berikutnya (mode AI) mengikuti gaya tulisan itu — panjang kalimat, sapaan, dan kerangkanya — tanpa menyalin isinya. Maksimal 5 contoh, bisa dicabut kapan saja; mencabut contoh tidak menghapus naskahnya.
- **Uji otomatis di GitHub** (`.github/workflows/uji.yml`): `unittest discover` (52 uji), `tests/check.py` (31 pemeriksaan), dan uji antarmuka Node (34 uji) berjalan pada setiap dorongan dan permintaan tarik. Sebelumnya uji hanya berjalan bila dijalankan manual.
- **Nomor versi versi gratis ini berdiri sendiri** (ditampilkan di `/api/health` dan panel aplikasi) dan tidak mengikuti versi layanan privat.
- **Kirim lewat WhatsApp satu klik.** Setelah naskah disetujui, tekan **Kirim lewat WhatsApp**: WhatsApp terbuka di tab
  baru dengan **hanya bagian "Naskah siap ditinjau"** sudah terisi — catatan kerja di draf (ringkasan brief, petunjuk
  kanal, kelengkapan data) tidak ikut dikirim. Pemilik memilih kontak atau grup lalu menekan **Kirim** sendiri:
  tanpa API, tanpa biaya, tanpa pengiriman otomatis. Penanda markdown dibersihkan agar rapi di WhatsApp
  (judul jadi teks biasa, tebal memakai gaya `*tebal*`). Tautannya tautan biasa, jadi tidak bisa diblokir pop-up.
- **Pengamanan menyeluruh** (hasil tinjauan berkas bersama dengan versi layanan): header keamanan dasar pada setiap jawaban (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin`), jawaban API tidak disimpan di cache peramban, dan pesan galat 422 tetap tidak memantulkan isian pengguna. Uji baru: `tests/test_keamanan_http.py`.
- **Antarmuka memeriksa batas biaya sebelum mengirim** (`parseUsdLimit`, `warnPercent`): angka ngawur ditolak lebih awal dengan pesan yang sama seperti server, dan nilai disimpan dalam bentuk kanonik.
- **Launcher tidak lagi mengimpor aplikasi** (`VERSI_DIHARAPKAN`): bila aplikasi gagal dimuat, launcher tetap bisa memberi pesan yang jelas. Ada uji yang menjaga nomor versinya sejalan dengan aplikasi.
- **README**: bagian "Contoh gaya saya", "Batas biaya AI", dan "Kalau ingin dibantu" (layanan pemasangan, pelatihan, operasi, pemisahan data — yang ditawarkan jasa, bukan lisensi).

## 1.3.0 — Nama baru: Rekan Kantor

- Aplikasi kini bernama **Rekan Kantor** (sebelumnya Kantor Sobis). Cara pakai tidak berubah; profil usaha dan promosi yang tersimpan tetap terbaca.
- Koordinator di dalam aplikasi tetap bernama **Sobis**, dan mereknya tetap **SolusiBisnis.com**.
- Perbaikan tata letak beranda: urutan langkah kini benar 01 → 02 → 03 pada layar lebar (sebelumnya kartu 03 tampil di samping 01, sehingga nomor terbaca melompat).

## 1.2.0 — Ruang usaha untuk pemula UMKM

- Beranda baru: profil satu usaha, formulir promosi, tinjau hasil, dan riwayat lokal tanpa pendaftaran.
- Tiga format awal: pesan WhatsApp, caption Instagram, dan deskripsi toko online.
- Contoh deterministik tanpa API; mode AI memakai OpenRouter dengan persetujuan biaya per pembuatan promosi.
- Revisi manual disimpan sebagai versi baru. Versi terbaru harus disetujui sebelum ekspor; revisi membatalkan persetujuan sebelumnya.
- Profil dan arahan disimpan bersama tiap promosi agar perubahan profil tidak mengubah pekerjaan lama.
- Penolakan revisi dari tab yang tertinggal, penyamaran kesalahan penyedia, dan pencatatan biaya termasuk panggilan gagal.
- Konsol agen tetap tersedia di `/kantor`; tombol kembali menuju beranda usaha.
- `install.bat` untuk pemasangan pertama dan `run.bat` untuk pemakaian berikutnya.
- Daftar model diganti dengan snapshot model yang diperiksa melalui endpoint resmi OpenRouter; biaya tetap estimasi manual bila penyedia tidak melaporkannya.
- Tes baru untuk alur UMKM; tes konsol menormalkan format baris Windows sebelum memuat pengontrol.

## 1.1.0 — Konsol profesional lokal

- Tujuh halaman operasional, navigasi responsif, branding SolusiBisnis.com, dialog aksesibel, dan draf yang bertahan saat berpindah halaman.
- Kantor isometrik baru dengan zona berhalaman, profil agen, dan rendering berdasarkan keadaan nyata.
- Papan tugas lengkap dengan hasil dan kegagalan yang tidak disamarkan sebagai selesai.
- Tepat satu koordinator aktif, izin tool di server, validasi payload, dan perlindungan perubahan saat antrean sibuk.
- Memori menampilkan penolakan/penggantian; persetujuan key baru menggantikan fakta aktif lama secara atomik.
- Ledger pemakaian terpisah dari chat: tool-only, simulasi/live/data lama, biaya tercatat/estimasi/belum diketahui.
- Aktivasi Live memerlukan pilihan dan konfirmasi pengguna. Kesalahan provider disanitasi.
- Migrasi tambahan versi skema 3, recovery pekerjaan terputus, serta launcher menunggu kesehatan server sebelum membuka browser.
- Tidak ada dependensi/aset baru yang diunduh, tidak ada perubahan domain/VPS, dan belum ada klaim siap produksi publik.
