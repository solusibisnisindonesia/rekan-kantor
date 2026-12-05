"""Konfigurasi dasar Rekan Kantor."""
import os
import re
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
# Isolated mock runs never load a file that might contain credentials.
if os.environ.get('LLM_MODE', '').strip().lower() not in ('mock', 'simulasi'):
    load_dotenv(BASE_DIR / '.env')

DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DB_PATH = os.environ.get("KANTOR_SOBIS_DB", str(DATA_DIR / "kantor_sobis.db"))
PORT = int(os.environ.get("PORT", "8765"))
HOST = os.environ.get("HOST", "127.0.0.1")

APP_NAME = "Rekan Kantor"
APP_TAGLINE = "by SolusiBisnis.com"

DEFAULT_MODEL = "openai/gpt-4.1-mini"
USER_NAME_DEFAULT = os.environ.get("USER_NAME", "Pengguna")

# Snapshot manual dari https://openrouter.ai/api/v1/models, 23 November 2026.
# Ketersediaan dan harga dapat berubah; tidak diunduh saat aplikasi berjalan.
# "in"/"out" = perkiraan harga USD per 1 juta token, hanya untuk estimasi di panel Biaya.
MODELS = [
    {"id": "openai/gpt-4.1-mini", "label": "OpenAI GPT-4.1 Mini", "in": 0.40, "out": 1.60},
    {"id": "google/gemini-2.5-flash", "label": "Google Gemini 2.5 Flash", "in": 0.30, "out": 2.50},
    {"id": "anthropic/claude-haiku-4.5", "label": "Anthropic Claude Haiku 4.5", "in": 1.00, "out": 5.00},
]

# Metadata/harga dipelihara manual; bukan janji ketersediaan atau tarif provider.
for _model in MODELS:
    _model['note'] = 'Daftar manual; model/harga belum diverifikasi, biaya hanya estimasi'
    _model['price_source'] = 'manual_unverified'


def price_of(model_id):
    """Kembalikan (harga_in, harga_out) per 1 juta token, atau None bila tak dikenal."""
    for m in MODELS:
        if m["id"] == model_id:
            return m["in"], m["out"]
    return None


# ── Batas biaya bulanan (pagu) ────────────────────────────────────────────────
# Aturan yang sama dipakai server (penjaga sebelum pekerjaan berbayar), antarmuka
# (lewat /api/state), dan uji otomatis. Pembukuan dalam dolar.
USD_LIMIT_MIN, USD_LIMIT_MAX = 0.5, 10000.0
USD_LIMIT_NOTE = 'Batas biaya dihitung dari catatan pemakaian bulan berjalan, dalam dolar.'
WARN_PERCENT_DEFAULT = 80
WARN_PERCENT_MIN, WARN_PERCENT_MAX = 50, 99


def parse_usd_limit(raw, default=None):
    """Terima '25', '25.50', '25,5', 'Rp 25', atau '$25'. Kosong berarti tanpa batas.

    Titik dianggap pemisah ribuan HANYA bila polanya pas (1.500); selain itu titik
    dipakai sebagai titik desimal. Koma selalu desimal gaya Indonesia.
    """
    if raw is None:
        return default
    original = str(raw).strip()
    text = original.replace(' ', '')
    for mark in ('Rp', 'rp', 'IDR', 'idr', 'USD', 'usd', '$'):
        text = text.replace(mark, '')
    if not text:
        if original:
            # Isi seperti "Rp" tanpa angka = galat, bukan berarti "hapus batas".
            raise ValueError('Batas biaya harus berupa angka dolar, misalnya 25 atau 25.50.')
        return None
    if ',' in text:
        text = text.replace('.', '').replace(',', '.')
    elif re.fullmatch(r'\d{1,3}(\.\d{3})+', text):
        text = text.replace('.', '')
    try:
        value = float(text)
    except ValueError:
        raise ValueError('Batas biaya harus berupa angka dolar, misalnya 25 atau 25.50.') from None
    if not (USD_LIMIT_MIN <= value <= USD_LIMIT_MAX):
        raise ValueError('Batas biaya wajar antara 0,50 dan 10.000 dolar per bulan.')
    return value


def format_usd_limit(value):
    """Nilai kanonik untuk disimpan: bulat bila utuh, dua desimal bila tidak."""
    number = float(value)
    return f'{number:.0f}' if number.is_integer() else f'{number:.2f}'


def parse_warn_percent(raw, default=None):
    """Persen peringatan (50-99). Kosong berarti tidak mengubah."""
    if raw is None:
        return default
    text = str(raw).strip().replace('%', '').replace(' ', '')
    if not text:
        return None
    if not re.fullmatch(r'\d{1,2}', text):
        raise ValueError('Persen peringatan harus angka bulat, misalnya 80.')
    value = int(text)
    if not (WARN_PERCENT_MIN <= value <= WARN_PERCENT_MAX):
        raise ValueError(f'Persen peringatan antara {WARN_PERCENT_MIN} dan {WARN_PERCENT_MAX}.')
    return value

