/* Small dependency-free helpers shared by the browser and Node tests. */
(function (root, factory) {
  'use strict';
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.SobisUI = api;
})(typeof globalThis === 'object' ? globalThis : this, function () {
  'use strict';
  function escapeHtml(value) {
    return String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
  }
  // Escape first. No links, images, raw tags or injected attributes are supported.
  function markdown(value) {
    const lines = String(value ?? '').replace(/\r\n?/g, '\n').split('\n');
    let html = '', code = null, list = false;
    const inline = text => escapeHtml(text).split(/(`[^`\n]*`)/g).map(part => part.startsWith('`') && part.endsWith('`')
      ? '<code>' + part.slice(1, -1) + '</code>'
      : part.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')).join('');
    const closeList = () => { if (list) { html += '</ul>'; list = false; } };
    for (const line of lines) {
      if (/^\s*```/.test(line)) {
        closeList();
        if (code === null) code = [];
        else { html += '<pre><code>' + escapeHtml(code.join('\n')) + '</code></pre>'; code = null; }
      } else if (code !== null) code.push(line);
      else if (/^\s*[-*]\s+/.test(line)) {
        if (!list) { html += '<ul>'; list = true; }
        html += '<li>' + inline(line.replace(/^\s*[-*]\s+/, '')) + '</li>';
      } else {
        closeList();
        if (line.trim()) html += /^#{1,4}\s+/.test(line) ? '<p><strong>' + inline(line.replace(/^#{1,4}\s+/, '')) + '</strong></p>' : '<p>' + inline(line) + '</p>';
      }
    }
    closeList();
    if (code !== null) html += '<pre><code>' + escapeHtml(code.join('\n')) + '</code></pre>';
    return html;
  }
  function reconcileMessages(snapshot, concurrent) {
    const items = new Map();
    for (const m of [...(snapshot || []), ...(concurrent || [])]) if (m && m.id != null) items.set(String(m.id), m);
    return [...items.values()].sort((a, b) => Number(a.id) - Number(b.id));
  }
  // Pembaca angka batas biaya: aturannya harus sama persis dengan app/config.py.
  function parseUsdLimit(raw) {
    const original = String(raw == null ? '' : raw).trim();
    const text = original.replace(/\s/g, '').replace(/Rp|rp|IDR|idr|USD|usd|\$/g, '');
    if (!text) {
      if (original) throw new Error('Batas biaya harus berupa angka dolar, misalnya 25 atau 25.50.');
      return null;
    }
    const normalized = text.includes(',') ? text.replace(/\./g, '').replace(',', '.')
      : /^\d{1,3}(\.\d{3})+$/.test(text) ? text.replace(/\./g, '') : text;
    const value = Number(normalized);
    if (!Number.isFinite(value)) throw new Error('Batas biaya harus berupa angka dolar, misalnya 25 atau 25.50.');
    if (value < 0.5 || value > 10000) throw new Error('Batas biaya wajar antara 0,50 dan 10.000 dolar per bulan.');
    return value;
  }

  function warnPercent(raw) {
    const text = String(raw == null ? '' : raw).trim().replace(/%/g, '').replace(/\s/g, '');
    if (!text) return null;
    if (!/^\d{1,2}$/.test(text)) throw new Error('Persen peringatan harus angka bulat, misalnya 80.');
    const value = Number(text);
    if (value < 50 || value > 99) throw new Error('Persen peringatan antara 50 dan 99.');
    return value;
  }

  // Naskah untuk WhatsApp: penanda markdown drap dibersihkan agar enak dibaca di WhatsApp,
  // tanpa mengubah isi kalimatnya. Judul jadi teks biasa; tebal memakai gaya WhatsApp (*tebal*);
  // penanda miring (_..._) memang sudah sama dengan WhatsApp sehingga dibiarkan.
  function whatsappText(text) {
    const bersih = String(text == null ? '' : text)
      .replace(/^\s{0,3}#{1,6}\s+/gm, '')
      .replace(/\*\*([^*\n]+)\*\*/g, '*$1*')
      .trim();
    // Hanya bagian "Naskah siap ditinjau" yang layak dikirim ke pelanggan. Bagian lain
    // (ringkasan brief, pesan utama, petunjuk kanal, ajakan, kelengkapan data) adalah catatan kerja.
    const baris = bersih.split('\n');
    const awal = baris.findIndex(item => /^naskah siap ditinjau\s*$/i.test(item.trim()));
    if (awal >= 0) {
      const isi = [];
      for (let i = awal + 1; i < baris.length; i++) {
        if (/^(ringkasan brief|pesan utama|petunjuk kanal|naskah siap ditinjau|ajakan pelanggan|kelengkapan data|bagian bertanda)/i.test(baris[i].trim())) break;
        isi.push(baris[i]);
      }
      const hasil = isi.join('\n').trim();
      if (hasil) return hasil;
    }
    // Gaya draf berbeda: pakai seluruh naskah tanpa catatan penutup internal.
    return bersih.replace(/\n*bagian bertanda[\s\S]*$/i, '').replace(/\n{3,}/g, '\n\n').trim();
  }

  // Tautan WhatsApp siap-kirim: naskah dibawa di dalam tautan, sehingga pemilik tinggal
  // memilih kontak atau grup lalu menekan Kirim. Tanpa API, tanpa biaya, tanpa kirim otomatis.
  function whatsappLink(text) {
    const isi = whatsappText(text);
    return isi ? 'https://wa.me/?text=' + encodeURIComponent(isi) : '';
  }

  function settingsPayload(values) {
    if (!['mock', 'live'].includes(values.llm_mode)) throw new Error('Mode harus Simulasi atau Live.');
    if (!values.mode_locked && values.llm_mode === 'live' && values.confirm_live !== true) throw new Error('Live membutuhkan konfirmasi biaya.');
    const result = {user_name: String(values.user_name || '').trim(), default_model: String(values.default_model || '').trim()};
    if (!values.mode_locked) result.llm_mode = values.llm_mode;
    if (values.api_key && values.api_key.trim()) result.api_key = values.api_key.trim();
    if (values.biaya_batas !== undefined) {
      // Kosong = tanpa batas; angka disimpan dalam bentuk kanonik (sama dengan server).
      const batas = parseUsdLimit(values.biaya_batas);
      result.biaya_batas_usd = batas == null ? '' : (Number.isInteger(batas) ? String(batas) : batas.toFixed(2));
    }
    if (values.biaya_peringatan !== undefined && String(values.biaya_peringatan || '').trim()) {
      const ambang = warnPercent(values.biaya_peringatan);
      if (ambang != null) result.biaya_peringatan_persen = String(ambang);
    }
    if (!values.mode_locked && values.confirm_live === true) result.confirm_live = true;
    return result;
  }
  const TOOLS = ['assign_tasks', 'create_agent', 'list_agents', 'usulkan_memori'];
  function agentPayload(values, agents = []) {
    const name = String(values.name || '').trim();
    if (!/^[A-Za-z0-9_]{2,20}$/.test(name) || ['semua','all','system','sistem'].includes(name.toLowerCase())) throw new Error('Nama: 2–20 huruf, angka, atau garis bawah; bukan nama khusus.');
    if (agents.some(a => String(a.id) !== String(values.id) && a.name.toLowerCase() === name.toLowerCase())) throw new Error('Nama sudah digunakan agen lain.');
    if (values.is_orchestrator && !values.is_active) throw new Error('Koordinator harus tetap aktif.');
    const allowed = values.is_orchestrator ? TOOLS : ['usulkan_memori'];
    const tools = [...new Set(values.allowed_tools || [])];
    if (tools.some(t => !allowed.includes(t))) throw new Error('Izin tool tidak diperbolehkan untuk peran ini.');
    return {name, role:String(values.role || '').trim(), model:String(values.model || '').trim(), system_prompt:String(values.system_prompt || ''), is_active:!!values.is_active, is_orchestrator:!!values.is_orchestrator, allowed_tools:tools, media_models:[...new Set((values.media_models || []).map(String).map(s => s.trim()).filter(Boolean))]};
  }
  function number(value) { return value != null && value !== '' && Number.isFinite(Number(value)) ? Number(value).toLocaleString('id-ID') : '—'; }
  function money(value) { return value != null && value !== '' && Number.isFinite(Number(value)) ? '$' + Number(value).toFixed(5) : '—'; }
  function usageMetrics(row, mode) {
    if (!row) return '<p class="muted">Belum tersedia.</p>';
    const metric = (label, value) => '<div><dt>' + label + '</dt><dd>' + value + '</dd></div>';
    let html = '<dl class="usage-metrics">' + metric('Panggilan', number(row.pesan)) + metric('Token masuk', number(row.ptok)) + metric('Token keluar', number(row.ctok));
    if (mode === 'mock') html += '</dl><p class="muted small">Bukan tagihan. Token simulasi hanya perkiraan pengujian.</p>';
    else html += metric('Tercatat', money(row.recorded_cost)) + metric('Estimasi manual', money(row.estimated_cost)) + metric('Subtotal diketahui', money(row.cost)) + '</dl><p class="muted small">' + (mode === 'legacy' ? 'Data lama; asal biaya belum terverifikasi. ' : 'Harga manual belum diverifikasi. ') + (Number(row.unknown_count) > 0 ? number(row.unknown_count) + ' panggilan belum diketahui; total belum lengkap.' : row.unknown_count == null ? 'Kelengkapan biaya belum diketahui.' : 'Subtotal hanya mencakup biaya yang diketahui.') + '</p>';
    return html;
  }
  async function afterPending(pending, action) { if (pending) await pending; return action(); }
  return { escapeHtml, markdown, reconcileMessages, settingsPayload, parseUsdLimit, warnPercent, agentPayload, TOOLS, number, money, usageMetrics, afterPending, whatsappText, whatsappLink };
});
