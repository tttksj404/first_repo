'use strict';
const VT = 'leet-sandbag-view', ROOT = '03. Knowledge/LEET 200일 읽기', TRIAL = ROOT + '/시간 재기/시험지.json', LOG = ROOT + '/시간 재기/기록.md', LIMIT = 270, MADE = ROOT + '/시간 재기/만든 문항.json';
const nfc = (s) => String(s).normalize('NFC');
const mmss = (s) => Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0');
const sq = (t) => t.replace(/\s/g, '').length;

// 노트 읽기 -----------------------------------------------------------------
function callouts(t) { // 맨 바깥 접힌 칸을 하나씩. 속의 '> '는 한 겹 벗긴다
  const out = []; let cur = null;
  for (const l of t.split('\n')) {
    if (/^> \[!/.test(l)) { cur = { title: l.replace(/^> \[![^\]]*\]-?\s*/, ''), lines: [] }; out.push(cur); }
    else if (/^>/.test(l) && cur) cur.lines.push(l.replace(/^> ?/, ''));
    else cur = null;
  }
  return out;
}
const split2 = (c) => { // 접힌 칸 속의 답 칸을 나눈다
  const i = c.lines.findIndex((l) => /^> \[!/.test(l)); return i < 0 ? [c.lines.join('\n'), ''] : [c.lines.slice(0, i).join('\n').trim(), c.lines.slice(i + 1).map((l) => l.replace(/^> ?/, '')).join('\n')];
};
const keys = (t, re) => { const o = {}; for (const l of t.split('\n')) { const m = l.match(re); if (m) o[m[1]] = { v: m[2], why: m[3] }; } return o; };
function parseReason(t) {
  const P = t.split(/^## (\d+)번째 문항[ \t]*$/m), out = [];
  for (let i = 1; i < P.length; i += 2) {
    const s = P[i + 1].split(/^## /m)[0], head = s.split(/^> \[!/m)[0], U = [...head.matchAll(/^\*\*([ㄱ-ㅎ]|\d)\.\*\* (.*)$/gm)].map((m) => ({ k: m[1], s: m[2] }));
    const q = { no: +P[i], body: head.split(/^\*\*(?:[ㄱ-ㅎ]|\d)\.\*\* /m)[0].trim(), units: U }, C = callouts(s);
    for (const c of C) {
      if (c.title.startsWith('모두 판정')) { const t0 = c.lines.join('\n'); q.key = keys(t0, /^- \*\*(\S+) ([OX])\*\* ?(.*)$/); q.src = c.lines[0]; }
      else if (c.title.startsWith('조건을 바꿔')) { const [a, b] = split2(c); q.mut = { text: a.replace(/무엇이 뒤집히고[^\n]*/, '').trim(), key: keys(b, /^- \*\*(\S+) ([OX])\*\* ?(.*)$/) }; }
      else { const [a, b] = split2(c); q.ex = { title: c.title, text: a.split(/^\*\*가\.\*\* /m)[0].trim(), units: [...a.matchAll(/^\*\*([가나다])\.\*\* (.*)$/gm)].map((m) => ({ k: m[1], s: m[2] })), key: keys(b, /^- \*\*([가나다]) ([^*]+)\*\* ?(.*)$/) }; }
    }
    if (!U.length || !q.key || U.some((u) => !q.key[u.k])) throw new Error(q.no + '번째 문항을 읽지 못했습니다');
    out.push(q);
  }
  return out;
}
function parsePassage(t) {
  const m = t.match(/^## 지문\s*\n+([\s\S]*?)\n+## 기록/m); if (!m) return null;
  const c = callouts(t.slice(m.index + m[0].length)), P = { paras: m[1].trim().split(/\n\n+/), tip: c.length ? c[c.length - 1].lines.join('\n') : '' };
  const q = c.find((x) => x.title.startsWith('글을 덮고')), a = c.find((x) => x.title.startsWith('적은 것과'));
  if (q) { const [u, k] = split2(q); P.quiz = { units: [...u.matchAll(/^\*\*(\d)\.\*\* (.*)$/gm)].map((x) => ({ k: x[1], s: x[2] })), key: keys(k, /^- \*\*(\d) ([OX])\*\* ?(.*)$/) }; }
  if (a) { P.answer = {}; let g = ''; for (const l of a.lines) { const h = l.match(/^\*\*(문단|주체|인과|예외|구조)\*\*$/); if (h) P.answer[g = h[1]] = []; else if (g && l.startsWith('- ')) P.answer[g].push(l.slice(2)); } }
  return P;
}
function record(t, F) { // '- 항목 이름…:' 줄 뒤에 적는다. 이미 적은 것이 있으면 덧붙인다
  const i = t.indexOf('## 기록'); if (i < 0) return t; let a = t.slice(0, i), b = t.slice(i);
  for (const [k, v] of Object.entries(F)) {
    if (!v) continue; const w = String(v).replace(/\s*\n\s*/g, ' / ');
    b = b.replace(new RegExp('^(- ' + k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '[^\\n]*?:)([ \\t]*)([^\\n]*)$', 'm'), (_, h, _s, old) => h + ' ' + (old.trim() ? old.trim() + ' / ' : '') + w);
  }
  return a + b;
}
const LOGHEAD = '---\ntype: summary\ncreated: 2026-12-28\nsources: []\ntags: [wiki, leet/시간재기]\n---\n\n# 시간 재기 기록\n\n플러그인이 적는다. 표의 줄은 지우거나 고치지 않는다.\n\n| 날짜 | 회 | 종류 | 글 | 글자 | 읽기 초 | 맞음 | 모두 | 풀이 초 | 본 적 |\n|---|---|---|---|---|---|---|---|---|---|\n';
const parseLog = (t) => [...t.matchAll(/^\| (\d{4}-\d\d-\d\d) \| (\d+) \| (기출|우리) \| ([^|]*) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (예|아니요) \|$/gm)].map((m) => ({ day: m[1], no: +m[2], kind: m[3], src: m[4], n: +m[5], sec: +m[6], ok: +m[7], all: +m[8], qsec: +m[9], seen: m[10] === '예' }));
function verdict(L) {
  const D = new Set(L.filter((x) => x.seen || x.sec < 60).map((x) => x.no)), U = L.filter((x) => !D.has(x.no)), f = (k) => { const r = U.filter((x) => x.kind === k), s = (c) => r.reduce((a, x) => a + x[c], 0); return { c: r.length, sec: s('sec') / r.length, rate: s('ok') / s('all'), per: 1000 * s('sec') / s('n') }; };
  const a = f('기출'), b = f('우리'); if (!a.c || !b.c) return { text: '아직 견줄 기록이 없습니다.' + (D.size ? ' 본 적 있는 글이나 1분도 안 읽고 넘긴 글이 든 회는 계산에서 뺍니다.' : '') };
  const r = b.sec / a.sec, d = b.rate - a.rate, p = b.per / a.per; let w;
  if (b.c < 3) w = '아직 판정하기 이릅니다. 3회 이상 쌓이면 판정합니다.';
  else if (r < 1.1 && d >= 0) w = '너무 가볍습니다. 더 무거운 글로 바꿔야 합니다.';
  else if (d < -0.25 || r > 1.7) w = '너무 무겁습니다. 이대로면 연습이 막히니 가볍게 고쳐야 합니다.';
  else if (r >= 1.1) w = '기출보다 알맞게 무겁습니다.';
  else w = '시간은 비슷한데 더 틀립니다. 어느 진술에서 틀렸는지 봐야 합니다.';
  return { text: `${w} 읽는 시간은 기출의 ${r.toFixed(2)}배(천 자당 ${p.toFixed(2)}배), 정답률은 기출 ${Math.round(a.rate * 100)}%, 우리 글 ${Math.round(b.rate * 100)}%입니다. ${b.c}회 기록이라 어림값입니다.`, r, d };
}
const HOWTO = { 주체: '주장이 나올 때마다 누구 말인지, 앞사람과 어디서 갈리는지 붙여 읽으세요.', 인과: '변화가 나오면 무엇이 늘 때 무엇이 어떻게 되는지 방향을 한 번 말하고 넘어가세요.', 예외: "'다만', '~한 경우에만'이 나오면 1초 멈추고 결론이 어떻게 바뀌는지 확인하세요.", 잇기: '문단이 바뀔 때 앞 문단의 무엇을 받아 말하는지 먼저 찾으세요.', 문단: '문단 끝마다 멈추고 한마디로 줄이세요.' };
// 기출 다섯 선지. 기록 한 줄: '묶음#번호 고른답 정답 확신|찍음 까닭 선지꼴' (못 풀면 고른답 0)
const NUM = ['①', '②', '③', '④', '⑤'], CAUSE = ['지문을 잘못 읽음', '선지를 잘못 읽음', '둘 중 잘못 고름', '시간 부족', '몰라서 찍음'], TRAPS = { 범위: '지문보다 넓거나 세게 말함', 방향: '원인과 결과, 늘고 줆이 뒤집힘', 주체: '남의 주장으로 돌림', 조건: '단서나 예외를 빠뜨림', 섞음: '따로인 두 내용을 이음', 없음: '지문에서 정할 수 없음' };
function parseTry(x) { const [id, a, k, sure, cause, trap] = String(x).split('|'); return { id, a: +a, k: +k, ok: a === k, sure: sure === '확신', cause: cause || '', trap: trap || '' }; }
function dueList(R, day) { // 틀리거나 찍은 문항은 3일 뒤, 맞히면 10일 뒤 한 번 더. 두 번 잇달아 확실히 맞히면 뺀다
  const H = {}; [...R].sort((a, b) => (a.t < b.t ? -1 : 1)).forEach((r) => r.L.forEach((x) => { const h = H[x.id] = H[x.id] || { in: false, n: 0 }; if (x.ok && x.sure) { if (h.in && ++h.n >= 2) h.in = false; } else { h.in = true; h.n = 0; } h.d = r.d; })); return Object.keys(H).filter((k) => H[k].in && dayGap(H[k].d, day) >= [3, 10][H[k].n]).sort((a, b) => (H[a].d < H[b].d ? -1 : 1));
}
function examNote(R, kind) { // 최근 첫 풀이의 정답률과 자주 걸린 선지, 까닭
  const L = R.filter((r) => !r.again).sort((a, b) => (a.t < b.t ? -1 : 1)).flatMap((r) => r.L).filter((x) => x.id[0] === kind).slice(-30); if (L.length < 9) return []; const o = [`최근 ${L.length}문항 가운데 ${L.filter((x) => x.ok).length}개 맞음(${Math.round((L.filter((x) => x.ok).length / L.length) * 100)}%), 찍어서 맞힌 것 ${L.filter((x) => x.ok && !x.sure).length}개`], W = L.filter((x) => !x.ok), top = (f) => { const n = {}; W.map(f).filter(Boolean).forEach((k) => { n[k] = (n[k] || 0) + 1; }); const k = Object.keys(n).sort((a, b) => n[b] - n[a])[0]; return k && n[k] >= 3 ? [k, n[k]] : null; };
  const t = top((x) => (TRAPS[x.trap] ? x.trap : '')), c = top((x) => x.cause); if (t) o.push(`틀릴 때 자주 고른 선지: ${t[0]} ${t[1]}번. ${TRAPS[t[0]]}. 고르기 전에 이것부터 확인하세요.`); if (c) o.push(`자주 틀린 까닭: ${c[0]} ${c[1]}번.`); return o;
}
function solid(a, w, k) { // 판정이 맞고, 고른 문단이 근거 문단에서 한 문단 안쪽이면 확실히 맞은 것
  return a === k.v && [...k.why.matchAll(/(\d+)(?:[~～·,]\s*(\d+))?문단/g)].some((m) => [m[1], m[2]].some((x) => x && Math.abs(+x - w) <= 1));
}
const ROLES = ['풀이·사례', '까닭', '결과·다음', '반박·한계', '나란히', '맺음'], SHAPE = { 1: 60, 2: 45, 3: 30 };
const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; }, dayGap = (a, b) => Math.round((Date.parse(b) - Date.parse(a)) / 864e5);
function passed(g, miss, ok) { // 제때 떠올렸고, 빠뜨린 문단이 하나 이하이고, 이음은 넷에 셋 이상, 진술은 다섯 이상
  const [a, b] = String(g['이음'] || '1/1').split('/').map(Number); return g['구조초'] <= SHAPE[g['구조단계']] && miss <= 1 && a / b >= 0.75 && ok >= 5;
}
function nextStage(L) { // 세 번 잇달아 통과하면 도움을 하나 빼고, 두 번 잇달아 못 하면 되돌린다
  let st = 2, up = 0, dn = 0; for (const m of L) { if (m['구조단계'] !== st) { st = m['구조단계']; up = dn = 0; } if (m['구조통과']) { up++; dn = 0; } else { dn++; up = 0; } if (up >= 3 && st < 3) { st++; up = dn = 0; } else if (dn >= 2 && st > 1) { st--; up = dn = 0; } } return st;
}
function weakness(L) { // 갈래마다 놓친 편수를 세어 가장 잦은 것과 까닭을 말한다
  const n = {}, w = { '못 봄': 0, '잘못 이음': 0 }; let ok = 0; for (const m of L) { ok += m['맞은진술']; const miss = [].concat(m['놓친것'] || []); new Set([...[].concat(m['틀린갈래'] || []), ...miss.map((x) => x.split(' ')[0])]).forEach((k) => { n[k] = (n[k] || 0) + 1; }); miss.forEach((x) => { const c = x.slice(x.indexOf(' ') + 1); if (c in w) w[c]++; }); }
  const [k] = Object.keys(n).sort((a, b) => n[b] - n[a]), o = [`진술은 평균 6개 중 ${(ok / L.length).toFixed(1)}개 맞았습니다.`]; if (!k) return [...o, '놓친 것이 없습니다. 더 무거운 글(★★★)로 올려도 됩니다.'];
  o.push(`가장 자주 놓친 것은 ${k}입니다(${L.length}편 중 ${n[k]}편). ${HOWTO[k] || ''}`); if (w['못 봄'] + w['잘못 이음'] >= 5) o.push(w['못 봄'] >= w['잘못 이음'] ? `아예 못 본 것이 ${w['못 봄']}번, 보고도 잘못 이은 것이 ${w['잘못 이음']}번입니다. 속도를 조금 늦추세요.` : `아예 못 본 것이 ${w['못 봄']}번, 보고도 잘못 이은 것이 ${w['잘못 이음']}번입니다. 속도보다 문단 사이 관계를 확인하세요.`); return o;
}
function nextExam(t, day) { // 아직 점수를 적지 않은 가장 이른 실전 점검. 사흘 앞부터 알린다
  const D = {}, done = new Set(); for (const m of String(t || '').matchAll(/^\|\s*(\d)차\s*\|([^|]*)\|/gm)) { const d = m[2].match(/^\s*(\d+)\/(\d+)\s*[월화수목금토일]/); if (d) { const y = (n) => `${+day.slice(0, 4) + n}-${d[1].padStart(2, '0')}-${d[2].padStart(2, '0')}`; D[m[1]] = dayGap(day, y(0)) < -200 ? y(1) : y(0); } else if (/\d/.test(m[2])) done.add(m[1]); }
  const k = Object.keys(D).sort().find((x) => !done.has(x)); return k && dayGap(day, D[k]) <= 3 ? { k, d: D[k], gap: dayGap(day, D[k]) } : null;
}
const scores = (t) => [...String(t || '').matchAll(/^\|\s*(\d)차\s*\|([^|]*)\|[^|]*\|([^|]*)\|/gm)].map((m) => { const q = [m[2], m[3]].map((x) => x.match(/^\s*(\d+)\s*\/\s*(\d+)\s*$/)); return q[0] && q[1] && { k: +m[1], ok: +q[0][1] + +q[1][1], n: +q[0][2] + +q[1][2] }; }).filter((x) => x && x.n && x.ok <= x.n);
const LOOKS = [60, 120, 240, 450];
function daily(R, made, t) { // 매일 푼 만든 문항을 응시자 예상 정답률과 견준다. 날마다 들여다봐도 거짓으로 올랐다고 하지 않게 정한 문항 수(60, 120, 240, 450)에서만 판정한다
  const P = {}; (made || []).forEach((x) => x.items.forEach((i) => { if (i.pr) P[`${x.id}#${i.no}`] = i.pr / 100; })); const seen = new Set(), D = []; [...R].filter((r) => !r.again).sort((a, b) => (a.t < b.t ? -1 : 1)).forEach((r) => r.L.forEach((x) => { if (P[x.id] && !seen.has(x.id)) { seen.add(x.id); D.push({ x: Date.parse(r.t) / 864e5, ok: x.ok ? 1 : 0, p: P[x.id] }); } }));
  const n = D.length, av = (L, f) => L.reduce((s, d) => s + f(d), 0) / L.length, pc = (v) => Math.round(v * 100); if (!n) return ''; const head = `새로 만든 문항 ${n}개: 나 ${pc(av(D, (d) => d.ok))}%, 응시자 예상 ${pc(av(D, (d) => d.p))}%. `, N = [...LOOKS].reverse().find((k) => k <= n); if (!N) return head + `${LOOKS[0]}문항이 쌓이면 실력이 올랐는지 말합니다.`;
  const Q = D.slice(0, N), mx = av(Q, (d) => d.x), y = (d) => d.ok - d.p, my = av(Q, y), sx = Q.reduce((s, d) => s + (d.x - mx) ** 2, 0), next = LOOKS.find((k) => k > n); if (sx < 1) return head; const b = Q.reduce((s, d) => s + (d.x - mx) * y(d), 0) / sx, sd = Math.sqrt(Q.reduce((s, d) => s + (y(d) - my - b * (d.x - mx)) ** 2, 0) / (N - 2)); let z = b * Math.sqrt(sx) / (sd || 1);
  const E = scores(t); if (N === LOOKS[3] && E.length > 1) { const a = E[0], c = E[E.length - 1]; z = (z + (c.ok / c.n - a.ok / a.n) / Math.sqrt(0.24 / a.n + 0.24 / c.n + 2 * 0.04 ** 2)) / Math.SQRT2; }
  const up = z * Math.sqrt(N / LOOKS[3]) > 1.73; return head + (up ? `앞 ${N}문항의 흐름을 난도에 맞춰 보니 실력이 올랐습니다. 운만으로는 이렇게 나오기 어렵습니다.` : `앞 ${N}문항으로는 올랐다고 말하기에 이릅니다.`) + (!up && next ? ` ${next}문항에서 다시 봅니다.` : '');
}
function effect(t) { // 실전 점검 표에서 첫 회와 마지막 회를 견준다. 운과 해마다 다른 난도(4%p)로 오를 수 있는 폭을 넘어야 올랐다고 말한다
  const L = scores(t), pc = (x) => Math.round(x * 100);
  if (!L.length) return '아직 모릅니다. 실전 점검 1차 점수가 출발점이 됩니다. 출발점이 없으면 나중에 올랐는지 가릴 수 없습니다.'; const a = L[0], b = L[L.length - 1], r = (x) => x.ok / x.n; if (L.length < 2) return `출발점은 ${pc(r(a))}%(${a.ok}/${a.n})입니다. 다음 실전 점검을 풀면 견줍니다.`;
  const q = (a.ok + b.ok) / (a.n + b.n), e = 1.64 * Math.sqrt(q * (1 - q) * (1 / a.n + 1 / b.n) + 2 * 0.04 * 0.04), d = r(b) - r(a), h = `${a.k}차 ${pc(r(a))}%에서 ${b.k}차 ${pc(r(b))}%입니다. `;
  return h + (d > e ? '운으로 보기 어려울 만큼 올랐습니다. 이대로 이어 가세요. 다만 모래주머니 덕인지 다른 공부 덕인지는 이 점수만으로 나눌 수 없습니다.' : d > 0 ? `올랐지만 ${pc(e)}%p를 넘지 않아 운일 수 있습니다. 다음 회에서 다시 봅니다.` : '오르지 않았습니다. 모래주머니 지문을 주 두 편으로 줄이고 그 시간에 기출 선지를 푸세요.');
}
module.exports = { nextExam, effect, parseTry, dueList, examNote, passed, nextStage, solid, weakness, parseReason, parsePassage, record, parseLog, verdict, LOGHEAD, sq };

// 화면 ----------------------------------------------------------------------
if (typeof require === 'function') {
  const { Plugin, ItemView, MarkdownRenderer, Notice, TFile, Platform } = require('obsidian');
  const MAPS = ROOT + '/시간 재기/논증지도.json', DROP = ['범위', '방향', '주체', '조건', '섞음', '없음', '맞음'], EXAM = ROOT + '/시간 재기/기출.json', EXLOG = '기출 기록', esc = (t) => t.replace(/([*_~`\[\]$<>#])/g, '\\$1').replace(/\\<(\/?)u\\>/g, '<$1u>').replace(/\n/g, '  \n'), under = (el, t) => t.split(/<\/?u>/).forEach((x, n) => { if (x) (n % 2 ? el.createEl('u') : el.createSpan()).setText(x); });
  class V extends ItemView {
    constructor(leaf, pl) { super(leaf); this.pl = pl; this.run = 0; }
    getViewType() { return VT; }
    getDisplayText() { return 'LEET 모래주머니'; }
    getIcon() { return 'timer'; }
    full() { return this.app.loadLocalStorage('lsb-full') === '1'; } // 꺼져 있으면(기본) 시작, 풀기, 채점만 한다
    async onOpen() { await this.home(); }
    async onClose() { this.stop(); }
    stop() { if (this.tick) window.clearInterval(this.tick); this.tick = null; }
    clear() { this.stop(); this.run++; this.contentEl.empty(); this.contentEl.addClass('lsb'); this.contentEl.scrollTop = 0; return this.contentEl; }
    md(el, t, path) { return MarkdownRenderer.render(this.app, t, el, path || '', this); }
    btn(el, t, f, cls) { const b = el.createEl('button', { text: t, cls: cls || '' }); b.addEventListener('click', async () => { if (b.disabled) return; b.disabled = true; try { await f(b); } catch (e) { console.error(e); new Notice('LEET 모래주머니: ' + e.message, 8000); } finally { b.disabled = b.hasClass('lsb-off'); } }); return b; }
    clock(el, limit, on) { // 앱을 잠깐 벗어나도 시계는 계속 간다
      const bar = el.createDiv('lsb-bar'), s = bar.createSpan({ cls: 'lsb-time', text: '0:00' }), t0 = Date.now(); let hit = false, sure = 0; const q = bar.createEl('button', { cls: 'lsb-quit', text: '그만두기' }); q.addEventListener('click', () => { if (Date.now() - sure < 4000) return this.home(); sure = Date.now(); q.setText('한 번 더 누르면 그만둠'); window.setTimeout(() => q.setText('그만두기'), 4000); });
      const f = () => { const v = (Date.now() - t0) / 1000; s.setText(mmss(v)); if (limit && v >= limit && !hit) { hit = true; bar.addClass('lsb-over'); if (on) on(bar); } };
      this.stop(); this.tick = window.setInterval(f, 250); return { bar, sec: () => Math.round((Date.now() - t0) / 1000), stop: () => { this.stop(); f(); q.remove(); this.pl.nav(); } };
    }
    files(dir) { const p = nfc(ROOT + '/' + dir + '/'); return this.app.vault.getMarkdownFiles().filter((f) => nfc(f.path).startsWith(p)).sort((a, b) => (nfc(a.path) < nfc(b.path) ? -1 : 1)); }
    fm(f) { return (this.app.metadataCache.getFileCache(f) || {}).frontmatter || {}; }
    async readTrial() { try { return JSON.parse(await this.app.vault.adapter.read(TRIAL)); } catch (e) { return null; } }
    async readLog() { const a = this.app.vault.adapter; return (await a.exists(LOG)) ? a.read(LOG) : LOGHEAD; }

    async home() {
      const el = this.clear(), run = this.run, day = window.moment().format('YYYY-MM-DD'); el.createEl('h2', { text: 'LEET 모래주머니' });
      const row = (box, f, go) => { const m = this.fm(f), r = box.createDiv('lsb-row'); r.createDiv({ cls: 'lsb-name', text: (nfc(f.basename).match(/\d{4}-\d\d-\d\d/) || [''])[0].slice(5) + ' ' + (m['제목'] || nfc(f.basename)) + (m['완료'] ? ' ✓ ' + (m['초'] ? mmss(m['초']) : '') : '') }); this.btn(r, m['완료'] ? '다시' : '시작', () => go(f), m['완료'] ? '' : 'mod-cta'); };
      const date = (f) => (nfc(f.basename).match(/\d{4}-\d\d-\d\d/) || [''])[0];
      const full = this.full(), old = []; const sec = (title, dir, go) => {
        const box = el.createDiv('lsb-box'); box.createEl('h3', { text: title }); const L = this.files(dir).filter((f) => date(f) && date(f) <= day), now = L.filter((f) => date(f) === day), late = L.filter((f) => date(f) < day && !this.fm(f)['완료'] && (dir !== '일별' || this.fm(f)['출처'] === '논문으로 만든 지문')).slice(-3);
        if (!full) { late.forEach((f) => old.push([f, go])); late.length = 0; }
        if (!now.length && !late.length) box.createDiv({ text: '오늘 할 것이 없습니다.' }); now.forEach((f) => row(box, f, go)); if (late.length) { box.createDiv({ cls: 'lsb-dim', text: '밀린 것' }); late.forEach((f) => row(box, f, go)); }
      };
      const ef = this.app.vault.getMarkdownFiles().find((f) => nfc(f.path) === nfc(ROOT + '/05. 실전 점검.md')), et = ef ? await this.app.vault.read(ef) : ''; if (run !== this.run) return; const ne = nextExam(et, day);
      if (ne) { const x = el.createDiv('lsb-box'); x.createEl('h3', { text: `실전 점검 ${ne.k}차` }); const r = x.createDiv('lsb-row'); r.createDiv({ cls: 'lsb-name', text: ne.gap > 0 ? `${ne.gap}일 뒤(${+ne.d.slice(5, 7)}/${+ne.d.slice(8)})에 풉니다. 미리 펼쳐 보지 마세요.` : '시험지와 정답, 점수 적는 표가 한 쪽에 있습니다.' }); if (ne.gap <= 0) this.btn(r, '열기', () => this.app.workspace.getLeaf('tab').openFile(ef), 'mod-cta'); }
      sec('오늘 언어이해', '일별', (f) => this.passage(f)); sec('오늘 추리논증', '추리논증', (f) => this.reason(f));
      const nf = this.app.vault.getMarkdownFiles().find((f) => nfc(f.path) === nfc(ROOT + '/06. 기출형 문항 시험판.md'));
      const EM = ((await this.exams()) || {}).made || []; if (run !== this.run) return;
      if (nf || EM.length) { const x = el.createDiv('lsb-box'); x.createEl('h3', { text: '새로 만든 문항' }); const sn = new Set(this.tries().filter((q) => !q.again).flatMap((q) => q.L.map((y) => y.id.split('#')[0]))), left = EM.filter((y) => !y.day && !sn.has(y.id));
        if (EM.length) { const r = x.createDiv('lsb-row'); r.createDiv({ cls: 'lsb-name', text: left.length ? `${left[0].name} (${left.length}세트 남음)` : `${EM.filter((y) => !y.day).length}세트를 모두 풀었습니다 ✓` }); if (left.length) this.btn(r, '시작', () => this.exam([left[0]]), 'mod-cta'); }
        if (nf && !EM.length) { const r = x.createDiv('lsb-row'); r.createDiv({ cls: 'lsb-name', text: '기출형 문항 시험판: 지문 2편, 6문항' }); this.btn(r, '열기', () => this.app.workspace.getLeaf('tab').openFile(nf)); } }
      await this.examBox(el, run, day); if (run !== this.run) return;
      const T = await this.readTrial(), L = parseLog(await this.readLog()); if (run !== this.run) return;
      const top = el; let z = el; if (!full) { z = top.createEl('details', { cls: 'lsb-more' }); z.createEl('summary', { text: '더 보기' }); if (old.length) { const o = z.createDiv('lsb-box'); o.createEl('h3', { text: '밀린 것' }); old.forEach(([f, go]) => row(o, f, go)); } }
      const box = z.createDiv('lsb-box'); box.createEl('h3', { text: '시간 재기: 기출과 견주기' });
      if (!T) box.createDiv({ text: '시험지가 아직 없습니다. 동기화가 끝나면 나타납니다.' });
      else {
        const done = new Set(L.map((x) => x.no)), nx = T.sessions.findIndex((_, i) => !done.has(i + 1)); box.createDiv({ text: `${done.size}/${T.sessions.length}회 마침. 한 회에 글 두 편, 20분쯤 걸립니다. 어느 쪽이 기출인지는 다 푼 뒤에 보여 줍니다.` });
        if (L.length) box.createDiv({ cls: 'lsb-verdict', text: verdict(L).text }); if (nx >= 0) this.btn(box, `${nx + 1}회 시작`, () => this.trial(T, nx, day), 'mod-cta');
      }
      const seen = new Set(L.map((x) => x.no)), hold = new Set(T ? T.sessions.flatMap((q, i) => (seen.has(i + 1) ? [] : q.texts.map((t) => nfc(t.src)))) : []); // 아직 안 푼 시험지의 글은 미리 보여 주지 않는다
      if (full) { this.again(z); this.pick(z); } this.weak(z);
      const S = this.files('소재별').filter((f) => !this.fm(f)['완료'] && !hold.has(nfc(f.basename))), b2 = z.createDiv('lsb-box'); b2.createEl('h3', { text: '더 읽기' }); b2.createDiv({ text: `소재별 지문 ${S.length}편이 남았습니다.` }); if (S.length) this.btn(b2, '아무거나 한 편', () => this.passage(S[Math.floor(Math.random() * S.length)]));
      const eb = z.createDiv('lsb-box'); eb.createEl('h3', { text: '훈련 효과가 있나' }); eb.createDiv({ text: effect(et) }); const dl = daily(this.tries(), EM, et); if (dl) eb.createDiv({ text: dl }); examNote(this.tries(), 'N').forEach((t) => eb.createDiv({ cls: 'lsb-dim', text: '새로 만든 문항: ' + t }));
      const md = z.createDiv('lsb-box'); md.createEl('h3', { text: '푸는 방식' }); md.createDiv({ text: full ? '지금은 자세히입니다. 뼈대 떠올리기, 문단 잇기, 버린 까닭 고르기까지 합니다.' : '지금은 간단히입니다. 풀고 채점하면 끝나고 기록은 저절로 남습니다.' }); this.btn(md, full ? '간단히로 바꾸기' : '자세히로 바꾸기', async () => { this.app.saveLocalStorage('lsb-full', full ? null : '1'); await this.home(); });
    }
    // 논증 지도 -------------------------------------------------------------
    async maps() { if (this.pl.MP) return this.pl.MP; try { this.pl.MP = JSON.parse(await this.app.vault.adapter.read(MAPS)); } catch (e) { return {}; } return this.pl.MP; }
    drawn() { return [...this.files('추리논증'), ...this.files(EXLOG)].reduce((n, f) => n + (String(this.fm(f)['지도'] || '').match(/\//g) || []).length, 0); }
    async argmap(el, id, done) { // 주장마다 무엇을 받치는지 잇는다. 스무 개를 그린 뒤에는 먼저 제 손으로 적는다
      const M = (await this.maps())[id]; if (!M) return; const n = M.c.length, box = el.createEl('details', { cls: 'lsb-box' }); box.open = this.full(); box.createEl('summary', { text: '논증 지도 그리기 (논증형, 5분쯤)' }); box.createDiv({ cls: 'lsb-dim', text: '글을 보면서 합니다. 맺음 주장 하나를 고르고, 나머지는 어느 주장에 바로 이어지고 무슨 일을 하는지 고릅니다.' });
      const show = () => {
        const S = M.c.map((c, i) => { const d = box.createDiv('lsb-unit'); d.createDiv({ text: `${i + 1}. ${c.s}` }); const w = d.createDiv('lsb-choice'), a = w.createEl('select'), b = w.createEl('select'); a.createEl('option', { text: '어디에 잇나', value: '' }); a.createEl('option', { text: '맺음(맨 위 주장)', value: '0' }); M.c.forEach((_, j) => { if (j !== i) a.createEl('option', { text: `${j + 1}번에`, value: String(j + 1) }); }); [['', '하는 일'], ['이유', '이유·원인'], ['반박', '맞섬·반박'], ['풀이', '풀이·사례']].forEach(([v, t]) => b.createEl('option', { text: t, value: v })); a.addEventListener('change', () => { b.toggleClass('lsb-hide', a.value === '0'); }); return { d, a, b, m: d.createDiv() }; });
        let first = null; const go = this.btn(box, '지도 맞춰 보기', async () => {
          if (S.some((x) => !x.a.value || (x.a.value !== '0' && !x.b.value))) { new Notice('아직 잇지 않은 주장이 있습니다'); return; } let ok = 0, all = 0;
          M.c.forEach((c, i) => { const x = S[i], y = +x.a.value === c.up && (c.up === 0 || x.b.value === c.rel); x.d.removeClass('lsb-good', 'lsb-bad'); x.m.setText(''); if (c.ok) { all++; ok += y; x.d.addClass(y ? 'lsb-good' : 'lsb-bad'); } });
          if (first === null) { first = `${ok}/${all}`; if (ok < all) { new Notice(`${all}개 중 ${ok}개 맞음. 붉은 줄을 한 번 고쳐 보세요.`, 6000); go.setText('고친 지도 맞춰 보기'); return; } }
          go.remove(); M.c.forEach((c, i) => { S[i].a.disabled = S[i].b.disabled = true; S[i].m.setText(`${c.up ? `${c.up}번의 ${c.rel}` : '맺음'}${c.ok ? '' : ' (읽는 이마다 갈려 채점하지 않음)'}`); });
          box.createDiv({ cls: 'lsb-label', text: `처음에 ${first} 맞음` }); const t = box.createDiv(), walk = (u, k) => M.c.forEach((c, i) => { if (c.up === u) { const l = t.createDiv({ text: `${u ? `[${c.rel}] ` : ''}${i + 1}. ${c.s}` }); l.style.marginLeft = k * 18 + 'px'; walk(i + 1, k + 1); } }); walk(0, 0);
          const end = (h) => { if (done) done(`${id} ${first}${h}`); }; end('');
          if (M.hid) { box.createDiv({ cls: 'lsb-label', text: `글이 말하지 않았지만 ${M.hid.of}번이 서려면 꼭 있어야 하는 것은?` }); const L = box.createDiv('lsb-opts'), O = M.hid.opt.map((o, j) => { const b = L.createEl('button', { cls: 'lsb-opt', text: `${NUM[j]} ${o}` }); b.addEventListener('click', () => { if (b.disabled) return; O.forEach((x, k) => { x.disabled = true; if (k + 1 === M.hid.ans) x.addClass('lsb-right'); }); const y = j + 1 === M.hid.ans; box.createDiv({ cls: y ? 'lsb-ok' : 'lsb-no', text: `${y ? '맞음' : '틀림'}. ${M.hid.why}` }); end(y ? ' 전제O' : ' 전제X'); }); return b; }); }
        }, 'lsb-wide');
      };
      if (this.drawn() >= 20) { box.createDiv({ cls: 'lsb-label', text: '먼저 맺음 주장과 큰 이유, 숨은 전제를 제 말로 적으세요.' }); box.createEl('textarea', { attr: { rows: 4 } }); const b = this.btn(box, '다 적음', () => { b.remove(); show(); }); } else show();
    }
    // 기출 다섯 선지 ---------------------------------------------------------
    async exams() { if (this.pl.EX) return this.pl.EX; try { this.pl.EX = JSON.parse(await this.app.vault.adapter.read(EXAM)); } catch (e) { return null; } try { this.pl.EX.made = JSON.parse(await this.app.vault.adapter.read(MADE)); } catch (e) { this.pl.EX.made = []; } return this.pl.EX; }
    tries() { return this.files(EXLOG).map((f) => this.fm(f)).filter((m) => Array.isArray(m['결과'])).map((m) => ({ d: String(m['날짜']), t: String(m['푼때']), again: !!m['다시'], L: m['결과'].map(parseTry) })); }
    async examBox(el, run, day) {
      const E = await this.exams(); if (!E || run !== this.run) return; const R = this.tries(), seen = new Set(R.filter((r) => !r.again).flatMap((r) => r.L.map((x) => x.id.split('#')[0]))), w = new Date(day + 'T12:00').getDay(), box = el.createDiv('lsb-box'); box.createEl('h3', { text: '기출 다섯 선지' });
      const did = (k) => new Set(R.filter((r) => !r.again && r.d === day).flatMap((r) => r.L.filter((x) => x.id[0] === k).map((x) => x.id))).size, line = (t, b, f, on) => { const r = box.createDiv('lsb-row'); r.createDiv({ cls: 'lsb-name', text: t }); this.btn(r, b, f, on ? 'mod-cta' : ''); };
      const v = E.verbal.filter((x) => !seen.has(x.id)), q = E.reason.filter((x) => !seen.has(x.id)), dv = did('V'), dr = did('R'), vd = w === 2 || w === 4; if (v.length) line(dv ? '언어이해: 오늘 한 묶음 풂 ✓' : `언어이해 ${v[0].id.slice(1, 5)}학년도 ${v[0].id.slice(6)}번${vd ? ' (오늘 할 것, 시간이 없으면 이것만)' : ' (화·목)'}`, dv ? '더 풀기' : '시작', () => this.exam([v[0]]), vd && !dv);
      if (q.length) { const on = day >= '2027-04-08' && w > 0 && w < 6; line(dr >= 3 ? '추리논증: 오늘 세 문항 풂 ✓' : `추리논증 세 문항${on ? ' (오늘 할 것)' : ' (4월 8일부터 평일)'}`, dr >= 3 ? '더 풀기' : '시작', () => this.exam(q.slice(0, 3)), on && dr < 3); }
      const D = dueList(R, day), by = {}; [...E.verbal, ...E.reason, ...E.made].forEach((x) => { by[x.id] = x; }); const X = D.slice(0, 3).map((k) => { const [i, n] = k.split('#'), x = by[i]; return x && { ...x, items: x.items.filter((e) => String(e.no) === n) }; }).filter((x) => x && x.items.length); if (X.length) line(`틀리거나 찍은 문항 ${D.length}개를 다시 풀 때`, `${X.length}개 다시 풀기`, () => this.exam(X, true), true);
      for (const [k, n] of [['V', '언어이해'], ['R', '추리논증']]) examNote(R, k).forEach((t, i) => box.createDiv({ cls: i ? '' : 'lsb-label', text: i ? t : n + ' ' + t }));
    }
    async stem(box, i) { await this.pics(box, `**${i.no}.** ${esc(i.stem)}`, i.fig, `${i.no}번`); }
    async pics(box, s, fig, nm) { // 글 가운데 [그림1] 자리에 원본에서 자른 그림을 넣는다. 누르면 두 배로 커진다
      for (const [n, t] of s.split(/\s*\\\[그림(\d)\\\]\s*/).entries()) {
        if (n % 2 === 0) { if (t.trim()) await this.md(box.createDiv(), t, ''); continue; }
        const w = box.createDiv('lsb-fig'), m = w.createEl('img', { attr: { alt: `${nm} 그림 ${t}`, src: this.app.vault.adapter.getResourcePath(`${ROOT}/시간 재기/그림/${(fig || {})[t]}`) } }); m.addEventListener('click', () => w.toggleClass('lsb-big', !w.hasClass('lsb-big'))); m.addEventListener('error', () => { w.setText('그림이 아직 넘어오지 않았습니다. 동기화한 뒤 다시 여세요.'); });
      }
    }
    async exam(X, again, note) {
      const made = X.some((x) => x.id[0] === 'N'), odd = {};
      const Q = X.flatMap((x) => x.items.map((i) => ({ ...i, id: `${x.id}#${i.no}`, psg: x.psg }))), lim = Q.reduce((n, q) => n + (q.id[0] === 'R' ? 188 : 140), 0), el = this.clear(); const full = this.full(), name = again ? '틀리거나 찍은 문항 다시 풀기' : made ? X[0].name : `${X[0].id.slice(1, 5)}학년도 ${X[0].id[0] === 'V' ? '언어이해' : '추리논증'}`; el.createEl('h3', { text: name }); el.createDiv({ text: `${Q.length}문항, 실제 시험 속도로 ${mmss(lim)}입니다. ${again ? '답이 기억나도 다섯 선지가 왜 맞고 틀린지 모두 짚은 뒤 고릅니다.' : '확신이 없으면 찍음도 함께 누릅니다.'}` });
      const begin = async () => {
        const e = this.clear(), run = this.run, A = {}, G = {}, U = {}, box = createDiv(); if (!full) box.createEl('h3', { text: name }); for (const x of X) {
          if (x.psg.length) { const d = box.createDiv('lsb-text'); for (const p of x.psg) await this.pics(d.createDiv('lsb-para'), esc(p), x.fig, '글'); }
          for (const i of x.items) { const k = `${x.id}#${i.no}`, d = U[k] = box.createDiv('lsb-box'); await this.stem(d.createDiv('lsb-text'), i); const L = d.createDiv('lsb-opts'), O = i.opt.map((t, j) => { const b = L.createEl('button', { cls: 'lsb-opt' }); under(b, `${NUM[j]} ${t}`); b.addEventListener('click', () => { if (A.locked) return; A[k] = j + 1; O.forEach((y) => y.removeClass('lsb-on')); b.addClass('lsb-on'); }); return b; }); d.opts = O; const g = d.createEl('button', { text: '찍음' }); g.addEventListener('click', () => { if (A.locked) return; G[k] = !G[k]; g.toggleClass('lsb-on', !!G[k]); }); d.guess = g; }
        }
        if (run !== this.run) return; const c = this.clock(e, lim, () => new Notice('실제 시험이라면 여기까지입니다. 이어서 풀되 다음에는 이 안에 끝내 보세요.', 6000)); if (!full) c.bar.createSpan({ cls: 'lsb-dim', text: `${mmss(lim)} 안에` }); e.appendChild(box);
        const go = this.btn(e, '채점', async () => {
          const no = Q.filter((q) => !A[q.id]); if (no.length && !this.sure) { this.sure = true; new Notice(`고르지 않은 문항이 ${no.length}개입니다. 못 푼 것으로 두려면 한 번 더 누르세요.`); return; } this.sure = false; A.locked = true; c.stop(); const sec = c.sec(), M = {}, MP = {}; go.remove(); const RU = full && X[0].id[0] === 'V' ? await this.drops(e, Q, A, U) : {}; let ok = 0;
          for (const q of Q) {
            const d = U[q.id], a = A[q.id] || 0, y = a === q.ans; ok += y; d.addClass(y ? 'lsb-good' : 'lsb-bad'); d.guess.remove(); d.opts.forEach((b, j) => { b.disabled = true; if (j + 1 === q.ans) b.addClass('lsb-right'); }); d.createDiv({ cls: y ? 'lsb-ok' : 'lsb-no', text: `${y ? '맞음' : a ? '틀림' : '못 풂'}. ${q.id[0] === 'N' ? '정답' : '공식 정답'} ${NUM[q.ans - 1]}` });
            const w = d.createEl('details'); w.open = !y || !!G[q.id]; w.createEl('summary', { text: '선지마다 까닭' }); q.why.forEach((t, j) => w.createDiv({ cls: j + 1 === a && !y ? 'lsb-no' : '', text: `${NUM[j]} ${t || '까닭이 검사를 통과하지 못해 뺐습니다. 지문에서 직접 확인하세요.'}${t && q.trap && TRAPS[q.trap[j]] ? ` [${q.trap[j]}: ${TRAPS[q.trap[j]]}]` : ''}${t && q.p && q.p[j] ? ` (${q.p[j]}문단)` : ''}` }));
            const u = RU[q.id]; if (u) { const real = q.trap[u.o - 1] || '없음', hit = u.o === q.ans ? false : u.t === real; u.r = real; u.hit = hit; d.createDiv({ cls: hit ? 'lsb-ok' : 'lsb-no', text: u.o === q.ans ? `헷갈려서 버린 ${NUM[u.o - 1]}이 정답이었습니다.` : `버린 까닭 ${hit ? '맞음' : `다름. ${NUM[u.o - 1]}은 ${real === '맞음' ? '지문과 맞는 진술' : `${real}: ${TRAPS[real]}`}`}` }); }
            if (q.id[0] === 'R') await this.argmap(d, q.id.split('#')[0], (x) => { MP[q.id] = x; });
            if (q.id[0] === 'N') { const b = d.createEl('button', { text: '문항이 이상함' }); b.addEventListener('click', () => { odd[q.id] = !odd[q.id]; b.toggleClass('lsb-on', odd[q.id]); }); }
            if (!y) { d.createDiv({ cls: 'lsb-label', text: full ? '왜 틀렸나' : '왜 틀렸나 (안 골라도 됩니다)' }); const z = d.createDiv('lsb-choice'); for (const l of CAUSE) { const b = z.createEl('button', { text: l }); b.addEventListener('click', () => { M[q.id] = l; z.querySelectorAll('button').forEach((x) => x.removeClass('lsb-on')); b.addClass('lsb-on'); }); } }
          }
          (full ? e : box.insertBefore(createDiv('lsb-verdict'), box.querySelector('.lsb-box'))).createEl('h3', { text: `${Q.length}문항 중 ${ok}개 맞음, ${mmss(sec)} (시험 속도 ${mmss(lim)})${made && Q.every((q) => q.pr) ? `. 응시자 예상은 ${(Q.reduce((s, q) => s + q.pr, 0) / 100).toFixed(1)}개` : ''}` }); e.createDiv({ cls: 'lsb-dim', text: made ? '새로 만든 문항은 정답과 까닭을 모두 AI가 쓰고 다른 AI가 살폈습니다. 납득되지 않으면 문항이 이상함을 누르세요.' : '정답은 공식 정답표 것이고, 까닭은 AI가 쓰고 다른 AI가 살핀 것입니다.' });
          const t = new Date(); let file = null; const write = async () => {
            const no2 = Q.filter((q) => A[q.id] !== q.ans && !M[q.id]); if (full && no2.length) { new Notice(`왜 틀렸는지 고르지 않은 문항이 ${no2.length}개입니다`); return false; } const day = today(), a = this.app.vault.adapter, dir = ROOT + '/' + EXLOG; if (!(await a.exists(dir))) await this.app.vault.createFolder(dir);
            const res = Q.map((q) => [q.id, A[q.id] || 0, q.ans, G[q.id] || !A[q.id] ? '찍음' : '확신', M[q.id] || '', A[q.id] && A[q.id] !== q.ans ? (q.trap || [])[A[q.id] - 1] || '' : ''].join('|')), nm = `${day} ${again ? '다시 풀기' : X.map((x) => x.id).join(' ')} ${String(t.getHours()).padStart(2, '0')}${String(t.getMinutes()).padStart(2, '0')}${String(t.getSeconds()).padStart(2, '0')}`;
            const body = ['---', 'type: summary', `created: ${day}`, 'sources: []', 'tags: [wiki, leet/기출기록]', `날짜: "${day}"`, `푼때: "${t.toISOString()}"`, `다시: ${!!again}`, `초: ${sec}`, `맞음: ${ok}`, `문항: ${Q.length}`, ...(Object.values(odd).some((x) => x) ? [`이상한문항: "${Object.keys(odd).filter((k) => odd[k]).join(', ')}"`] : []), ...(Object.keys(MP).length ? [`지도: "${Object.values(MP).join(', ')}"`] : []), ...(Object.keys(RU).length ? [`버린까닭: "${Object.values(RU).filter((u) => u.hit).length}/${Object.keys(RU).length}"`] : []), '결과:', ...res.map((x) => `  - "${x}"`), '---', '', `# ${nm}`, '', ...Q.map((q) => `- ${q.id.slice(1).replace('_', ' ').replace('#', ' 묶음 ')}번: ${A[q.id] ? NUM[A[q.id] - 1] : '못 풂'} / 정답 ${NUM[q.ans - 1]}${M[q.id] ? ' / ' + M[q.id] : ''}`), ''].join('\n'); if (file) await this.app.vault.modify(file, body); else file = await this.app.vault.create(`${dir}/${nm}.md`, body); return true;
          };
          if (note) await this.save(note, { 초: sec, 완료: true, 푼날: today(), 맞은문항: `${ok}/${Q.length}` }, { '걸린 시간': mmss(sec), '다시 읽고 확인한 것': `다섯 선지 ${ok}/${Q.length}` });
          if (!full) { await write(); e.createDiv({ cls: 'lsb-dim', text: '기록은 이미 저장했습니다.' }); window.setTimeout(() => { const h = e.querySelector('.lsb-verdict'); if (h && run === this.run) h.scrollIntoView(); }, 50); } // 채점하면 곧바로 남긴다. 까닭을 고르면 끝낼 때 덧붙인다
          this.btn(e, full ? '저장하고 마치기' : '끝', async () => { if (!(await write())) return; if (full) new Notice('저장했습니다'); await new Promise((z) => window.setTimeout(z, 600)); await this.home(); }, 'mod-cta lsb-wide');
        }, 'mod-cta lsb-wide');
      }; if (!full) return begin(); this.btn(el, '시작', begin, 'mod-cta lsb-wide'); this.btn(el, '처음으로', () => this.home());
    }
    async drops(e, Q, A, U) { // 정답을 보기 전에, 끝까지 헷갈린 선지를 왜 버렸는지 정하게 한다
      const R = {}, wait = []; for (const q of Q) {
        const d = U[q.id], h = d.createDiv(); h.createDiv({ cls: 'lsb-label', text: '끝까지 헷갈린 선지는?' }); const c = h.createDiv('lsb-choice'), t = h.createDiv('lsb-choice'); let ok = false; const st = { q, ok: () => ok, h }; wait.push(st);
        const pick = (w, b) => { w.querySelectorAll('button').forEach((x) => x.removeClass('lsb-on')); b.addClass('lsb-on'); };
        [0, 1, 2, 3, 4, 5].filter((j) => j === 0 || j !== A[q.id]).forEach((j) => { const b = c.createEl('button', { text: j ? NUM[j - 1] : '헷갈린 것 없음' }); b.addEventListener('click', () => { pick(c, b); t.empty(); if (!j) { ok = true; delete R[q.id]; return; } ok = false; delete R[q.id]; t.createDiv({ cls: 'lsb-dim', text: '왜 버렸나' }); DROP.forEach((k) => { const x = t.createEl('button', { text: k === '맞음' ? '지문과 맞는 진술' : `${k}: ${TRAPS[k]}` }); x.addEventListener('click', () => { pick(t, x); R[q.id] = { o: j, t: k }; ok = true; }); }); }); });
      }
      new Notice('정답을 보기 전에 문항마다 끝까지 헷갈린 선지와 버린 까닭을 고르세요.', 6000); const f = e.querySelector('.lsb-opts'); if (f) f.scrollIntoView({ block: 'center' });
      await new Promise((z) => { const b = this.btn(e, '정답 보기', () => { const m = wait.filter((x) => !x.ok()); if (m.length) { new Notice(`아직 고르지 않은 문항이 ${m.length}개입니다`); return; } b.remove(); wait.forEach((x) => x.h.remove()); z(); }, 'mod-cta lsb-wide'); }); return R;
    }
    async read(paras, path, title, cb, limit) { // 시작을 누르기 전에는 글을 보이지 않는다
      const el = this.clear(); el.createEl('h3', { text: title }); el.createDiv({ text: `공백 빼고 ${sq(paras.join('')).toLocaleString()}자입니다. 시작을 누르면 글이 나오고 시계가 갑니다.` });
      this.btn(el, '시작', async () => {
        const e = this.clear(), run = this.run; let mark = null; const box = createDiv('lsb-text');
        for (const [i, p] of paras.entries()) { const d = box.createDiv('lsb-para'); await this.md(d, p, path); d.addEventListener('click', () => { if (!c || !c.bar.hasClass('lsb-over') || mark) return; mark = i + 1; d.addClass('lsb-mark'); new Notice(`${mark}번째 문단으로 적었습니다. 이어서 끝까지 읽으세요.`); }); }
        if (run !== this.run) return; const c = this.clock(e, limit, () => new Notice('4분 30초입니다. 지금 읽는 문단을 한 번 누르세요.', 6000)); e.appendChild(box);
        this.btn(e, '다 읽음', async () => { c.stop(); await cb(c.sec(), mark); }, 'mod-cta lsb-wide');
      }, 'mod-cta lsb-wide'); this.btn(el, '처음으로', () => this.home());
    }
    async save(f, fm, rec) { await this.app.vault.process(f, (t) => record(t, rec)); await this.app.fileManager.processFrontMatter(f, (m) => Object.assign(m, fm)); }

    async passage(f) {
      const P = parsePassage(await this.app.vault.read(f)); if (!P) { new Notice('지문이 없는 노트입니다. 노트를 엽니다.'); return this.app.workspace.getLeaf('tab').openFile(f); }
      if (!this.full()) { const d = (nfc(f.basename).match(/\d{4}-\d\d-\d\d/) || [''])[0], x = d && ((await this.exams()) || { made: [] }).made.find((y) => y.day === d); return x ? this.exam([x], false, f) : this.easy(f, P); } // 기출 형식 문항이 통과한 날은 O·X 대신 그것을 푼다
      await this.read(P.paras, f.path, this.fm(f)['제목'] || nfc(f.basename), async (sec, mark) => {
        const G = P.quiz && P.answer ? await this.shape(f, P, sec) : null; if (P.quiz && P.answer && !G) return;
        const el = this.clear(); el.createEl('h3', { text: G ? '세부 떠올리기' : `${mmss(sec)}에 읽었습니다` }); el.createDiv({ text: '글을 보지 않고 떠올려 적습니다. 비워 두어도 됩니다.' }); const I = {}; if (G) I['문단 키워드'] = { value: G.text };
        for (const [k, h] of [['문단 키워드', `문단 ${P.paras.length}개를 한 단어씩`], ['주체', '누가 무엇을 주장하나'], ['인과', '무엇이 무엇을 부르나'], ['예외·단서', '다만, 그러나, 한하여'], ['10초 예측', '문제로 나올 곳']]) { if (I[k]) continue; el.createDiv({ cls: 'lsb-label', text: k }); I[k] = el.createEl('textarea', { attr: { rows: 2, placeholder: h } }); }
        this.btn(el, '저장하고 확인하기', async () => {
          const R = { '걸린 시간': mmss(sec), '4분 30초에 멈춘 곳': mark ? mark + '번째 문단' : sec <= LIMIT ? '그 전에 다 읽음' : '' }; for (const k in I) R[k] = I[k].value.trim(); await this.save(f, { 초: sec, 완료: true, 푼날: today(), ...(G ? G.fm : {}) }, R);
          if (P.quiz && P.answer) { this.lastG = G.fm; this.app.saveLocalStorage('lsb-stage', null); return this.check(f, P, I); }
          const e = this.clear(); e.createEl('h3', { text: '맞춰 보기' }); await this.md(e.createDiv('lsb-box'), P.tip, f.path); const d = e.createEl('details'); d.createEl('summary', { text: '글 다시 보기' }); await this.md(d.createDiv('lsb-text'), P.paras.join('\n\n'), f.path); this.btn(e, '처음으로', () => this.home(), 'mod-cta lsb-wide');
        }, 'mod-cta lsb-wide');
      }, LIMIT);
    }
    async easy(f, P) { // 간단히: 시험처럼 지문을 보면서 바로 풀고 채점하면 끝난다
      const e = this.clear(), run = this.run, box = createDiv(), U = P.quiz ? P.quiz.units : [], lim = LIMIT + U.length * 20; box.createEl('h3', { text: this.fm(f)['제목'] || nfc(f.basename) }); const tx = box.createDiv('lsb-text'); for (const p of P.paras) await this.md(tx.createDiv('lsb-para'), p, f.path);
      if (U.length) box.createDiv({ cls: 'lsb-label', text: '지문과 맞으면 O, 아니면 X' }); const J = U.length ? await this.judge(box, U, ['O', 'X'], f.path) : null; if (run !== this.run) return; const c = this.clock(e, lim, () => new Notice('정한 시간이 지났습니다. 이어서 풀어도 됩니다.', 6000)); c.bar.createSpan({ cls: 'lsb-dim', text: `${mmss(lim)} 안에` }); e.appendChild(box);
      const b = this.btn(e, J ? '채점' : '다 읽음', async () => {
        if (J && !J.all()) { new Notice('아직 고르지 않은 진술이 있습니다'); return; } c.stop(); const sec = c.sec(), fm = { 초: sec, 완료: true, 푼날: today() }, rec = { '걸린 시간': mmss(sec) }; b.remove();
        if (J) { const K = P.quiz.key, ok = await J.grade(K), W = U.filter((u) => J.A[u.k] !== K[u.k].v); fm['맞은진술'] = ok; fm['틀린갈래'] = [...new Set(W.map((u) => (K[u.k].why.match(/^(\S+), /) || [0, ''])[1]))].filter(Boolean); rec['다시 읽고 확인한 것'] = `진술 ${ok}/${U.length}${W.length ? ', 틀린 것 ' + W.map((u) => u.k + '번').join(' ') : ''}`; e.createEl('h3', { text: `${U.length}개 중 ${ok}개 맞음, ${mmss(sec)}` }); } else e.createEl('h3', { text: `${mmss(sec)}에 읽었습니다` });
        await this.save(f, fm, rec); e.createDiv({ cls: 'lsb-dim', text: '기록은 이미 저장했습니다.' }); if (P.tip) { const d = e.createEl('details', { cls: 'lsb-box' }); d.createEl('summary', { text: '이 글에서 붙들 것' }); await this.md(d.createDiv(), P.tip, f.path); } this.btn(e, '끝', () => this.home(), 'mod-cta lsb-wide');
      }, 'mod-cta lsb-wide');
    }
    // 읽자마자 글의 뼈대부터 떠올린다. 잘되면 도움을 하나씩 뺀다: 1 문단 칸이 있음, 2 빈 칸 하나, 3 적지 않고 머릿속으로만
    stage() { const k = Number(this.app.loadLocalStorage('lsb-stage')); return SHAPE[k] ? k : nextStage([...this.files('일별'), ...this.files('소재별')].map((f) => this.fm(f)).filter((m) => m['완료'] && m['구조단계'] && typeof m['구조통과'] === 'boolean').sort((a, b) => String(a['푼때'] || '').localeCompare(String(b['푼때'] || '')))); }
    shape(f, P, sec) {
      return new Promise((done) => {
        const st = this.stage(), n = P.paras.length, lim = SHAPE[st], el = this.clear(), run = this.run, t0 = Date.now(); el.createEl('h3', { text: `뼈대 떠올리기 (${st}단계)` }); el.createDiv({ cls: 'lsb-dim', text: `${mmss(sec)}에 읽었습니다. ` + (st === 1 ? '이 글이 답하려는 물음과 문단마다 한마디를 1분 안에 적습니다.' : st === 2 ? '문단 수를 알려 주지 않습니다. 물음과 흐름을 45초 안에 한 줄에 하나씩 적습니다.' : '적지 않습니다. 물음부터 마지막 문단까지 30초 안에 머릿속으로 훑습니다.') });
        const clock = el.createDiv({ cls: 'lsb-clock', text: mmss(lim) }), id = window.setInterval(() => { if (run !== this.run) return window.clearInterval(id); const l = lim - Math.round((Date.now() - t0) / 1000); clock.setText(l >= 0 ? mmss(l) : '+' + mmss(-l)); clock.toggleClass('lsb-over', l < 0); }, 500); this.registerInterval(id); const F = [];
        if (st === 1) { F.push(el.createEl('input', { cls: 'lsb-line', attr: { type: 'text', placeholder: '이 글이 답하려는 물음' } })); for (let i = 1; i <= n; i++) F.push(el.createEl('input', { cls: 'lsb-line', attr: { type: 'text', placeholder: `${i}문단 한마디` } })); } else if (st === 2) F.push(el.createEl('textarea', { attr: { rows: 9, placeholder: '물음\n첫 문단\n…' } }));
        this.btn(el, '다 떠올렸다', () => {
          window.clearInterval(id); const s = Math.round((Date.now() - t0) / 1000), v = F.map((x) => x.value.trim()), text = st === 1 ? `물음: ${v[0] || '-'} / ` + v.slice(1).map((x, i) => `${i + 1} ${x || '-'}`).join(' / ') : st === 2 ? v[0].split(/\n+/).join(' / ') : '머릿속으로만 떠올림', K = {}; for (const x of P.answer['구조'] || []) { const m = x.match(/^(\d+)문단 (\S+) \((\d+)문단을 받음\)$/); if (m) K[m[1]] = { r: m[2], from: m[3] }; } const Q = Object.keys(K), fm = { 구조단계: st, 구조초: s, 푼때: new Date().toISOString() }; if (!Q.length) return done({ text, fm });
          const e = this.clear(), A = {}; e.createEl('h3', { text: '문단 잇기' }); e.createDiv({ cls: 'lsb-dim', text: '적힌 번호의 문단이 앞 문단을 받아 무슨 일을 했는지 고릅니다. 기억이 안 나면 모름을 고릅니다.' }); if (st < 3) e.createDiv({ cls: 'lsb-box', text }); const row = {};
          for (const q of Q) { const d = e.createDiv('lsb-unit'); d.createDiv({ text: `${q}문단은 ${K[q].from}문단에 대해` }); const c = d.createDiv('lsb-choice'); row[q] = d; for (const l of [...ROLES, '모름']) { const b = c.createEl('button', { text: l }); b.addEventListener('click', () => { if (A.locked) return; A[q] = l; c.querySelectorAll('button').forEach((x) => x.removeClass('lsb-on')); b.addClass('lsb-on'); }); } }
          const g = this.btn(e, '잇기 채점', () => { if (Q.some((q) => !A[q])) { new Notice('아직 고르지 않은 문단이 있습니다'); return; } A.locked = true; g.remove(); let ok = 0; for (const q of Q) { const y = A[q] === K[q].r; ok += y; row[q].createDiv({ cls: y ? 'lsb-ok' : 'lsb-no', text: y ? '맞음' : `답 ${K[q].r}` }); } e.createEl('h3', { text: `이음 ${Q.length}개 중 ${ok}개 맞음, 떠올리는 데 ${mmss(s)}` }); this.btn(e, '세부 떠올리기', () => done({ text, fm: { ...fm, 이음: `${ok}/${Q.length}` } }), 'mod-cta lsb-wide'); }, 'mod-cta lsb-wide');
        }, 'mod-cta lsb-wide');
      });
    }
    pick(el) { // 단계는 저절로 오르내리지만 직접 골라도 된다. 고른 단계에서 다시 이어 간다
      const b = el.createDiv('lsb-box'), st = this.stage(); b.createEl('h3', { text: '뼈대 떠올리기 단계' }); const c = b.createDiv('lsb-choice'); for (const [k, t] of [[1, '1 문단 칸 60초'], [2, '2 빈 칸 45초'], [3, '3 머릿속 30초']]) { const x = c.createEl('button', { text: t }); x.toggleClass('lsb-on', k === st); x.addEventListener('click', () => { this.app.saveLocalStorage('lsb-stage', String(k)); c.querySelectorAll('button').forEach((y) => y.removeClass('lsb-on')); x.addClass('lsb-on'); }); }
    }
    // 하루 지난 글의 뼈대를 다시 떠올린다
    again(el) {
      const d = today(), L = [...this.files('일별'), ...this.files('소재별')].map((f) => ({ f, m: this.fm(f) })).filter((x) => x.m['구조단계'] && x.m['푼날'] && String(x.m['푼날']) < d && !x.m['다음날구조'] && dayGap(String(x.m['푼날']), d) <= 4).sort((a, b) => String(b.m['푼때']).localeCompare(String(a.m['푼때']))); if (!L.length) return; const { f, m } = L[0];
      const b = el.createDiv('lsb-box'); b.createEl('h3', { text: '지난 글 뼈대 다시 떠올리기 (1분)' }); b.createDiv({ text: m['제목'] || nfc(f.basename) });
      this.btn(b, '떠올리기', async () => {
        const P = parsePassage(await this.app.vault.read(f)), e = this.clear(); if (!P || !P.answer) return; const tp = (P.quiz.units[0] || {}).s; e.createEl('h3', { text: m['제목'] || nfc(f.basename) }); e.createDiv({ cls: 'lsb-dim', text: '어떤 글인지만 알리는 실마리' }); e.createDiv({ cls: 'lsb-box', text: P.answer['문단'][0].replace(/^1문단 \*\*|\*\*.*$/g, '') || tp }); e.createDiv({ text: '물음과 문단 흐름을 1분 안에 떠올려 적습니다.' }); const x = e.createEl('textarea', { attr: { rows: 8 } });
        const g = this.btn(e, '답 보기', async () => { g.remove(); x.disabled = true; const M = new Set(); e.createDiv({ cls: 'lsb-label', text: '떠올리지 못한 문단을 누릅니다' }); for (const [i, t] of P.answer['문단'].entries()) { const u = e.createDiv('lsb-unit'); await this.md(u, t, f.path); const z = u.createEl('button', { text: '못 떠올림' }); z.addEventListener('click', () => { M.has(i) ? M.delete(i) : M.add(i); z.toggleClass('lsb-on', M.has(i)); }); } this.btn(e, '저장', async () => { const n = P.paras.length; await this.save(f, { 다음날구조: `${n - M.size}/${n}` }, {}); await this.home(); }, 'mod-cta lsb-wide'); }, 'mod-cta lsb-wide');
      });
    }
    // 적은 것 확인: 글을 덮은 채 O, X를 풀고, 답과 나란히 놓고 놓친 까닭을 고른다
    async check(f, P, I) {
      for (const k in I) I[k] = typeof I[k] === 'string' ? I[k] : I[k].value.trim(); const el = this.clear(), run = this.run; el.createEl('h3', { text: '1. 글을 덮고 판정' }); el.createDiv({ cls: 'lsb-dim', text: '기억으로만 고릅니다. 모르면 모름을 고릅니다. O나 X를 고르면 근거가 몇 문단쯤에 있었는지도 고릅니다. 한 문단 차이까지는 맞은 것으로 봅니다.' });
      const J = await this.judge(el, P.quiz.units, ['O', 'X', '모름'], f.path, P.paras.length); if (run !== this.run) return;
      const b = this.btn(el, '채점', async () => {
        if (!J.all()) { new Notice('아직 고르지 않은 진술이 있습니다'); return; } if (P.quiz.units.some((u) => J.A[u.k] !== '모름' && !J.W[u.k])) { new Notice('몇 문단쯤인지 고르지 않은 진술이 있습니다'); return; }
        b.remove(); const hit = await J.grade(P.quiz.key), sure = (u) => solid(J.A[u.k], J.W[u.k], P.quiz.key[u.k]), W = P.quiz.units.filter((u) => !sure(u)), ok = P.quiz.units.length - W.length, kd = (u) => (P.quiz.key[u.k].why.match(/^(\S+), /) || [0, ''])[1];
        await this.save(f, { 맞은진술: ok, 판정만맞음: hit - ok, 틀린갈래: [...new Set(W.map(kd))].filter(Boolean) }, {}); el.createEl('h3', { text: `${P.quiz.units.length}개 중 ${ok}개 확실히 맞음` }); if (hit > ok) el.createDiv({ text: `판정은 맞았지만 근거 자리가 다른 것 ${hit - ok}개는 찍은 것으로 보고 뺐습니다.` }); el.createDiv({ text: ok >= 5 ? '제대로 읽었습니다.' : ok === 4 ? '틀린 진술의 문단만 다시 읽으세요.' : '시간을 재지 말고 처음부터 다시 읽으세요.' }); this.btn(el, '적은 것 확인하기', () => this.compare(f, P, I, ok, W.map((u) => `${u.k}번(${kd(u)})`)), 'mod-cta lsb-wide');
      }, 'mod-cta lsb-wide');
    }
    async compare(f, P, I, ok, wrong) {
      const el = this.clear(), M = {}, S = { 문단: '문단 키워드', 주체: '주체', 인과: '인과', 예외: '예외·단서' }; el.createEl('h3', { text: '2. 적은 것과 답 견주기' }); el.createDiv({ cls: 'lsb-dim', text: '뜻이 같으면 적은 것입니다. 낱말이 달라도 됩니다. 문단은 놓친 것만 누르고, 나머지는 줄마다 고릅니다.' });
      for (const g in S) {
        const d = el.createDiv('lsb-box'); d.createEl('h4', { text: S[g] }); d.createDiv({ cls: 'lsb-label', text: '내가 적은 것' }); d.createDiv({ text: I[S[g]] || '(비워 둠)' }); d.createDiv({ cls: 'lsb-label', text: '답' }); if (g === '문단') { const x = P.tip.match(/^\*\*이 글이 따라가는 물음\*\*.*$/m); if (x) await this.md(d.createDiv(), x[0], f.path); }
        for (const [i, t] of (P.answer[g] || []).entries()) { const u = d.createDiv('lsb-unit'), id = g + (i + 1); await this.md(u, t, f.path); const c = u.createDiv('lsb-choice'); for (const l of g === '문단' ? ['못 봄', '잘못 이음'] : ['적었다', '못 봄', '잘못 이음']) { const b = c.createEl('button', { text: l }); b.addEventListener('click', () => { const off = M[id] === l; c.querySelectorAll('button').forEach((x) => x.removeClass('lsb-on')); if (off) delete M[id]; else { M[id] = l; b.addClass('lsb-on'); } }); } if (g !== '문단') M['!' + id] = 1; }
      }
      const d = el.createEl('details', { cls: 'lsb-box' }); d.createEl('summary', { text: '글 다시 보기 (문단 번호)' }); await this.md(d.createDiv('lsb-text'), P.paras.map((x, i) => `**${i + 1}문단** ${x}`).join('\n\n'), f.path); const h = el.createEl('details', { cls: 'lsb-box' }); h.createEl('summary', { text: '붙들기 어려운 관계와 스스로 내릴 판단' }); await this.md(h.createDiv(), P.tip, f.path);
      this.btn(el, '저장하고 마치기', async () => {
        const no = Object.keys(M).filter((k) => k[0] === '!' && !M[k.slice(1)]); if (no.length) { new Notice(`아직 고르지 않은 줄이 ${no.length}개 있습니다`); return; } const X = Object.keys(M).filter((k) => k[0] !== '!' && M[k] !== '적었다');
        await this.save(f, { 놓친것: X.map((k) => `${k.replace(/\d+$/, '')} ${M[k]}`), 구조통과: passed(this.lastG, X.filter((k) => k.startsWith('문단')).length, ok) }, { '다시 읽고 확인한 것': `진술 ${ok}/${P.quiz.units.length}${wrong.length ? ', 틀린 것 ' + wrong.join(' ') : ''}${X.length ? ' / ' + X.map((k) => `${k} ${M[k]}`).join(', ') : ' / 빠뜨린 것 없음'}` }); new Notice('저장했습니다'); await this.home();
      }, 'mod-cta lsb-wide');
    }
    weak(el) { // 최근 열 편에서 자주 놓친 것
      const L = [...this.files('일별'), ...this.files('소재별')].map((f) => ({ m: this.fm(f), t: f.stat.mtime })).filter((x) => x.m['완료'] && typeof x.m['맞은진술'] === 'number').sort((a, b) => b.t - a.t).slice(0, 10).map((x) => x.m); if (L.length < 3) return;
      const t = weakness(L), b = el.createDiv('lsb-box'); b.createEl('h3', { text: `최근 ${L.length}편에서 볼 것` }); t.forEach((x) => b.createDiv({ text: x }));
    }
    async judge(el, units, labels, path, paras) { // 진술마다 단추. 다 고르면 답을 돌려준다
      const A = {}, R = {}, W = {}; for (const u of units) { const d = el.createDiv('lsb-unit'); await this.md(d, `**${u.k}.** ${u.s}`, path); const g = d.createDiv('lsb-choice'); R[u.k] = d; for (const l of labels) { const b = g.createEl('button', { text: l }); b.addEventListener('click', () => { if (A.locked) return; A[u.k] = l; g.querySelectorAll('button').forEach((x) => x.removeClass('lsb-on')); b.addClass('lsb-on'); if (w) w.toggle(l !== '모름'); }); }
        const w = paras ? d.createDiv('lsb-choice') : null; if (w) { w.createSpan({ cls: 'lsb-dim', text: '몇 문단쯤? ' }); w.toggle(false); for (let i = 1; i <= paras; i++) { const b = w.createEl('button', { text: String(i) }); b.addEventListener('click', () => { if (A.locked) return; W[u.k] = i; w.querySelectorAll('button').forEach((x) => x.removeClass('lsb-on')); b.addClass('lsb-on'); }); } } }
      return { A, W, all: () => units.every((u) => A[u.k]), grade: async (key) => { A.locked = true; let ok = 0; for (const u of units) { const good = A[u.k] === key[u.k].v; ok += good; R[u.k].addClass(good ? 'lsb-good' : 'lsb-bad'); await this.md(R[u.k].createDiv('lsb-why'), `**${good ? '맞음' : '틀림'}. 답 ${key[u.k].v}** ${key[u.k].why}`, path); } return ok; } };
    }
    async reason(f) {
      const Q = parseReason(await this.app.vault.read(f)), W = [], MP = {}, day0 = (nfc(f.basename).match(/\d{4}-\d\d-\d\d/) || [''])[0]; let ok = 0, all = 0, sum = 0;
      const step = async (i) => {
        if (i >= Q.length) {
          const el = this.clear(); el.createEl('h3', { text: `진술 ${all}개 중 ${ok}개 맞음, ${mmss(sum)}` }); el.createDiv({ text: W.length ? '틀린 것: ' + W.join(', ') : '모두 맞았습니다.' }); const full = this.full(), fin = { 맞은판정: ok, 초: sum, 완료: true, 푼날: today() }; if (!full) { await this.save(f, { ...fin, ...(Object.keys(MP).length ? { 지도: Object.values(MP).join(', ') } : {}) }, { '틀린 진술과 놓친 조건': W.length ? W.join(', ') : '모두 맞음' }); el.createDiv({ cls: 'lsb-dim', text: '기록은 이미 저장했습니다.' }); this.btn(el, '끝', () => this.home(), 'mod-cta lsb-wide'); return; } el.createDiv({ cls: 'lsb-label', text: '놓친 조건' }); const t = el.createEl('textarea', { attr: { rows: 3 } });
          this.btn(el, '저장', async () => { await this.save(f, { 맞은판정: ok, 초: sum, 완료: true, ...(Object.keys(MP).length ? { 지도: Object.values(MP).join(', ') } : {}) }, { '틀린 진술과 놓친 조건': [W.length ? W.join(', ') : '모두 맞음', t.value.trim()].filter(Boolean).join(' / ') }); new Notice('저장했습니다'); await this.home(); }, 'mod-cta lsb-wide'); return;
        }
        const q = Q[i], el = this.clear(), run = this.run, c = this.clock(el, 180); c.bar.createSpan({ text: `${i + 1} / ${Q.length}번째 문항` }); await this.md(el.createDiv('lsb-text'), q.body, f.path); const J = await this.judge(el, q.units, ['O', 'X', '모름'], f.path); if (run !== this.run) return;
        const b = this.btn(el, '판정 끝', async () => {
          if (!J.all()) { new Notice('아직 고르지 않은 진술이 있습니다'); return; } c.stop(); sum += c.sec(); b.remove(); const g = await J.grade(q.key); ok += g; all += q.units.length; q.units.forEach((u) => { if (J.A[u.k] !== q.key[u.k].v) W.push(`${q.no}번 ${u.k}`); }); await this.md(el.createDiv('lsb-dim'), q.src || '', f.path);
          const part = async (title, text, units, labels, key, open) => {
            const d = el.createEl('details', { cls: 'lsb-box' }); d.open = open; d.createEl('summary', { text: title }); await this.md(d.createDiv('lsb-text'), text, f.path); const K = await this.judge(d, units, labels, f.path); const x = this.btn(d, '맞춰 보기', async () => { if (!K.all()) { new Notice('아직 고르지 않은 진술이 있습니다'); return; } x.remove(); await K.grade(key); });
          };
          await this.argmap(el, `${day0}#${q.no}`, (x) => { MP[q.no] = x.replace(/^\S+ /, `${q.no}번 `); });
          if (q.ex) await part(q.ex.title, q.ex.text, q.ex.units, q.ex.title.startsWith('새 증거') ? ['강화한다', '약화한다', '강화하지도 약화하지도 않는다'] : ['받아들인다', '거부한다', '글만으로는 정해지지 않는다'], q.ex.key, this.full());
          if (q.mut) await part('조건을 바꿔 다시 판정한다' + (q.ex ? ' (시간이 남으면)' : ''), q.mut.text, q.units, ['O', 'X'], q.mut.key, this.full() && !q.ex);
          this.btn(el, i + 1 < Q.length ? '다음 문항' : '마치기', () => step(i + 1), 'mod-cta lsb-wide');
        }, 'mod-cta lsb-wide');
      };
      await step(0);
    }
    async trial(T, no, day) {
      const S = T.sessions[no], R = [];
      const one = async (i) => {
        if (i >= 2) {
          const el = this.clear(); el.createEl('h3', { text: `${no + 1}회 결과` }); const seen = [];
          for (const [j, x] of S.texts.entries()) { const r = R[j], b = el.createDiv('lsb-box'); b.createEl('h4', { text: `글 ${'가나'[j]}: ${x.kind} (${x.src})` }); b.createDiv({ text: `읽기 ${mmss(r.sec)}, 진술 ${x.items.length}개 중 ${r.ok}개 맞음, 풀이 ${mmss(r.qsec)}` }); const l = b.createEl('label'); seen[j] = l.createEl('input', { type: 'checkbox' }); l.appendText(' 전에 읽은 적이 있는 글이다'); const d = b.createEl('details'); d.createEl('summary', { text: '진술과 답 보기' }); for (const [k, it] of x.items.entries()) d.createDiv({ cls: r.A[k + 1] === (it.v ? 'O' : 'X') ? 'lsb-good' : 'lsb-bad', text: `${k + 1}. ${it.s} → 답 ${it.v ? 'O' : 'X'}, 내 답 ${r.A[k + 1]}. ${it.why}` }); }
          this.btn(el, '저장', async () => {
            const a = this.app.vault.adapter, L = S.texts.map((x, j) => `| ${day} | ${no + 1} | ${x.kind} | ${x.src.replace(/\|/g, ' ')} | ${x.n} | ${R[j].sec} | ${R[j].ok} | ${x.items.length} | ${R[j].qsec} | ${seen[j].checked ? '예' : '아니요'} |`).join('\n') + '\n', old = await this.readLog();
            if (parseLog(old).some((x) => x.no === no + 1)) throw new Error('이 회는 이미 기록되어 있습니다'); await a.write(LOG, old.replace(/\n*$/, '\n') + L); new Notice('저장했습니다'); await this.home();
          }, 'mod-cta lsb-wide'); return;
        }
        const x = S.texts[i], esc = (t) => t.replace(/([*_<>\[\]~`#|$\\])/g, '\\$1');
        await this.read(x.psg.split('\n\n').map((p) => esc(p).replace(/^(\d+)\./, '$1\\.')), '', `${no + 1}회, 글 ${'가나'[i]}`, async (sec) => {
          const el = this.clear(), c = this.clock(el, 180); el.createDiv({ text: '글을 보지 않고 판정합니다. 모르면 모름을 고릅니다.' }); const J = await this.judge(el, x.items.map((it, k) => ({ k: String(k + 1), s: esc(it.s) })), ['O', 'X', '모름'], '');
          this.btn(el, i ? '마치기' : '다음 글', async () => { if (!J.all()) { new Notice('아직 고르지 않은 진술이 있습니다'); return; } c.stop(); R[i] = { sec, qsec: c.sec(), A: J.A, ok: x.items.filter((it, k) => J.A[k + 1] === (it.v ? 'O' : 'X')).length }; await one(i + 1); }, 'mod-cta lsb-wide');
        }, 0);
      };
      await one(0);
    }
  }
  // 기기 맞추기: 컴퓨터에서 켜 둔 플러그인을 보관함 안에 묶어 두면 동기화로 폰에 가고, 폰에서는 이 플러그인이 풀어 켠다
  const PACK = ROOT + '/시간 재기/플러그인', LIST = PACK + '/목록.json', SELF = 'leet-sandbag', SKIP = ['remotely-save', 'auto-note-mover'], NAMES = ['manifest.json', 'main.js', 'styles.css', 'data.json'];
  const sha = async (t) => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(t)))].map((x) => x.toString(16).padStart(2, '0')).join('').slice(0, 24);
  const secret = (t) => /"[^"]*(key|token|secret|password|credential)[^"]*"\s*:\s*"[^"]{12,}"/i.test(t);
  async function pack(app) { // 컴퓨터: 바뀐 것만 다시 묶는다
    const a = app.vault.adapter, dir = app.vault.configDir + '/plugins/', old = (await a.exists(LIST)) ? JSON.parse(await a.read(LIST)) : {}, L = {}; let n = 0;
    for (const id of [...app.plugins.enabledPlugins].sort()) {
      const m = app.plugins.manifests[id]; if (!m || m.isDesktopOnly || SKIP.includes(id)) continue; const T = {};
      for (const f of NAMES) { const p = dir + id + '/' + f; if (!(await a.exists(p))) continue; const t = await a.read(p); if (f === 'data.json' && (id === SELF || secret(t))) continue; T[f] = t; }
      if (!T['main.js'] || !T['manifest.json']) continue; const H = {}; for (const f in T) H[f] = await sha(T[f]); const ver = JSON.parse(T['manifest.json']).version; L[id] = { version: ver, files: H };
      const o = old[id] && old[id].files; if (o && old[id].version === ver && NAMES.every((f) => f === 'data.json' ? !!o[f] === !!H[f] : o[f] === H[f])) { L[id] = old[id]; continue; } // 설정만 바뀐 것은 다시 보내지 않는다
      if (!(await a.exists(PACK + '/' + id))) await a.mkdir(PACK + '/' + id); for (const f in T) await a.write(PACK + '/' + id + '/' + f, T[f]); n++;
    }
    const t = JSON.stringify(L, null, 1); if (t !== JSON.stringify(old, null, 1)) await a.write(LIST, t); return n;
  }
  const older = (x, y) => { const p = (v) => String(v).split('.').map((e) => parseInt(e) || 0), a = p(x), b = p(y); for (let i = 0; i < 4; i++) if ((a[i] || 0) !== (b[i] || 0)) return (a[i] || 0) < (b[i] || 0); return false; };
  async function unpack(app) { // 폰: 다 내려온 것만 푼다. 이미 있는 설정과 학습 기록은 덮지 않는다
    const a = app.vault.adapter, dir = app.vault.configDir + '/plugins/', out = { done: [], wait: [], self: false }; if (!(await a.exists(LIST))) return out; const L = JSON.parse(await a.read(LIST));
    for (const id of Object.keys(L).sort((x) => (x === SELF ? 1 : -1))) {
      const d = dir + id + '/', now = (await a.exists(d + 'main.js')) ? await sha(await a.read(d + 'main.js')) : '', cur = app.plugins.manifests[id], same = now === L[id].files['main.js']; if (same && app.plugins.enabledPlugins.has(id)) continue; if (cur && !same && older(L[id].version, cur.version)) continue;
      const T = {}; let ok = true; for (const f in L[id].files) { const p = PACK + '/' + id + '/' + f; const t = (await a.exists(p)) ? await a.read(p) : ''; if ((await sha(t)) !== L[id].files[f] && f !== 'data.json') ok = false; T[f] = t; } if (!ok) { out.wait.push(id); continue; }
      if (!(await a.exists(d))) await a.mkdir(d.slice(0, -1)); for (const f in T) { if (f === 'data.json' && (!T[f] || (await a.exists(d + f)))) continue; await a.write(d + f, T[f]); }
      if (id === SELF) { out.self = true; continue; }
      if (app.plugins.plugins[id]) await app.plugins.disablePlugin(id); await app.plugins.loadManifests(); await app.plugins.enablePluginAndSave(id); (app.plugins.plugins[id] ? out.done : out.wait).push(id);
    }
    return out;
  }
  async function first(app) { // 앱을 켜면 GSAT 대신 LEET 첫 화면. 기기마다 한 번만 바꾸고, 뒤에 사용자가 되돌리면 건드리지 않는다
    const KEY = 'leet-sandbag-first', p = app.vault.configDir + '/plugins/homepage/data.json', a = app.vault.adapter; if (app.loadLocalStorage(KEY) || !(await a.exists(p))) return false;
    const D = JSON.parse(await a.read(p)); let n = 0; for (const h of Object.values(D.homepages || {})) for (const c of h.commands || []) if (c.id === 'gsat-sprint:open-gsat-sprint') { c.id = SELF + ':open'; n++; }
    if (n) { const on = !!app.plugins.plugins.homepage; if (on) await app.plugins.disablePlugin('homepage'); await a.write(p, JSON.stringify(D, null, 2)); if (on) await app.plugins.enablePlugin('homepage'); }
    app.saveLocalStorage(KEY, 1); return n > 0;
  }
  module.exports = class extends Plugin {
    async match(say) {
      if (this.busy) return; this.busy = true;
      try {
        if (await first(this.app)) new Notice('이제 앱을 켜면 LEET가 먼저 뜹니다', 6000);
        if (!Platform.isMobile) { const n = await pack(this.app); if (say) new Notice(n ? `플러그인 ${n}개를 새로 묶었습니다. 동기화되면 폰에 깔립니다.` : '이미 맞춰져 있습니다.'); return; }
        const v = this.app.workspace.getLeavesOfType(VT)[0]; if (v && v.view.tick) return; // 푸는 중에는 건드리지 않는다
        const r = await unpack(this.app); if (r.done.length) new Notice('컴퓨터와 맞췄습니다: ' + r.done.join(', '), 8000); else if (say) new Notice(r.wait.length ? '아직 덜 내려왔습니다. 동기화한 뒤 저절로 다시 합니다: ' + r.wait.join(', ') : '이미 맞춰져 있습니다.', 8000);
        if (r.self) { const pl = this.app.plugins; window.setTimeout(async () => { await pl.disablePlugin(SELF); await pl.loadManifests(); await pl.enablePlugin(SELF); new Notice('LEET 모래주머니를 새 판으로 바꿨습니다'); }, 500); }
      } catch (e) { console.error(e); if (say) new Notice('기기 맞추기 실패: ' + e.message, 8000); } finally { this.busy = false; }
    }
    async boot() { // 시작 화면 플러그인은 이 플러그인이 켜지기 전에 명령을 부르고 지나간다. 그 설정이 LEET를 가리키면 앱을 켤 때 한 번 직접 연다
      if (window.leetBooted) return; window.leetBooted = true;
      try { await first(this.app); const p = this.app.vault.configDir + '/plugins/homepage/data.json', a = this.app.vault.adapter; if (!(await a.exists(p))) return; const D = JSON.parse(await a.read(p)); if (!Object.values(D.homepages || {}).some((h) => h.openOnStartup && (h.commands || []).some((c) => c.id === SELF + ':open'))) return; await new Promise((z) => window.setTimeout(z, 600)); await this.open(); } catch (e) { console.error(e); }
    }
    async onload() {
      this.tools = { pack, unpack, parseLog, verdict };
      this.registerInterval(window.setInterval(() => this.nav(), 300));
      this.addCommand({ id: 'match', name: '기기 맞추기(플러그인)', callback: () => this.match(true) }); this.app.workspace.onLayoutReady(() => { this.boot(); this.registerInterval(window.setInterval(() => this.match(false), 300000)); window.setTimeout(() => this.match(false), 20000); });
      this.registerView(VT, (l) => new V(l, this)); this.addRibbonIcon('timer', 'LEET 모래주머니', () => this.open()); this.addCommand({ id: 'open', name: '열기', callback: () => this.open() });
      this.addCommand({ id: 'start-note', name: '지금 노트로 시작', checkCallback: (chk) => { const f = this.app.workspace.getActiveFile(), p = f && nfc(f.path), ok = f instanceof TFile && f.extension === 'md' && p.startsWith(nfc(ROOT + '/')) && /\/(일별|소재별|추리논증)\//.test(p); if (ok && !chk) this.open().then((v) => (p.includes('/추리논증/') ? v.reason(f) : v.passage(f))).catch((e) => new Notice(e.message)); return ok; } });
    }
    nav() { // 폰: 시계가 가는 동안에는 글을 가리는 아래 메뉴를 숨긴다
      const n = this.app.mobileNavbar; if (!Platform.isPhone || !n || !n.hide || !n.show) return; const v = this.app.workspace.getActiveViewOfType(V);
      if (v && v.tick) { this.navOff = true; if (n.isVisible) n.hide(); } else if (this.navOff) { n.show(); if (n.isVisible) this.navOff = false; }
    }
    onunload() { if (this.navOff) this.app.mobileNavbar.show(); }
    async open() { const w = this.app.workspace; let l = w.getLeavesOfType(VT)[0]; if (!l) { l = w.getLeaf('tab'); await l.setViewState({ type: VT, active: true }); } await w.revealLeaf(l); w.setActiveLeaf(l, { focus: true }); return l.view; }
  };
}
