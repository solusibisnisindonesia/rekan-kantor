/* Single-business workflow. User input is rendered only through textContent/value. */
(() => {
'use strict';
const $ = id => document.getElementById(id);
const profileForm = $('profile-form'), briefForm = $('brief-form');
const channels = {whatsapp:'Pesan WhatsApp',instagram:'Caption Instagram',toko:'Deskripsi produk'};
const U = window.SobisUI;   // pembantu bersama dari ui.js (mis. tautan WhatsApp)
let overview = null, draft = null, busy = false, profileDirty = false, briefDirty = false;

function notice(message, error = false) {
  $('notice').textContent = message;
  $('notice').classList.toggle('error', error);
}
async function api(path, method = 'GET', body) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), path === '/drafts' ? 135000 : 15000);
  try {
  const response = await fetch('/api/business' + path, {method, cache:'no-store', signal:controller.signal,
    headers:{Accept:'application/json', ...(body ? {'Content-Type':'application/json'} : {})},
    ...(body ? {body:JSON.stringify(body)} : {})});
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Periksa isian: kolom wajib tidak boleh kosong atau melebihi batas karakter.');
  return data;
  } finally { clearTimeout(timeout); }
}
function latest() { return draft?.versions[0]; }
function changed() { return !!draft && $('draft-content').value.trim() !== latest().content; }
function controls() {
  profileForm.querySelector('fieldset').disabled = busy || !overview;
  briefForm.querySelector('fieldset').disabled = busy || !overview?.profile || profileDirty;
  $('profile-needed').hidden = !!overview?.profile && !profileDirty;
  $('profile-needed').textContent = profileDirty ? 'Simpan perubahan profil usaha sebelum membuat promosi.' : 'Simpan profil usaha di atas untuk mulai membuat promosi.';
  $('refresh').disabled = busy;
  const approved = draft && draft.approved_version === latest().version && !changed();
  $('draft-content').disabled = busy;
  $('save-revision').disabled = busy || !changed() || !$('draft-content').value.trim();
  $('approve').disabled = busy || !draft || changed() || approved;
  $('approve').textContent = approved ? '✓ Sudah disetujui' : 'Setujui naskah';
  $('use-style').disabled = busy || !draft || draft.approved_version !== latest().version || changed();
  $('copy').disabled = busy || !approved;
  $('download').setAttribute('aria-disabled', String(busy || !approved));
  if (approved && !busy) $('download').href = '/api/business/drafts/' + draft.id + '/download';
  else $('download').removeAttribute('href');
  const isiWa = approved && !busy ? U.whatsappLink(latest().content) : '';
  if (isiWa) { $('send-wa').href = isiWa; $('send-wa').removeAttribute('aria-disabled'); }
  else { $('send-wa').removeAttribute('href'); $('send-wa').setAttribute('aria-disabled', 'true'); }
  document.querySelectorAll('.history-row').forEach(button => { button.disabled = busy; });
  if (draft) $('draft-hint').textContent = changed() ? 'Perubahan belum disimpan. Simpan revisi, lalu setujui naskah.' : approved ? 'Naskah sudah disetujui. Anda bisa menyalin atau mengunduhnya.' : 'Periksa harga, klaim, kontak, dan periode penawaran sebelum menyetujui.';
}
async function action(fn) {
  if (busy) return;
  busy = true; controls();
  try { await fn(); }
  catch (error) { notice(error instanceof TypeError || error.name === 'AbortError' ? 'Aplikasi belum merespons. Masukan Anda tetap di halaman ini. Perbarui riwayat untuk memeriksa hasil sebelum mengulang.' : error.message, true); }
  finally { busy = false; controls(); }
}
function renderHistory() {
  const container = $('history'); container.replaceChildren();
  if (!overview.drafts.length) {
    const p = document.createElement('p'); p.className = 'hint'; p.textContent = 'Belum ada promosi. Coba buat yang pertama.'; container.append(p);
  }
  for (const item of overview.drafts) {
    const button = document.createElement('button'); button.type = 'button'; button.className = 'history-row';
    button.setAttribute('aria-current', String(item.id === draft?.id));
    const title = document.createElement('strong'); title.textContent = item.brief.goal;
    const meta = document.createElement('span'); meta.textContent = channels[item.brief.channel] + ' · v' + item.latest_version + ' · ' + (item.approved_version === item.latest_version ? 'Disetujui' : 'Perlu ditinjau') + ' · ' + item.created_at;
    button.append(title, meta);
    button.addEventListener('click', () => {
      if (changed() && !window.confirm('Revisi belum disimpan. Buka promosi lain dan tinggalkan perubahan ini?')) return;
      action(async () => { showDraft(await api('/drafts/' + item.id)); renderHistory(); notice('Promosi tersimpan dibuka.'); $('result').scrollIntoView({block:'start'}); });
    });
    container.append(button);
  }
}
function renderPagu() {
  const note = $('pagu-note'), pagu = overview?.pagu;
  if (!note || !pagu) return;
  const penting = pagu.keadaan === 'penuh' || pagu.keadaan === 'peringatan';
  note.hidden = pagu.keadaan === 'tanpa-batas' && pagu.mode !== 'live';
  note.textContent = pagu.pesan;
  note.classList.toggle('error', penting);
}
function renderStyles() {
  const panel = $('styles-panel');
  if (!panel || !overview) return;
  const contoh = overview.examples || [], batas = overview.example_limit || 5;
  panel.hidden = !contoh.length && !draft;
  $('styles-list').replaceChildren();
  if (!contoh.length) {
    const p = document.createElement('p');
    p.className = 'hint';
    p.textContent = 'Belum ada contoh. Setujui satu versi naskah, lalu tekan "Pakai sebagai contoh gaya".';
    $('styles-list').append(p);
    return;
  }
  for (const item of contoh) {
    const row = document.createElement('div');
    row.className = 'style-row';
    const text = document.createElement('p');
    text.textContent = 'v' + item.version + ' · ' + item.excerpt;
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'text-button';
    button.textContent = 'Cabut';
    button.addEventListener('click', () => action(async () => {
      await api('/drafts/' + item.draft_id + '/examples/' + item.id + '/remove', 'POST', {});
      await refresh();
      notice('Contoh gaya dicabut. Naskah berikutnya tidak lagi memakainya.');
    }));
    row.append(text, button);
    $('styles-list').append(row);
  }
  const catatan = document.createElement('p');
  catatan.className = 'hint';
  catatan.textContent = 'Terpakai ' + contoh.length + ' dari maksimal ' + batas + ' contoh.';
  $('styles-list').append(catatan);
}
function renderMode() {
  const live = overview.mode === 'live';
  $('mode').textContent = live ? 'AI aktif · API berbayar' : 'Mode contoh · Tanpa biaya AI';
  $('mode').classList.toggle('live', live);
  $('sample-help').hidden = live; $('live-consent').hidden = !live;
  briefForm.elements.confirm_live.required = live;
  $('generate').textContent = live ? 'Buat draf dengan AI →' : 'Buat contoh promosi →';
}
async function refresh(fillProfile = false) {
  overview = await api('');
  if (fillProfile && overview.profile) {
    for (const [key,value] of Object.entries(overview.profile)) profileForm.elements[key].value = value;
    profileDirty = false; $('profile-status').textContent = 'Profil usaha tersimpan.';
  }
  renderMode(); renderHistory(); renderPagu(); renderStyles(); renderRoutines(); renderDecisions();
}
function showDraft(data) {
  draft = data;
  $('result-empty').hidden = true; $('draft-panel').hidden = false;
  const sample = draft.versions[draft.versions.length - 1].mode === 'mock';
  $('draft-source').textContent = sample ? 'Contoh simulasi · Pola teks' : 'Draf dari AI';
  $('draft-state').textContent = 'Versi ' + latest().version + (draft.approved_version === latest().version ? ' · Disetujui' : ' · Perlu ditinjau');
  $('draft-context').textContent = draft.profile.name + ' / ' + channels[draft.brief.channel];
  $('draft-content').value = latest().content;
  renderStyles();
  $('brief-summary').textContent = 'Tujuan: ' + draft.brief.goal + '. Fakta: ' + (draft.brief.facts || 'Tidak ada tambahan.') + ' Profil usaha disimpan bersama promosi ini.';
  const list = $('version-list'); list.replaceChildren();
  for (const version of draft.versions) {
    const details = document.createElement('details'), summary = document.createElement('summary'), pre = document.createElement('pre');
    summary.textContent = 'Versi ' + version.version + ' · ' + (version.mode === 'manual' ? 'Diedit sendiri' : version.mode === 'mock' ? 'Contoh simulasi' : 'AI') + ' · ' + version.created_at;
    pre.textContent = version.content; details.append(summary, pre); list.append(details);
  }
  controls();
}
/* ── Rutinitas: kerja berulang terjadwal ─────────────────────────────────
   Rutinitas hanya MENYIAPKAN draf; persetujuan tetap milik pengguna, dan batas biaya
   tetap berlaku. Tanpa izin khusus, rutin tidak memakai API berbayar. */
const HARI_NAMA = ['Senin','Selasa','Rabu','Kamis','Jumat','Sabtu','Minggu'];
let routineEditId = null;
function routineHariSync() {
  const jenis = $('routine-jenis').value, kotak = $('routine-hari-box'), pilih = $('routine-hari');
  kotak.hidden = jenis === 'harian';
  if (jenis === 'mingguan') {
    $('routine-hari-label').textContent = 'Hari';
    pilih.replaceChildren(...HARI_NAMA.map((nama, i) => {
      const opsi = document.createElement('option'); opsi.value = String(i); opsi.textContent = nama; return opsi;
    }));
  } else if (jenis === 'bulanan') {
    $('routine-hari-label').textContent = 'Tanggal';
    pilih.replaceChildren(...Array.from({length:28}, (_, i) => {
      const opsi = document.createElement('option'); opsi.value = String(i + 1); opsi.textContent = 'Tanggal ' + (i + 1); return opsi;
    }));
  }
}
function resetRoutineForm() {
  routineEditId = null;
  $('routine-form').reset();
  $('routine-jam').value = '07:30';
  $('routine-save').textContent = 'Simpan rutinitas';
  $('routine-cancel').hidden = true;
  $('routine-error').hidden = true;
  routineHariSync();
}
function mulaiUbahRutin(rutin) {
  routineEditId = rutin.id;
  $('routine-title').value = rutin.title || '';
  $('routine-channel').value = rutin.channel || 'whatsapp';
  $('routine-goal').value = rutin.goal || '';
  $('routine-facts').value = rutin.facts || '';
  $('routine-jenis').value = rutin.jenis || 'harian';
  $('routine-jam').value = rutin.jam || '07:30';
  routineHariSync();
  if (rutin.hari !== null && rutin.hari !== undefined) $('routine-hari').value = String(rutin.hari);
  $('routine-live').checked = !!rutin.izinkan_biaya;
  $('routine-save').textContent = 'Simpan perubahan';
  $('routine-cancel').hidden = false;
  $('routine-error').hidden = true;
  $('routines').scrollIntoView({block:'start'});
}
function routineBody() {
  const jenis = $('routine-jenis').value;
  const body = {title: $('routine-title').value.trim(), channel: $('routine-channel').value,
                goal: $('routine-goal').value.trim(), facts: $('routine-facts').value.trim(),
                jenis, jam: $('routine-jam').value || '07:30', aktif: true,
                izinkan_biaya: $('routine-live').checked};
  if (jenis !== 'harian') body.hari = Number($('routine-hari').value);
  return body;
}
function renderRoutines() {
  const list = $('routine-list');
  const routines = overview?.routines || [];
  list.replaceChildren();
  if (!routines.length) {
    const p = document.createElement('p'); p.className = 'hint';
    p.textContent = 'Belum ada rutinitas. Buat satu: misalnya naskah promosi setiap Senin pagi.';
    list.append(p); return;
  }
  for (const rutin of routines) {
    const item = document.createElement('div'); item.className = 'routine-item';
    const judul = document.createElement('h3'); judul.textContent = rutin.title;
    const meta = document.createElement('p'); meta.className = 'routine-meta';
    meta.textContent = rutin.jadwal + ' · ' + channels[rutin.channel] + ' · ' + (rutin.aktif ? 'Aktif' : 'Nonaktif')
      + (rutin.izinkan_biaya ? ' · Boleh memakai AI berbayar' : ' · Mode contoh (tanpa biaya)');
    const jejak = document.createElement('p'); jejak.className = 'hint';
    jejak.textContent = (rutin.last_run_at ? 'Terakhir jalan ' + rutin.last_run_at : 'Belum pernah dijalankan.')
      + (rutin.last_note ? ' — ' + rutin.last_note : '') + ' · Jadwal berikutnya: ' + rutin.berikut;
    const aksi = document.createElement('div'); aksi.className = 'routine-actions';
    const jalan = document.createElement('button'); jalan.type = 'button'; jalan.textContent = 'Jalankan sekarang';
    jalan.addEventListener('click', () => action(async () => {
      const hasil = await api('/routines/' + rutin.id + '/run', 'POST');
      await refresh();
      if (hasil.hasil && hasil.hasil.draft_id) showDraft(await api('/drafts/' + hasil.hasil.draft_id));
      notice('Draf disusun dari rutinitas. Periksa dan setujui di panel Tinjau.');
      $('result').scrollIntoView({block:'start'});
    }));
    const ubah = document.createElement('button'); ubah.type = 'button'; ubah.className = 'secondary'; ubah.textContent = 'Ubah';
    ubah.addEventListener('click', () => mulaiUbahRutin(rutin));
    const hapus = document.createElement('button'); hapus.type = 'button'; hapus.className = 'text-button'; hapus.textContent = 'Hapus';
    hapus.addEventListener('click', () => {
      if (!window.confirm('Hapus rutinitas "' + rutin.title + '"? Naskah yang sudah tersusun tetap aman.')) return;
      action(async () => { await api('/routines/' + rutin.id + '/remove', 'POST'); await refresh(); notice('Rutinitas dihapus.'); });
    });
    aksi.append(jalan, ubah, hapus);
    item.append(judul, meta, jejak, aksi);
    list.append(item);
  }
}

/* ── Perlu keputusan Anda: naskah, batas biaya, rutin, usulan memori ──────
   Hanya menampilkan hal yang menunggu tindakan manusia; aplikasi tidak memutuskan sendiri. */
const DECISION_TARGET = {
  naskah: ['#result', 'Tinjau & gunakan'],
  rutin: ['#routines', 'Rutinitas'],
  biaya: ['#promotion', 'Promosi'],
  memori: ['/kantor#memories', 'Memori'],
};
const DECISION_TINGKAT = {penting: 'Penting', perhatian: 'Perhatikan', biasa: 'Biasa'};
function renderDecisions() {
  const panel = $('decisions'), list = $('decisions-list'), meta = $('decisions-meta');
  if (!panel || !list || !overview) return;
  const data = overview.keputusan || {butir: [], ringkas: {}};
  const butir = data.butir || [];
  panel.hidden = !butir.length;
  if (!butir.length) return;
  const total = (data.ringkas || {}).total || butir.length;
  if (meta) meta.textContent = total + ' hal menunggu keputusan Anda.';
  list.replaceChildren();
  for (const b of butir) {
    const target = DECISION_TARGET[b.jenis] || ['#result', 'Tinjau & gunakan'];
    const row = document.createElement('div');
    row.className = 'decision-row' + (b.tingkat === 'penting' ? ' penting' : '');
    const teks = document.createElement('div');
    const lencana = document.createElement('span');
    lencana.className = 'decision-tag';
    lencana.textContent = DECISION_TINGKAT[b.tingkat] || 'Biasa';
    const judul = document.createElement('strong');
    judul.textContent = b.judul || '';
    const ket = document.createElement('p');
    ket.textContent = b.keterangan || '';
    teks.append(lencana, judul, ket);
    const tautan = document.createElement('a');
    tautan.className = 'button secondary';
    tautan.href = target[0];
    tautan.textContent = 'Buka ' + target[1];
    row.append(teks, tautan);
    list.append(row);
  }
}

$('routine-form').addEventListener('submit', event => {
  event.preventDefault();
  $('routine-error').hidden = true;
  const body = routineBody();
  if (!body.title) { $('routine-error').textContent = 'Judul rutinitas wajib diisi.'; $('routine-error').hidden = false; return; }
  action(async () => {
    const ubah = routineEditId;
    await api(ubah ? '/routines/' + ubah : '/routines', ubah ? 'PUT' : 'POST', body);
    resetRoutineForm();
    await refresh();
    notice(ubah ? 'Rutinitas diperbarui.' : 'Rutinitas disimpan. Sobis akan menyiapkan naskahnya sesuai jadwal.');
  });
});
$('routine-jenis').addEventListener('change', routineHariSync);
$('routine-cancel').addEventListener('click', resetRoutineForm);
routineHariSync();

profileForm.addEventListener('input', () => { profileDirty = true; $('profile-status').textContent = 'Perubahan profil belum disimpan.'; controls(); });
profileForm.addEventListener('submit', event => { event.preventDefault();
  const body = Object.fromEntries(new FormData(profileForm));
  action(async () => {
  const result = await api('/profile', 'PUT', body);
  overview.profile = result.profile; profileDirty = false;
  $('profile-status').textContent = 'Profil usaha tersimpan.'; notice('Profil tersimpan. Sekarang ceritakan promosi yang ingin Anda buat.');
}); });
briefForm.addEventListener('submit', event => { event.preventDefault();
  if (changed() && !window.confirm('Revisi belum disimpan. Buat promosi baru dan tinggalkan perubahan ini?')) return;
  // FormData must be read before action() disables the fieldset.
  const body = Object.fromEntries(new FormData(briefForm)); body.confirm_live = briefForm.elements.confirm_live.checked;
  action(async () => {
    notice('Menyiapkan promosi… Tunggu hasilnya sebelum mengirim lagi.');
    showDraft(await api('/drafts', 'POST', body));
    briefDirty = false;
    briefForm.elements.confirm_live.checked = false;
    await refresh(); notice('Draf siap ditinjau. Anda bisa mengedit naskah sebelum menyetujuinya.');
    $('result').scrollIntoView({block:'start'});
  });
});
briefForm.addEventListener('input', () => { briefDirty = true; });
$('draft-content').addEventListener('input', controls);
$('save-revision').addEventListener('click', () => action(async () => {
  showDraft(await api('/drafts/' + draft.id + '/versions', 'POST', {expected_version:latest().version, content:$('draft-content').value}));
  await refresh(); notice('Revisi tersimpan sebagai versi baru. Versi sebelumnya tetap tersedia.');
}));
$('approve').addEventListener('click', () => action(async () => {
  showDraft(await api('/drafts/' + draft.id + '/approve', 'POST', {expected_version:latest().version}));
  await refresh(); notice('Naskah disetujui. Salin atau unduh untuk digunakan.');
}));
$('use-style').addEventListener('click', () => action(async () => {
  const data = await api('/drafts/' + draft.id + '/examples', 'POST', {version: latest().version});
  showDraft(data);
  await refresh();
  notice('Contoh gaya disimpan. Naskah berikutnya mengikuti gaya ini.');
}));
$('send-wa').addEventListener('click', event => {
  if ($('send-wa').getAttribute('aria-disabled') === 'true') {
    event.preventDefault();
    notice('Setujui dulu naskah versi ini, baru bisa dikirim lewat WhatsApp.', true);
    return;
  }
  notice('WhatsApp dibuka di tab baru. Pilih kontak atau grup, lalu tekan Kirim di WhatsApp.');
});
$('copy').addEventListener('click', () => action(async () => {
  try { await navigator.clipboard.writeText(latest().content); notice('Teks promosi sudah disalin.'); }
  catch (_) { $('draft-content').focus(); $('draft-content').select(); notice('Salin otomatis tidak tersedia. Tekan Ctrl+C atau pilih Salin pada perangkat Anda.'); }
}));
$('refresh').addEventListener('click', () => action(async () => { await refresh(); notice('Riwayat dan mode diperbarui.'); }));
window.addEventListener('beforeunload', event => { if (profileDirty || briefDirty || changed() || busy) { event.preventDefault(); event.returnValue = ''; } });
action(async () => {
  await refresh(true);
  if (overview.drafts.length) {
    showDraft(await api('/drafts/' + overview.drafts[0].id)); renderHistory();
    notice('Selamat datang kembali. Promosi terakhir siap dilanjutkan.');
  } else notice('Siap digunakan. Mulai dari profil usaha Anda.');
});
})();
