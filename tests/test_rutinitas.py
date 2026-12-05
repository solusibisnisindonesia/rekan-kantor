"""Kontrak Rutinitas: kerja berulang terjadwal yang hanya MENYIAPKAN naskah.

Yang dijaga:
- hitungan jadwal murni (harian/mingguan/bulanan), termasuk aturan sekali per periode;
- jadwal terlewat dikejar sekali dan ditandai terlambat;
- menjalankan rutin membuat draf versi 1 yang BELUM disetujui;
- tanpa izin khusus, rutin tidak memakai API berbayar walau mode Live menyala;
- batas biaya bulanan menghentikan rutin, dan penolakan tidak dihitung sebagai sudah jalan.

Jaringan sungguhan dilarang di sini.
"""
import os
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import httpx

os.environ['LLM_MODE'] = 'mock'
from app import budget, business, config, db, llm, main, routines  # noqa: E402

PROFILE = {'name': 'Dapur Rina', 'product': 'Nasi kotak', 'audience': 'Karyawan', 'tone': 'ramah', 'contact': '@dapur'}
RUTIN = {'title': 'Promo menu Senin', 'channel': 'whatsapp', 'goal': 'pesanan nasi kotak minggu ini',
         'facts': 'Rp25.000 per kotak. Pesan H-1.', 'jenis': 'mingguan', 'jam': '07:30', 'hari': 0, 'aktif': True}


class HitunganJadwalTests(unittest.TestCase):
    def test_jam_diterima_dalam_bentuk_wajar(self):
        self.assertEqual(routines.parse_jam('07:30'), (7, 30))
        self.assertEqual(routines.parse_jam('07.30'), (7, 30))
        for salah in ('', '25:00', '07:60', 'tujuh', '07:30:00'):
            with self.subTest(jam=salah):
                with self.assertRaises(ValueError):
                    routines.parse_jam(salah)

    def test_validasi_jenis_jadwal(self):
        self.assertEqual(routines.validasi('harian', '07:30'), ('harian', '07:30', None))
        self.assertEqual(routines.validasi('mingguan', '', '1'), ('mingguan', '07:30', 1))
        with self.assertRaises(ValueError):
            routines.validasi('tiap-menit', '07:30')
        with self.assertRaises(ValueError):
            routines.validasi('mingguan', '07:30', None)
        with self.assertRaises(ValueError):
            routines.validasi('bulanan', '07:30', '31')

    def test_jadwal_berikut_harian_mingguan_bulanan(self):
        selasa = datetime(2026, 12, 8, 6, 0)          # 8 Des 2026 = Selasa
        self.assertEqual(routines.jadwal_berikut('harian', '07:30', None, selasa), datetime(2026, 12, 8, 7, 30))
        self.assertEqual(routines.jadwal_berikut('harian', '06:00', None, selasa), datetime(2026, 12, 9, 6, 0))
        self.assertEqual(routines.jadwal_berikut('mingguan', '07:00', 0, selasa), datetime(2026, 12, 14, 7, 0))
        self.assertEqual(routines.jadwal_berikut('mingguan', '07:00', 1, selasa), datetime(2026, 12, 8, 7, 0))
        self.assertEqual(routines.jadwal_berikut('bulanan', '09:00', 1, selasa), datetime(2027, 1, 1, 9, 0))

    def test_perlu_jalan_dan_pengejaran_terlewat(self):
        rutin = {'jenis': 'harian', 'jam': '07:00', 'hari': None, 'aktif': True,
                 'created_at': '2026-12-08 06:00:00', 'last_run_at': ''}
        self.assertEqual(routines.perlu_jalan(rutin, datetime(2026, 12, 8, 6, 30)), (False, False))
        perlu, terlambat = routines.perlu_jalan(rutin, datetime(2026, 12, 8, 7, 5))
        self.assertTrue(perlu)
        self.assertFalse(terlambat, 'lima menit lewat masih tepat waktu')
        perlu, terlambat = routines.perlu_jalan(rutin, datetime(2026, 12, 11, 9, 0))
        self.assertTrue(perlu)
        self.assertTrue(terlambat, 'beberapa hari terlewat ditandai terlambat')
        sudah = dict(rutin, last_run_at='2026-12-11 09:00:00')
        self.assertEqual(routines.perlu_jalan(sudah, datetime(2026, 12, 11, 12, 0)), (False, False))
        self.assertEqual(routines.perlu_jalan(dict(rutin, aktif=False), datetime(2026, 12, 11, 9, 0)), (False, False))

    def test_sekali_per_periode_mingguan_dan_bulanan(self):
        mingguan = {'jenis': 'mingguan', 'jam': '07:00', 'hari': 0, 'aktif': True,
                    'created_at': '2026-12-01 06:00:00', 'last_run_at': ''}
        self.assertTrue(routines.perlu_jalan(mingguan, datetime(2026, 12, 7, 8, 0))[0])
        sudah = dict(mingguan, last_run_at='2026-12-07 07:00:00')
        self.assertEqual(routines.perlu_jalan(sudah, datetime(2026, 12, 11, 9, 0)), (False, False),
                         'sudah jalan minggu ini')
        self.assertTrue(routines.perlu_jalan(sudah, datetime(2026, 12, 14, 7, 5))[0], 'minggu berikutnya jalan lagi')
        bulanan = {'jenis': 'bulanan', 'jam': '09:00', 'hari': 5, 'aktif': True,
                   'created_at': '2026-11-01 06:00:00', 'last_run_at': '2026-12-05 09:00:00'}
        self.assertEqual(routines.perlu_jalan(bulanan, datetime(2026, 12, 20, 10, 0)), (False, False))
        self.assertTrue(routines.perlu_jalan(bulanan, datetime(2027, 1, 5, 9, 10))[0])

    def test_ringkasan_jadwal_berbahasa_awam(self):
        self.assertEqual(routines.ringkas_jadwal({'jenis': 'harian', 'jam': '07:30'}), 'Setiap hari, 07:30')
        self.assertEqual(routines.ringkas_jadwal({'jenis': 'mingguan', 'jam': '07:30', 'hari': 0}), 'Setiap Senin, 07:30')
        self.assertEqual(routines.ringkas_jadwal({'jenis': 'bulanan', 'jam': '09:00', 'hari': 1}), 'Setiap tanggal 1, 09:00')


class RutinitasApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='sobis-rutin-')
        if db._conn:
            db._conn.close()
        db._conn = None
        self.patches = [patch.object(config, 'DB_PATH', str(Path(self.temp.name) / 'test.db')),
                        patch.object(httpx.AsyncHTTPTransport, 'handle_async_request',
                                     side_effect=AssertionError('Network forbidden'))]
        for p in self.patches:
            p.start()
        db.init()
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url='http://test')
        await self.client.put('/api/business/profile', json=PROFILE)

    async def asyncTearDown(self):
        await self.client.aclose()
        db._conn.close()
        db._conn = None
        for p in reversed(self.patches):
            p.stop()
        self.temp.cleanup()

    async def test_simpan_dan_daftar_rutin(self):
        r = await self.client.post('/api/business/routines', json=RUTIN)
        self.assertEqual(r.status_code, 201, r.text)
        rutin = r.json()['routine']
        self.assertEqual(rutin['jadwal'], 'Setiap Senin, 07:30')
        self.assertTrue(rutin['aktif'])
        self.assertFalse(rutin['izinkan_biaya'], 'izin biaya mati secara bawaan')
        daftar = (await self.client.get('/api/business/routines')).json()['routines']
        self.assertEqual([x['title'] for x in daftar], ['Promo menu Senin'])
        # Ringkasan halaman ikut membawa rutinitas supaya antarmuka tidak perlu dua kali memuat.
        ikut = (await self.client.get('/api/business')).json()['routines']
        self.assertEqual(len(ikut), 1)

    async def test_jadwal_ngawur_ditolak(self):
        for ubah in ({'jam': '25:00'}, {'jenis': 'mingguan', 'hari': None}, {'jenis': 'bulanan', 'hari': 31}):
            with self.subTest(ubah=ubah):
                r = await self.client.post('/api/business/routines', json={**RUTIN, **ubah})
                self.assertEqual(r.status_code, 422, r.text)
        self.assertEqual((await self.client.get('/api/business/routines')).json()['routines'], [])

    async def test_menjalankan_rutin_menyiapkan_draf_menunggu_persetujuan(self):
        rutin = (await self.client.post('/api/business/routines', json=RUTIN)).json()['routine']
        hasil = (await self.client.post(f"/api/business/routines/{rutin['id']}/run")).json()
        self.assertEqual(hasil['hasil']['draft_id'], 1)

        draf = (await self.client.get('/api/business/drafts/1')).json()
        self.assertEqual(draf['versions'][0]['version'], 1)
        self.assertIsNone(draf['approved_version'], 'rutin tidak menyetujui apa pun sendiri')
        self.assertEqual(draf['brief']['channel'], 'whatsapp')

        kartu = (await self.client.get('/api/business/routines')).json()['routines'][0]
        self.assertTrue(kartu['last_run_at'], 'waktu jalan dicatat')
        self.assertIn('menunggu persetujuan', kartu['last_note'])

    async def test_periksa_otomatis_mengejar_jadwal_terlewat_satu_kali(self):
        r = await self.client.post('/api/business/routines',
                                   json={**RUTIN, 'jenis': 'harian', 'jam': '07:30', 'hari': None})
        rutin_id = r.json()['routine']['id']
        with db._lock, db.get_conn() as conn:
            conn.execute("UPDATE routines SET created_at=? WHERE id=?", ('2026-12-01 06:00:00', rutin_id))

        self.assertEqual(await business.periksa_rutinitas(datetime(2026, 12, 1, 7, 0)), [], 'belum jam-nya')
        tepat = await business.periksa_rutinitas(datetime(2026, 12, 1, 7, 35))
        self.assertEqual(len(tepat), 1)
        self.assertNotIn('terlambat', tepat[0]['pesan'])
        self.assertEqual(await business.periksa_rutinitas(datetime(2026, 12, 1, 12, 0)), [],
                         'sekali sehari: hari yang sama tidak diulang')
        lewat = await business.periksa_rutinitas(datetime(2026, 12, 4, 9, 0))
        self.assertEqual(len(lewat), 1)
        self.assertIn('terlambat', lewat[0]['pesan'])
        self.assertEqual(len(db._all('SELECT id FROM business_drafts')), 2, 'dua kali jalan → dua draf, bukan lebih')

    async def test_tanpa_izin_biaya_rutin_tidak_memakai_api_berbayar(self):
        rutin = (await self.client.post('/api/business/routines', json=RUTIN)).json()['routine']
        with patch.object(llm, 'get_mode', return_value='live'), \
             patch.object(llm, 'get_api_key', return_value='kunci-uji'):
            hasil = (await self.client.post(f"/api/business/routines/{rutin['id']}/run")).json()
        draf = (await self.client.get(f"/api/business/drafts/{hasil['hasil']['draft_id']}")).json()
        self.assertEqual(draf['versions'][0]['mode'], 'mock', 'naskah disusun mode contoh, tanpa biaya diam-diam')
        kartu = (await self.client.get('/api/business/routines')).json()['routines'][0]
        self.assertIn('belum diizinkan memakai API berbayar', kartu['last_note'])

    async def test_izin_biaya_dinyalakan_maka_mode_live_dipakai(self):
        rutin = (await self.client.post('/api/business/routines',
                                       json={**RUTIN, 'izinkan_biaya': True})).json()['routine']
        with patch.object(llm, 'get_mode', return_value='live'), \
             patch.object(llm, 'get_api_key', return_value='kunci-uji'), \
             patch.object(business, 'generate', return_value='Naskah dari API berbayar.'):
            hasil = (await self.client.post(f"/api/business/routines/{rutin['id']}/run")).json()
        draf = (await self.client.get(f"/api/business/drafts/{hasil['hasil']['draft_id']}")).json()
        self.assertEqual(draf['versions'][0]['mode'], 'live')

    async def test_batas_biaya_menghentikan_rutin_tanpa_menghabiskan_jatah(self):
        rutin = (await self.client.post('/api/business/routines',
                                       json={**RUTIN, 'izinkan_biaya': True})).json()['routine']
        await self.client.post('/api/settings', json={'biaya_batas_usd': '5'})
        db.record_usage('Promosi UMKM', config.DEFAULT_MODEL,
                        {'prompt_tokens': 1000, 'completion_tokens': 1000, 'cost': 5.0}, mode='live')
        self.assertFalse(budget.sekarang('live')['boleh'])
        with patch.object(llm, 'get_mode', return_value='live'), \
             patch.object(llm, 'get_api_key', return_value='kunci-uji'):
            tolak = await self.client.post(f"/api/business/routines/{rutin['id']}/run")
        self.assertEqual(tolak.status_code, 409, tolak.text)
        self.assertIn('Batas biaya', tolak.json()['detail'])
        kartu = (await self.client.get('/api/business/routines')).json()['routines'][0]
        self.assertIn('dihentikan', kartu['last_note'])
        self.assertEqual(kartu['last_run_at'], '', 'ditolak bukan berarti sudah dijalankan')
        self.assertEqual(db._all('SELECT id FROM business_drafts'), [], 'tidak ada draf terbuat')

    async def test_profil_usaha_belum_diisi_maka_rutin_berhenti_rapi(self):
        with db._lock, db.get_conn() as conn:
            conn.execute("DELETE FROM settings WHERE k='business_profile'")
        db.set_setting('business_profile', '')
        rutin = (await self.client.post('/api/business/routines', json=RUTIN)).json()['routine']
        tolak = await self.client.post(f"/api/business/routines/{rutin['id']}/run")
        self.assertEqual(tolak.status_code, 409, tolak.text)
        self.assertIn('Profil usaha belum diisi', tolak.json()['detail'])
        kartu = (await self.client.get('/api/business/routines')).json()['routines'][0]
        self.assertEqual(kartu['last_run_at'], '')

    async def test_ubah_dan_hapus_rutin(self):
        rutin = (await self.client.post('/api/business/routines', json=RUTIN)).json()['routine']
        ubah = await self.client.put(f"/api/business/routines/{rutin['id']}",
                                     json={**RUTIN, 'title': 'Promo menu Selasa', 'jenis': 'harian', 'hari': None})
        self.assertEqual(ubah.status_code, 200, ubah.text)
        self.assertEqual(ubah.json()['routine']['jadwal'], 'Setiap hari, 07:30')
        hapus = await self.client.post(f"/api/business/routines/{rutin['id']}/remove")
        self.assertEqual(hapus.status_code, 200, hapus.text)
        self.assertEqual((await self.client.get('/api/business/routines')).json()['routines'], [])
        hilang = await self.client.post(f"/api/business/routines/{rutin['id']}/run")
        self.assertEqual(hilang.status_code, 404, hilang.text)


if __name__ == '__main__':
    unittest.main()
