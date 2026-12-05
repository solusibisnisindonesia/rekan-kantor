"""Kontrak pagu biaya bulanan: batas, peringatan, dan penjagaan sebelum pekerjaan berbayar.

Mode simulasi selamanya tidak dihentikan, dan biaya yang belum diketahui tidak pernah
diperlakukan sebagai nol. Jaringan sungguhan dilarang di sini.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

os.environ['LLM_MODE'] = 'mock'
from app import budget, config, db, llm, main  # noqa: E402

PROFILE = {'name': 'Dapur Rina', 'product': 'Nasi kotak', 'audience': 'Karyawan', 'tone': 'ramah', 'contact': '@dapur'}
BRIEF = {'channel': 'whatsapp', 'goal': 'Kenalkan menu baru', 'facts': 'Rp25.000. Pesan H-1.'}


class PaguBiayaTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='sobis-pagu-')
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

    def pakai(self, biaya):
        """Catat satu panggilan Live dengan biaya yang sudah diketahui."""
        db.record_usage('Promosi UMKM', 'openai/gpt-4.1-mini',
                        {'prompt_tokens': 1000, 'completion_tokens': 1000, 'cost': biaya}, mode='live')

    async def test_aturan_keadaan_pagu(self):
        self.assertEqual(budget.status(None, 3.5)['keadaan'], 'tanpa-batas')
        self.assertEqual(budget.status(10, 1)['keadaan'], 'aman')
        self.assertEqual(budget.status(10, 8)['keadaan'], 'peringatan')
        self.assertEqual(budget.status(10, 10)['keadaan'], 'penuh')
        self.assertEqual(budget.status(10, 8)['sisa'], 2)
        self.assertTrue(budget.boleh_jalan('penuh', 'mock')[0], 'simulasi tidak pernah dihentikan')
        boleh, alasan = budget.boleh_jalan('penuh', 'live')
        self.assertFalse(boleh)
        self.assertIn('Batas biaya', alasan)

    def test_angka_batas_diterima_dalam_berbagai_bentuk(self):
        self.assertEqual(config.parse_usd_limit('Rp 25,5'), 25.5)
        self.assertEqual(config.parse_usd_limit('1.500'), 1500.0)
        self.assertEqual(config.parse_usd_limit('$25'), 25.0)
        self.assertIsNone(config.parse_usd_limit(''))
        with self.assertRaises(ValueError):
            config.parse_usd_limit('dua puluh')
        with self.assertRaises(ValueError):
            config.parse_usd_limit('0,1')
        self.assertEqual(config.format_usd_limit(25.0), '25')
        self.assertEqual(config.format_usd_limit(25.5), '25.50')
        self.assertEqual(config.parse_warn_percent('85'), 85)
        self.assertIsNone(config.parse_warn_percent(''))
        with self.assertRaises(ValueError):
            config.parse_warn_percent('12')

    async def test_setelan_batas_lewat_api_dan_keadaan_kantor(self):
        kosong = (await self.client.get('/api/state')).json()
        self.assertEqual(kosong['biaya']['keadaan'], 'tanpa-batas')
        self.assertEqual(kosong['biaya']['pesan'], 'Belum ada batas biaya bulanan. Isi di Setelan bila ingin dibatasi.')

        ngawur = await self.client.post('/api/settings', json={'biaya_batas_usd': 'dua puluh'})
        self.assertEqual(ngawur.status_code, 400, ngawur.text)
        self.assertIn('angka dolar', ngawur.json()['detail'])

        simpan = await self.client.post('/api/settings', json={'biaya_batas_usd': '25,5',
                                                               'biaya_peringatan_persen': '85'})
        self.assertEqual(simpan.status_code, 200, simpan.text)
        keadaan = simpan.json()['biaya']
        self.assertEqual(keadaan['batas'], 25.5)
        self.assertEqual(keadaan['persen_peringatan'], 85)
        self.assertEqual(db.get_setting('biaya_batas_usd'), '25.50', 'disimpan dalam bentuk kanonik')

        # Kosong = tanpa batas lagi.
        hapus = await self.client.post('/api/settings', json={'biaya_batas_usd': ''})
        self.assertEqual(hapus.status_code, 200, hapus.text)
        self.assertEqual(hapus.json()['biaya']['keadaan'], 'tanpa-batas')

    async def test_pekerjaan_live_dihentikan_saat_batas_tercapai(self):
        await self.client.put('/api/business/profile', json=PROFILE)
        await self.client.post('/api/settings', json={'biaya_batas_usd': '5'})
        self.pakai(5.0)

        keadaan = (await self.client.get('/api/state')).json()['biaya']
        self.assertEqual(keadaan['keadaan'], 'penuh')
        self.assertEqual(keadaan['mode'], 'mock')
        self.assertTrue(keadaan['boleh'], 'mode simulasi yang sedang aktif tidak pernah dihentikan')
        self.assertFalse(budget.sekarang('live')['boleh'], 'mode Live dihentikan saat batas tercapai')
        self.assertIn('sudah tercapai', keadaan['pesan'])
        self.assertEqual(keadaan['tercatat'], 5.0)

        with patch.object(llm, 'get_mode', return_value='live'), \
             patch.object(llm, 'get_api_key', return_value='kunci-uji'):
            blok = await self.client.post('/api/business/drafts', json={**BRIEF, 'confirm_live': True})
        self.assertEqual(blok.status_code, 409, blok.text)
        self.assertIn('Batas biaya', blok.json()['detail'])

        # Mode simulasi tetap bisa dipakai — pengguna tidak terkunci dari aplikasinya sendiri.
        simulasi = await self.client.post('/api/business/drafts', json=BRIEF)
        self.assertEqual(simulasi.status_code, 201, simulasi.text)

    async def test_biaya_belum_diketahui_dihitung_terpisah_bukan_nol(self):
        await self.client.post('/api/settings', json={'biaya_batas_usd': '5'})
        db.record_usage('Agen lama', 'openai/gpt-4.1-mini', {'prompt_tokens': 10, 'completion_tokens': 10},
                        mode='legacy')
        keadaan = (await self.client.get('/api/state')).json()['biaya']
        self.assertEqual(keadaan['belum_diketahui'], 1, 'biaya tak diketahui dilaporkan terpisah')
        self.assertEqual(keadaan['terpakai'], 0.0)
        self.assertEqual(keadaan['keadaan'], 'aman', 'nol diketahui bukan berarti pemakaian nol')


if __name__ == '__main__':
    unittest.main()
