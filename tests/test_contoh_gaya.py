"""Kontrak contoh gaya: hanya versi yang sudah disetujui, maksimal lima, dan bisa dicabut.

Contoh gaya dipakai sebagai acuan gaya tulisan naskah berikutnya — bukan untuk menyalin isi.
Jaringan sungguhan dilarang di sini (mode simulasi).
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

os.environ['LLM_MODE'] = 'mock'
from app import business, config, db, main  # noqa: E402

PROFILE = {'name': 'Dapur Rina', 'product': 'Nasi kotak', 'audience': 'Karyawan', 'tone': 'ramah', 'contact': '@dapur'}
BRIEF = {'channel': 'whatsapp', 'goal': 'Kenalkan menu baru', 'facts': 'Rp25.000. Pesan H-1.'}


class ContohGayaTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='sobis-gaya-')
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

    async def buat_promosi(self, goal):
        response = await self.client.post('/api/business/drafts', json={**BRIEF, 'goal': goal})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    async def pakai_contoh(self, draft_id, version=1, harapan=201):
        response = await self.client.post(f'/api/business/drafts/{draft_id}/examples', json={'version': version})
        self.assertEqual(response.status_code, harapan, response.text)
        return response

    async def test_hanya_versi_disetujui_yang_boleh_jadi_contoh(self):
        draft = await self.buat_promosi('Promo pertama')
        path = f"/api/business/drafts/{draft['id']}"

        tolak = await self.pakai_contoh(draft['id'], harapan=409)
        self.assertIn('disetujui', tolak.json()['detail'])
        self.assertEqual(len((await self.client.get(path)).json()['examples']), 0)

        self.assertEqual((await self.client.post(path + '/approve', json={'expected_version': 1})).status_code, 200)
        hasil = (await self.pakai_contoh(draft['id'])).json()
        self.assertEqual(len(hasil['examples']), 1)
        contoh = hasil['examples'][0]
        self.assertEqual((contoh['version'], contoh['draft_id']), (1, draft['id']))
        self.assertTrue(contoh['excerpt'], 'penggalan gaya tidak boleh kosong')
        self.assertLessEqual(len(contoh['excerpt']), 140, 'yang disimpan untuk tampilan hanya penggalan')
        self.assertEqual(hasil['example_limit'], db.MAX_STYLE_EXAMPLES)

        # Versi yang sama tidak menggandakan contoh.
        lagi = (await self.pakai_contoh(draft['id'])).json()
        self.assertEqual(len(lagi['examples']), 1)

        # Versi yang tidak ada pada promosi ini ditolak.
        await self.pakai_contoh(draft['id'], version=9, harapan=404)

    async def test_contoh_gaya_penuh_dan_bisa_dicabut(self):
        ids = []
        for nomor in range(db.MAX_STYLE_EXAMPLES):
            draft = await self.buat_promosi(f'Promo {nomor + 1}')
            await self.client.post(f"/api/business/drafts/{draft['id']}/approve", json={'expected_version': 1})
            hasil = await self.pakai_contoh(draft['id'])
            ids.append(hasil.json()['examples'][-1]['id'])

        penuh = await self.buat_promosi('Promo keenam')
        await self.client.post(f"/api/business/drafts/{penuh['id']}/approve", json={'expected_version': 1})
        tolak = await self.pakai_contoh(penuh['id'], harapan=409)
        self.assertIn('penuh', tolak.json()['detail'])

        hapus = await self.client.post(
            f"/api/business/drafts/{penuh['id']}/examples/{ids[0]}/remove")
        self.assertEqual(hapus.status_code, 200, hapus.text)
        self.assertEqual(len(hapus.json()['examples']), db.MAX_STYLE_EXAMPLES - 1)

        # Setelah dicabut, satu contoh baru bisa masuk lagi.
        masuk = await self.pakai_contoh(penuh['id'])
        self.assertEqual(len(masuk.json()['examples']), db.MAX_STYLE_EXAMPLES)

        # Contoh yang tidak ada ditolak dengan jelas.
        hilang = await self.client.post(f"/api/business/drafts/{penuh['id']}/examples/999999/remove")
        self.assertEqual(hilang.status_code, 404, hilang.text)

    async def test_penggalan_gaya_dipakai_sebagai_acuan_dan_tidak_membocorkan_isi_penuh(self):
        draft = await self.buat_promosi('Promo gaya')
        await self.client.post(f"/api/business/drafts/{draft['id']}/approve", json={'expected_version': 1})
        await self.pakai_contoh(draft['id'])

        acuan = business.contoh_gaya()
        self.assertEqual(len(acuan), 1)
        naskah = (await self.client.get(f"/api/business/drafts/{draft['id']}")).json()['versions'][0]['content']
        self.assertIn(acuan[0], naskah, 'penggalan diambil dari naskah yang sudah disetujui')
        self.assertLessEqual(len(acuan[0]), 140)
        ringkas = (await self.client.get('/api/business')).json()
        self.assertEqual(len(ringkas['examples']), 1)
        self.assertEqual(ringkas['example_limit'], db.MAX_STYLE_EXAMPLES)


if __name__ == '__main__':
    unittest.main()
