/* 지금 장의 글을 상자·줄·토막으로 읽고(1920×1080 좌표), 그 글만 화면에서 지운다. check.js 가 브라우저 안에서 부른다.
   - 고칠 수 있는 파워포인트(export.py --pptx-edit): 글을 지운 그림 위에 같은 자리의 글상자
   - PDF: 그림 위에 보이지 않는 글(찾기·복사)
   돌려주는 꼴: [{x, y, w, h, align, lh, title, lines: [{x, y, w, h, runs: [{t, size, bold, color, gap, font}]}]}], 차트는 {chart: 값, x, y, w, h, colors …} */
exports.read = () => {
  const s = document.querySelector('.slide.on'), st = document.getElementById('stage').getBoundingClientRect(), K = st.width / 1920 || 1;
  const NB = String.fromCharCode(160), boxes = new Map(), r = document.createRange();
  const partOf = el => { const q = el.closest('[data-pt]') || el.querySelector('[data-pt]'); return q ? +q.dataset.pt : undefined; };      /* 등장 요소 번호(--pptx-live) */
  const css = el => getComputedStyle(el);
  /* 색: 그라디언트 글씨는 첫 색 */
  const hex = c => { const w = String(c).match(/^color\(srgb ([^)]+)\)/); if (w) { const v = w[1].split(/[ /]+/).map(Number); return { rgb: v.slice(0, 3).map(x => Math.round(x * 255)), a: v.length > 3 ? v[3] : 1 }; }      /* color-mix 로 섞은 색 */
    const m = String(c).match(/rgba?\(([^)]+)\)/); if (!m) return null; const v = m[1].split(/[ ,/]+/).map(Number); return { rgb: v.slice(0, 3).map(x => Math.round(x)), a: v.length > 3 ? v[3] : 1 }; };
  const upto = (el, stop, f) => { for (let n = el; n && n !== stop.parentElement; n = n.parentElement) { const v = f(n); if (v) return v; } return null; };
  const seen = el => { let o = 1; for (let n = el; n && n !== document.body; n = n.parentElement) { const c = css(n); if (c.display === 'none' || c.visibility === 'hidden') return 0; o *= +c.opacity; } return o; };
  /* 기울거나 세로로 쓴 글은 그림에 남긴다 */
  const tilted = t => { const m = t.match(/^matrix3d\(([^)]+)\)/), v = m && m[1].split(',').map(Number); return !!v && [1, 2, 4, 6, 8, 9].some(i => Math.abs(v[i]) > .01); };      /* 원근만 남고 똑바로 선 카드는 그대로 읽는다 */
  const odd = el => upto(el, s, n => { const c = css(n), m = c.transform.match(/^matrix\(([^)]+)\)/), v = m ? m[1].split(',').map(Number) : null;
    return c.writingMode !== 'horizontal-tb' || (v && (Math.abs(v[1]) > .01 || Math.abs(v[2]) > .01)) || (c.rotate !== 'none' && c.rotate !== '0deg') || tilted(c.transform); });
  const walk = document.createTreeWalker(s, NodeFilter.SHOW_TEXT);
  let tail = false;                                /* 바로 앞 글 토막이 띄어쓰기로 끝났는지 — '줄이고 <em>강조' */
  for (let n = walk.nextNode(); n; n = walk.nextNode()) {
    const el = n.parentElement, before = tail;
    tail = /\s$/.test(n.data);
    const orb = el.closest('.nd') && el.closest('text');      /* 관계도 동그라미 안의 글(SVG) */
    if (!n.data.trim() || (!orb && el.closest('svg')) || el.closest('canvas,.more,.mdot,.chartbox,.lottie,script,style,iframe') || odd(el)) continue;
    const op = seen(el); if (op < .06) continue;
    let block = orb || el.closest(':is(.L-cover, .L-ending) .ln') || el.closest('[data-a=lines],[data-a=chars]');
    if (!block) { block = el; while (/^inline$|^contents$/.test(css(block).display) && block.parentElement !== s) block = block.parentElement; }
    const c = css(el), clip = upto(el, s, x => { const q = css(x); return /text/.test(q.webkitBackgroundClip || q.backgroundClip) && q.backgroundImage !== 'none' ? q : null; });
    const fill = orb ? hex(c.fill) : hex(c.webkitTextFillColor), flat = hex(c.color);
    const tones = clip ? (clip.backgroundImage.match(/(?:rgba?|color)\([^)]+\)/g) || []).map(hex) : [], wash = tones.find(t => t.a >= .35) || tones[0];      /* 겹친 그라디언트면 처음 나오는 짙은 색 */
    let col = fill && fill.a > .05 ? fill : wash || flat;
    if (!col || col === wash && wash.a < .35) continue;      /* 뒤에 옅게 깔린 큰 숫자는 꾸밈이라 그림에 남긴다 */
    const zoom = orb ? orb.getScreenCTM().a / K : el.currentCSSZoom || 1;
    const look = { size: parseFloat(c.fontSize) * zoom, bold: +c.fontWeight >= 600, color: col.rgb, a: +(col.a * op).toFixed(2), gap: (parseFloat(c.letterSpacing) || 0) * zoom, font: c.fontFamily.split(',')[0].replace(/["']/g, '').trim() };
    /* 안쪽 그림자로 그은 강조 밑줄(grid·motion)은 글과 함께 늘고 줄게 진짜 밑줄로 */
    const mark = el.closest('.hl'), rule = mark && /inset/.test(css(mark).boxShadow) && hex((css(mark).boxShadow.match(/(?:rgba?|color)\([^)]+\)/) || [''])[0]);
    if (rule && rule.a > .05) { look.under = rule.rgb; mark.setAttribute('data-tmu', ''); }
    if (!boxes.has(block)) boxes.set(block, []);
    const words = boxes.get(block), re = /\S+/g;
    for (let m = re.exec(n.data); m; m = re.exec(n.data)) {
      /* 한 낱말이 줄 끝에서 갈라지면 글자마다 나눠 줄을 찾는다 */
      r.setStart(n, m.index); r.setEnd(n, m.index + m[0].length);
      const rs = Array.from(r.getClientRects()).filter(q => q.width > .3);
      if (!rs.length) continue;
      const gap = m.index > 0 ? /\s/.test(n.data[m.index - 1]) : before;
      const put = (t, q, sp) => words.push({ t: t.split(NB).join(' ').split('\u2060').join(''), l: (q.left - st.left) / K, r: (q.right - st.left) / K, y: (q.top - st.top) / K, h: q.height / K, sp, look });
      if (rs.length === 1) put(m[0], rs[0], gap);
      else {
        let cur = '', cr = null;
        for (let i = 0; i < m[0].length; i++) {
          r.setStart(n, m.index + i); r.setEnd(n, m.index + i + 1);
          const q = r.getClientRects()[0]; if (!q) { cur += m[0][i]; continue; }
          if (cr && q.top > cr.top + cr.height * .5) { put(cur, cr, gap); cur = ''; cr = null; }
          cur += m[0][i]; cr = cr ? { left: cr.left, right: q.right, top: cr.top, height: cr.height } : { left: q.left, right: q.right, top: q.top, height: q.height };
        }
        if (cr) put(cur, cr, gap && cr.left === rs[0].left);
      }
    }
    el.setAttribute('data-tm', ''); if (clip) upto(el, s, x => { if (/text/.test(css(x).webkitBackgroundClip || '')) x.setAttribute('data-tmc', ''); return null; });
  }
  const out = [];
  /* 표: 칸의 자리·바탕을 넘겨 파워포인트의 진짜 표로 다시 그린다. 칸 글은 아래 글 상자에 cell: [표, 줄, 칸] 으로 표시 */
  const cells = new Map(), bgOf = el => { const c = css(el), g = c.backgroundImage !== 'none' && hex(c.backgroundImage), v = g && g.rgb.length ? g : hex(c.backgroundColor); return v || { rgb: [255, 255, 255], a: 0 }; };
  const over = (a, b) => { const o = a.a + b.a * (1 - a.a); return o ? { rgb: a.rgb.map((v, i) => Math.round((v * a.a + b.rgb[i] * b.a * (1 - a.a)) / o)), a: +o.toFixed(3) } : { rgb: a.rgb, a: 0 }; };
  s.querySelectorAll('.tbl').forEach((el, no) => {
    const trs = [...el.querySelectorAll('.tr')], b = el.getBoundingClientRect(); if (!b.width || !seen(el) || !trs.length) return;
    const line = trs[1] ? css(trs[1]) : null, base = bgOf(el);
    out.push({ part: partOf(el), table: no, x: (b.left - st.left) / K, y: (b.top - st.top) / K, cols: [...trs[0].children].map(d => d.getBoundingClientRect().width / K), rows: trs.map(r => r.getBoundingClientRect().height / K),
      line: line ? over(hex(line.borderTopColor), over(base, bgOf(document.body).a ? bgOf(document.body) : hex(getComputedStyle(document.documentElement).backgroundColor) || base)).rgb : null,
      cells: trs.map((r, i) => [...r.children].map((d, j) => { cells.set(d, [no, i, j]); const c = css(d), ok = d.querySelector('.ok svg');
        return { fill: over(bgOf(d), base), align: /end|right/.test(c.justifyContent) ? 'right' : /start|left/.test(c.justifyContent) ? 'left' : 'center', l: parseFloat(c.paddingLeft), r: parseFloat(c.paddingRight), ok: ok ? hex(css(ok).stroke).rgb : null }; })) });
    el.setAttribute('data-tmx', '');
  });
  /* 문장 속 사진이 있으면 줄마다, 사진 앞뒤로 글 상자를 나눈다: 받는 쪽 글꼴이 달라도 글이 사진을 덮지 않는다 */
  const parts = [];
  boxes.forEach((words, block) => {
    if (!block.querySelector('.tok.pic')) return parts.push([words, block]);
    let q = null;
    words.forEach(w => {
      const p = q && q[q.length - 1];
      if (p && p.look === w.look && w.l >= p.r - 3 && w.y < p.y + p.h && w.y + w.h > p.y && w.l - p.r < w.look.size) q.push(w);
      else parts.push([q = [w], block]);
    });
  });
  parts.forEach(([words, block]) => {
    if (!words.length) return;
    const lines = [];
    words.forEach(w => {
      const L = lines[lines.length - 1];
      if (L && w.l >= L.r - 3 && w.y < L.y + L.h && w.y + w.h > L.y) {
        const last = L.runs[L.runs.length - 1], sp = w.sp || w.l - L.r > Math.max(w.look.size, last.look.size) * .25 ? ' ' : '';
        if (last.look === w.look) last.t += sp + w.t; else { last.t += sp; L.runs.push({ t: w.t, look: w.look }); }
        L.r = Math.max(L.r, w.r); const b = Math.max(L.y + L.h, w.y + w.h); L.y = Math.min(L.y, w.y); L.h = b - L.y;
      } else lines.push({ l: w.l, r: w.r, y: w.y, h: w.h, runs: [{ t: w.t, look: w.look }] });
    });
    const c = css(block), big = Math.max(...words.map(w => w.look.size)), zoom = block.currentCSSZoom || 1, f = v => +v.toFixed(1);
    const l = Math.min(...lines.map(q => q.l)), e = Math.max(...lines.map(q => q.r)), mid = lines.map(q => (q.l + q.r) / 2);
    const align = block.tagName === 'text' || /center/.test(c.textAlign) || (lines.length > 1 && Math.max(...mid) - Math.min(...mid) < 2 && Math.max(...lines.map(q => q.l)) - l > 4) ? 'center' : /right|end/.test(c.textAlign) ? 'right' : 'left';
    const lh = lines.length > 1 ? (lines[lines.length - 1].y - lines[0].y) / (lines.length - 1) : (parseFloat(c.lineHeight) || big * 1.25) * (parseFloat(c.lineHeight) ? zoom : 1);
    const td = block.closest('.tbl .td');
    out.push({ cell: (td && cells.get(td)) || undefined, x: f(l), y: f(lines[0].y), w: f(e - l), h: f(lines[lines.length - 1].y + lines[lines.length - 1].h - lines[0].y), align, lh: f(lh), part: partOf(block), title: block.matches('.slide > .title, .orgL > .title'),
      lines: lines.map(q => ({ x: f(q.l), y: f(q.y), w: f(q.r - q.l), h: f(q.h), runs: q.runs.map(u => Object.assign({ t: u.t }, u.look, { size: f(u.look.size), gap: +u.look.gap.toFixed(2) })) })) });
  });
  /* 차트: 값과 색을 그대로 넘겨 파워포인트의 진짜 차트로 다시 그린다 */
  s.querySelectorAll('.chartbox[data-chart]').forEach(el => {
    const q = el.getBoundingClientRect(); if (!q.width || !seen(el) || !window.Deck || !Deck.chartOption) return;
    const spec = JSON.parse(el.dataset.chart), pie = /donut|pie/.test(spec.type), o = Deck.chartOption(spec, el);
    const cv = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), of = getComputedStyle(document.documentElement);
    let base = '#fff';                             /* 비치는 색은 바탕에 얹은 색으로 */
    const px = v => { cv.fillStyle = base; cv.fillRect(0, 0, 1, 1); cv.fillStyle = '#888'; cv.fillStyle = v; cv.fillRect(0, 0, 1, 1); return Array.from(cv.getImageData(0, 0, 1, 1).data).slice(0, 3); };
    const v = (...n) => px(n.map(x => css(el).getPropertyValue(x).trim() || of.getPropertyValue(x).trim()).find(Boolean) || '#888');
    const bg = v('--bg'); base = `rgb(${bg})`;
    out.push({ part: partOf(el), chart: spec, x: (q.left - st.left) / K, y: (q.top - st.top) / K, w: q.width / K, h: q.height / K, colors: (spec.focus != null ? o.color : Deck.palette(pie ? spec.labels.length : spec.series.length)).map(px),
      ink: v('--ink'), mute: v('--ink2', '--mute'), dim: v('--mute'), line: v('--line2', '--line'), bg, say: el.getAttribute('aria-label') || '',
      font: pie ? 27 : (o.xAxis.type === 'category' ? o.xAxis : o.yAxis).axisLabel.fontSize, unitApart: !!o.title, values: pie ? [] : o.series.map(z => z.data.map(d => !!d.label.show)) });
    el.setAttribute('data-tmx', '');
  });
  return out;
};
/* 등장 요소(가장 바깥 [data-a])에 번호를 붙인다. motion.js 의 probe 와 같은 차례 */
exports.mark = () => { const a = [...document.querySelector('.slide.on').querySelectorAll('[data-a]')].filter(e => !e.parentElement.closest('[data-a]')); a.forEach((e, i) => e.setAttribute('data-pt', i)); return a.length; };
/* 줌·행성 항해는 장이 배경 층(#pz) 안에 들어 있다: 조상이 숨어도 장은 보이게 한다.
   배경을 지우고 한 요소만 남긴다: n = 번호, 'rest' = 번호 없는 나머지, 'sig' = 이어지는 한 줄. null = 되돌림 */
exports.only = n => {
  let y = document.getElementById('tm-only'); if (n === null) { if (y) y.remove(); document.querySelectorAll('[data-pt]').forEach(e => e.removeAttribute('data-pt')); return; }
  if (!y) { y = document.createElement('style'); y.id = 'tm-only'; document.head.appendChild(y); }
  y.textContent = 'html,body,#stage{background:transparent!important}html::before,html::after,body::before,body::after,#stage::before,#stage::after{display:none!important}#stage :not(.slide.on):not(.slide.on *):not(#sig):not(#sig *){visibility:hidden!important}.slide.on{visibility:visible!important}'
    + (n === 'sig' ? '.slide.on,.slide.on *{visibility:hidden!important}' : '#sig,#sig *{visibility:hidden!important}' + (n === 'rest' ? '[data-pt],[data-pt] *{visibility:hidden!important}' : `.slide.on{visibility:hidden!important}[data-pt]:not([data-pt="${n}"]),[data-pt]:not([data-pt="${n}"]) *{visibility:hidden!important}[data-pt="${n}"]{visibility:visible!important}`));
};
/* read 가 읽은 글만 지운다. color 는 그대로 둔다: 글 앞의 짧은 선·점이 currentColor 로 그려진다 */
exports.hide = () => {
  const y = document.createElement('style');
  y.textContent = '[data-tm]{-webkit-text-fill-color:transparent!important;-webkit-text-stroke:0!important;text-shadow:none!important;filter:none!important;transition:none!important}svg [data-tm]{fill:transparent!important}[data-tmc]{background-image:none!important}[data-tmu]{box-shadow:none!important}[data-tmx]{visibility:hidden!important}[data-tmx] *{visibility:hidden!important}';
  document.head.appendChild(y);
};
