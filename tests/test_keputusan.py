"""Uji Halaman Keputusan (aplikasi publik satu usaha).

Yang dijaga:
- hitungan murni app/keputusan.py benar (urutan penting→biasa, ringkasan, penyaring);
- naskah yang SUDAH disetujui tidak lagi muncul sebagai keputusan;
- rutin yang gagal (dihentikan) muncul; pagu penuh dan usulan memori juga muncul;
- halaman hanya MEMBACA data (tanpa jaringan, tanpa API berbayar).

Jaringan sungguhan dilarang di sini.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

os.environ['LLM_MODE'] = 'mock'
from app import config, db, keputusan, main  # noqa: E402

PROFILE = {'name': 'Dapur Rina', 'product': 'Nasi kotak', 'audience': 'Karyawan', 'tone': 'ramah', 'contact': '@dapur'}
BRIEF = {'channel': 'whatsapp', 'goal': 'Kenalkan menu baru', 'facts': 'Rp25.000. Pesan H-1.'}


class HitunganMurni(unittest.TestCase):
    def test_urut_dan_ringkas(self):
        butir = keputusan.susun(
            naskah=[{'judul': 'Promo A', 'keadaan': 'menunggu'}],
            rutin=[{'title': 'R', 'last_note': 'terlambat · draf versi 1 disusun'}],
            pagu={'keadaan': 'penuh', 'pesan': 'Batas biaya bulan ini tercapai.'},
            memori=[{'key': 'Target'}])
        self.assertEqual([b['tingkat'] for b in butir], ['penting', 'perhatian', 'biasa', 'biasa'])
        self.assertEqual(butir[0]['jenis'], 'biaya')
        self.assertEqual(keputusan.ringkas(butir), {'total': 4, 'penting': 1, 'perhatian': 1, 'biasa': 2})

    def test_aman_tidak_menghasilkan_butir(self):
        self.assertEqual(keputusan.dari_biaya({'keadaan': 'aman'}), [])
        self.assertEqual(keputusan.dari_biaya(None), [])
        self.assertEqual(keputusan.dari_rutin([{'title': 'R', 'last_note': 'draf versi 1 disusun'}]), [])
        self.assertEqual(keputusan.dari_memori([]), [])
        self.assertEqual(keputusan.ringkas([]), {'total': 0, 'penting': 0, 'perhatian': 0, 'biasa': 0})


class KeputusanApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='sobis-keputusan-')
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

    async def asyncTearDown(self):
        await self.client.aclose()
        db._conn.close()
        db._conn = None
        for p in reversed(self.patches):
            p.stop()
        self.temp.cleanup()

    async def _keputusan(self):
        r = await self.client.get('/api/business')
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()['keputusan']

    async def test_kosong_saat_belum_ada_apa_apa(self):
        data = await self._keputusan()
        self.assertEqual(data['butir'], [])
        self.assertEqual(data['ringkas']['total'], 0)

    async def test_naskah_hilang_setelah_disetujui(self):
        await self.client.put('/api/business/profile', json=PROFILE)
        draft = (await self.client.post('/api/business/drafts', json=BRIEF)).json()
        data = await self._keputusan()
        self.assertTrue(any(b['jenis'] == 'naskah' for b in data['butir']), data)
        setuju = await self.client.post(f'/api/business/drafts/{draft["id"]}/approve',
                                        json={'expected_version': 1})
        self.assertEqual(setuju.status_code, 200, setuju.text)
        data = await self._keputusan()
        self.assertFalse(any(b['jenis'] == 'naskah' for b in data['butir']), data)

    async def test_rutin_gagal_muncul_sebagai_penting(self):
        buat = await self.client.post('/api/business/routines', json={
            'title': 'Promo Senin', 'channel': 'whatsapp', 'jenis': 'mingguan', 'jam': '07:30', 'hari': 0})
        self.assertEqual(buat.status_code, 201, buat.text)
        conn = db.get_conn()
        conn.execute("UPDATE routines SET last_note=? WHERE id=1", ('dihentikan: profil usaha belum diisi',))
        conn.commit()
        data = await self._keputusan()
        self.assertIn(('rutin', 'penting'), {(b['jenis'], b['tingkat']) for b in data['butir']})

    async def test_pagu_penuh_dan_memori_muncul(self):
        db.set_settings({'biaya_batas_usd': '5'})
        db.record_usage('Promosi UMKM', config.DEFAULT_MODEL,
                        {'prompt_tokens': 1000, 'completion_tokens': 1000, 'cost': 5.0}, mode='live')
        db.add_memory('Target', 'Setiap Sabtu', 'uji')
        data = await self._keputusan()
        jenis = {b['jenis'] for b in data['butir']}
        self.assertIn('biaya', jenis)
        self.assertIn('memori', jenis)
        self.assertEqual(data['butir'][0]['tingkat'], 'penting')


if __name__ == '__main__':
    unittest.main()
