"""Kontrak keamanan HTTP: header dasar dan pesan galat yang tidak membocorkan isian.

Aplikasi berjalan lokal, tetapi halamannya tetap bisa dibuka dari situs lain; karena itu
bingkai ditolak, tipe dijawab tegas, referrer tidak diteruskan, dan jawaban API tidak
disimpan di cache peramban. Jaringan sungguhan dilarang di sini.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

os.environ['LLM_MODE'] = 'mock'
from app import config, db, main  # noqa: E402


class KeamananHttpTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='sobis-keamanan-')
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

    async def test_header_keamanan_ada_di_setiap_jawaban(self):
        for jalur in ('/', '/kantor', '/api/state'):
            with self.subTest(jalur=jalur):
                r = await self.client.get(jalur)
                self.assertEqual(r.headers.get('x-content-type-options'), 'nosniff')
                self.assertEqual(r.headers.get('x-frame-options'), 'DENY')
                self.assertEqual(r.headers.get('referrer-policy'), 'same-origin')

    async def test_jawaban_api_tidak_disimpan_di_cache_peramban(self):
        r = await self.client.get('/api/state')
        self.assertEqual(r.headers.get('cache-control'), 'no-store',
                         'jawaban API memuat data usaha; jangan tinggalkan di cache peramban')

    async def test_pesan_galat_tidak_mengembalikan_isian_pengguna(self):
        rahasia = 'kunci-rahasia-jangan-sampai-tampil'
        r = await self.client.post('/api/settings', json={'api_key': rahasia, 'kolom_asing': rahasia})
        self.assertEqual(r.status_code, 422, r.text)
        self.assertNotIn(rahasia, r.text, 'pesan galat tidak boleh memantulkan isian permintaan')
        self.assertIn('kolom_asing', r.text, 'lokasi kolom yang salah tetap disebutkan agar bisa diperbaiki')


if __name__ == '__main__':
    unittest.main()
