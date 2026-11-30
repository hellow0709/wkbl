const $ = id => document.getElementById(id);
const form = $('form');
let records = new Map(), busy = false, toastTimer;
function toast(message) {
    $('toast').textContent = message; $('toast').hidden = false;
    clearTimeout(toastTimer); toastTimer = setTimeout(() => $('toast').hidden = true, 2500);
}
function renderPresets(selected = '') {
    $('preset').replaceChildren(new Option('프리셋 선택', ''));
    for (const [id, record] of records) $('preset').add(new Option(id, id));
    $('preset').value = selected;
    $('count').textContent = records.size + '개';
    $('delete').disabled = !selected || busy;
}
async function loadPresets() {
    try {
        const res = await fetch('/api/presets', {cache:'no-store'});
        if (!res.ok) throw Error();
        const rows = await res.json();
        for (const r of rows) if (!records.has(r.user_id)) records.set(r.user_id, r);
        renderPresets($('preset').value);
    } catch { toast('프리셋을 불러오지 못했습니다.'); }
}
function showResult(record, label) {
    $('url').value = record.url; $('open').href = record.url;
    $('result').hidden = false; $('status').textContent = label;
}
async function copyURL() {
    const text = $('url').value;
    if (!text) return;
    try {
        try { await navigator.clipboard.writeText(text); }
        catch { $('url').focus(); $('url').select(); if (!document.execCommand('copy')) throw Error(); }
        toast('클립보드에 복사되었습니다.');
    } catch { toast('자동 복사 실패 · 복사 버튼을 눌러주세요.'); }
}
$('copy').addEventListener('click', copyURL);
$('preset').addEventListener('change', () => {
    const record = records.get($('preset').value);
    $('delete').disabled = !record;
    if (!record) { $('result').hidden = true; return; }
    $('uid').value = record.user_id; $('pwd').value = '';
    showResult(record, '저장된 링크 · ' + new Date(record.updated_at).toLocaleString('ko-KR'));
    copyURL();
});
$('delete').addEventListener('click', async () => {
    const id = $('preset').value;
    if (!id || busy || !confirm(id + ' 프리셋을 삭제할까요?')) return;
    try {
        const res = await fetch('/api/delete',{method:'POST',body:new URLSearchParams({user_id:id})});
        if (!res.ok) throw Error();
        records.delete(id); renderPresets(); $('result').hidden = true; toast('프리셋 삭제 완료');
    } catch { toast('삭제에 실패했습니다.'); }
});
form.addEventListener('submit', async event => {
    event.preventDefault(); if (busy) return; busy = true;
    const body = new FormData(form), start = performance.now();
    $('generate').disabled = $('preset').disabled = $('delete').disabled = true;
    $('generate').textContent = '생성 중…'; $('loading').hidden = false;
    $('result').hidden = $('error').hidden = true; $('elapsed').textContent = '0.0';
    const timer = setInterval(() => $('elapsed').textContent = ((performance.now()-start)/1000).toFixed(1),100);
    try {
        const res = await fetch('/api/generate',{method:'POST',body});
        const data = await res.json();
        if (!res.ok || !data.success) throw Error(data.error || '생성 실패');
        if (data.saved) { records.set(data.user_id,data); renderPresets(data.user_id); }
        showResult(data, (data.saved ? '생성 및 저장 완료 · ' : 'URL 생성 완료 (DB 저장 실패) · ') + ((performance.now()-start)/1000).toFixed(2) + '초');
        $('loading').hidden = true; await copyURL();
    } catch(e) { $('error').textContent = e.message; $('error').hidden = false; }
    finally {
        clearInterval(timer); busy = false; $('generate').disabled = $('preset').disabled = false;
        $('delete').disabled = !$('preset').value; $('generate').textContent = '링크 생성 ↗'; $('loading').hidden = true;
    }
});
loadPresets();
