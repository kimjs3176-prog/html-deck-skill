/* 차트(ECharts) · 관계도(D3) — 해당 장이 있을 때만 들어간다. 색은 테마 토큰(--ac1 …)을 읽는다. */
(function () {
  const Deck = window.Deck = window.Deck || {};
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  /* 색은 정해진 차례로만 쓰고 되풀이하지 않는다: 강조 셋 → 흐린 회색 → 같은 색을 바탕 쪽으로 섞은 것 */
  const rgb = c => { const x = document.createElement('canvas').getContext('2d'); x.fillStyle = c || '#888'; x.fillRect(0, 0, 1, 1); return [...x.getImageData(0, 0, 1, 1).data].slice(0, 3); };
  const mix = (a, b, t) => { const x = rgb(a), y = rgb(b); return `rgb(${x.map((v, i) => Math.round(v * (1 - t) + y[i] * t))})`; };
  /* 두 색이 눈에 다른 정도(OKLab). 적록 색각 이상으로 볼 때(Machado 2009)와 바탕 대비까지 본다.
     테마의 강조 셋이 서로 비슷할 때가 있어(파랑·하늘, 초록·적갈), 갈래가 둘 이상이면 1 이상(구분됨)인 색부터 테마 차례대로, 없으면 가장 다른 색을 쓴다 */
  const lin = c => rgb(c).map(v => { v /= 255; return v <= .04045 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); });
  const mul = (m, v) => m.map(r => Math.max(0, r[0] * v[0] + r[1] * v[1] + r[2] * v[2]));
  const lab = v => {
    const q = mul([[.4122, .5363, .0815], [.2119, .6807, .1074], [.0883, .2817, .63]], v).map(Math.cbrt);
    return [[.2105, .7936, -.0041], [1.978, -2.4286, .4506], [.026, .7828, -.8087]].map(r => r[0] * q[0] + r[1] * q[1] + r[2] * q[2]);
  };
  const EYES = [[.15, null], [.08, [[.1523, 1.0526, -.2049], [.1145, .7863, .0992], [-.0039, -.0481, 1.052]]], [.08, [[.3673, .8606, -.2279], [.2801, .6726, .0473], [-.0118, .0429, .9689]]]];
  const apartBy = (a, b) => Math.min(...EYES.map(([need, m]) => { const x = lab(m ? mul(m, lin(a)) : lin(a)), y = lab(m ? mul(m, lin(b)) : lin(b)); return Math.hypot(x[0] - y[0], x[1] - y[1], x[2] - y[2]) / need; }));
  const lum = c => { const v = lin(c); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; };
  const seen = (c, bg) => { const a = lum(c), b = lum(bg); return (Math.max(a, b) + .05) / (Math.min(a, b) + .05) / 3; };
  const pal = Deck.palette = n => {
    const a = [css('--ac1'), css('--ac2'), css('--ac3')], bg = css('--bg'), ink = css('--ink');
    if (n < 2) return a;
    const pool = [a[1], a[2], css('--mute')].concat(...[.3, .5].map(t => a.map(c => mix(c, ink, t))), ...[.35, .55].map(t => a.map(c => mix(c, bg, t))));
    const out = [a[0]];
    while (out.length < n && pool.length) {
      const far = pool.map(c => Math.min(seen(c, bg), ...out.map(o => apartBy(c, o))));
      const ok = far.findIndex(d => d >= 1);
      out.push(pool.splice(ok >= 0 ? ok : far.indexOf(Math.max(...far)), 1)[0]);
    }
    return out;
  };

  const still = matchMedia('(prefers-reduced-motion: reduce)').matches || /[?&](still|print)\b/.test(location.search);
  Deck.chartOption = function (spec, el) {
    const nS = spec.series.length, nL = spec.labels.length, round = spec.type === 'donut' || spec.type === 'pie';
    const ink = css('--ink'), mute = css('--ink2') || css('--mute'), dim = css('--mute'), line = css('--line');
    /* 한 갈래만 진하게(focus): 나머지는 차례로 옅어지는 회색 */
    const fo = !round && nS > 1 && spec.focus != null ? spec.focus : -1;
    const P = fo < 0 ? pal(round ? nL : nS) : spec.series.map((_, i) => i === fo ? css('--ac1') : mix(ink, css('--bg'), Math.min(.7, .44 + .12 * (i - (i > fo)))));
    const horiz = spec.type === 'hbar', isLine = spec.type === 'line';
    /* 누적: 한 막대를 갈래로 나눈다. 다 더해 100% 이면 몫만, 아니면 막대 끝에 합계도 적는다 */
    const stack = !!spec.stack && !isLine && !round && nS > 1;
    const sums = stack ? spec.labels.map((_, i) => spec.series.reduce((n, s) => n + (s.data[i] || 0), 0)) : [], tall = Math.max(...sums, 0);
    const whole = stack && spec.unit === '%' && sums.every(v => Math.abs(v - 100) < 1.5);
    const unit = spec.unit || '';
    const W = (el && el.clientWidth) || 1600, many = nL * (isLine || stack ? 1 : nS);
    /* 글자 크기: 멀리서도 읽히게. 항목이 많거나 옆에 글이 있어 좁으면 한 단계 작게 */
    let F = many > 14 || W / nL < 90 && !horiz ? 22 : many > 8 || W < 900 ? 25 : 28;
    const slot = (W - 80) / nL - 12, word = Math.max(...spec.labels.flatMap(l => String(l).split(' ')).map(w => [...w].reduce((n, c) => n + (c > '\u1100' ? .92 : .58), 0)));
    if (!horiz && word * F > slot) F = Math.max(20, Math.floor(slot / word));      // 낱말이 중간에서 꺾이지 않는 크기로
    const every = isLine ? nS === 1 && nL <= 7 : many <= 14;         // 값을 모두 적는가 (그러면 값 축은 군더더기)
    /* 나란한 막대 위의 값이 옆 값과 부딪히지 않게: 막대 사이보다 넓으면 단위를 위로 올리고, 그래도 넓으면 글자를 줄인다 */
    const pitch = Math.min(110, (W - 60) / nL * (nL <= 3 ? .45 : .62) / (nS + .08 * (nS - 1))) * 1.08;
    const wide = (u, more = []) => Math.max(...spec.series.flatMap(s => s.data).concat(more).map(v => [...Number(v).toLocaleString('en-US') + u].reduce((n, c) => n + (c > '\u1100' ? .92 : /[.,]/.test(c) ? .3 : .64), 0)));
    const tight = every && !horiz && !isLine && !round && !stack && nS > 1;
    const apart = stack ? !!unit && unit !== '%' : every && unit.length > 2 || !every && !!unit || tight && !!unit && wide(unit) * F > pitch - 6;      // 긴 단위는 막대마다 되풀이하지 않고 위에 한 번
    const FV = tight ? Math.max(18, Math.min(F, Math.floor((pitch - 6) / wide(apart ? '' : unit)))) : F;
    const num = v => Number(v).toLocaleString('en-US') + (apart ? '' : unit);
    const base = {
      animation: !still,      /* 인쇄·내보내기와 '움직임 줄이기'에서는 바로 다 그린다 — 도중에 찍히면 조각이 비어 보인다 */
      animationDuration: 1300, animationEasing: 'cubicOut', animationDelay: i => i * 90,
      textStyle: { fontFamily: 'Pretendard, sans-serif' }, color: P,
      grid: { left: 10, right: horiz ? Math.max(30 + F * 2.4, 26 + (F + 6) * wide(apart ? '' : unit, sums)) : isLine && nS > 1 ? fo < 0 ? 40 + F * (3 + Math.max(...spec.series.map(s => String(s.name || '').length))) : Math.max(30, 36 - (W - 80) / nL * .42 + (F + 6) * Math.max(...spec.series.map(s => [...`${s.name}  ${num(s.data.findLast(v => v != null))}`].reduce((n, c) => n + (c > '\u1100' ? .92 : /[ .,]/.test(c) ? .3 : .64), 0)))) : 30, top: 20 + F * 1.6 + (nS > 1 && !(isLine && fo >= 0) || apart ? 34 : 0), bottom: 10, containLabel: true },
      legend: nS > 1 && !(isLine && fo >= 0) ? { top: 0, left: 0, textStyle: { color: ink, fontSize: 25, fontWeight: 700 }, itemWidth: 22, itemHeight: 14, itemGap: 28 } : undefined,
      title: apart && !round ? { text: ((window.DECK || {}).lang ? 'Unit: ' : '단위: ') + unit, right: 0, top: 2, textStyle: { color: mute, fontSize: 22, fontWeight: 600, fontFamily: 'Pretendard, sans-serif' } } : undefined,
    };
    /* 마우스 오버(hover)가 켜져 있으면 막대·조각에 값 풀이 */
    const hv = (window.DECK || {}).hover;
    if (hv && hv !== 'off') {
      base.tooltip = {
        trigger: round ? 'item' : 'axis', axisPointer: { type: isLine ? 'line' : 'shadow' },
        backgroundColor: css('--menu-bg'), borderColor: css('--line2'), borderWidth: 1, padding: [14, 18],
        textStyle: { color: ink, fontSize: 24, fontWeight: 700, fontFamily: 'Pretendard, sans-serif' },
        valueFormatter: v => Number(v).toLocaleString('en-US') + unit,
      };
    }
    const hi = spec.highlight; // 강조할 막대 번호(0부터) — 나머지는 흐리게
    if (round) {
      /* 긴 이름은 잘리지 않게 가운데 가까운 띄어쓰기에서 두 줄로 */
      const fold = t => { const s = String(t), at = [...s.matchAll(/ /g)].map(m => m.index).sort((a, b) => Math.abs(a - s.length / 2) - Math.abs(b - s.length / 2))[0]; return s.length > 7 && at ? s.slice(0, at) + '\n' + s.slice(at + 1) : s; };
      return Object.assign(base, {
        series: [{
          type: 'pie', radius: spec.type === 'donut' ? ['46%', '74%'] : '74%', center: ['50%', '50%'],
          itemStyle: { borderColor: css('--bg'), borderWidth: 4, borderRadius: 8 }, labelLine: { length: 34, length2: 26, lineStyle: { width: 2 } },
          label: { color: ink, fontSize: 27, fontWeight: 800, lineHeight: 36, formatter: p => `${fold(p.name)}\n${Number(p.value).toLocaleString('en-US')}${unit}` },
          data: spec.labels.map((l, i) => ({ name: l, value: spec.series[0].data[i], itemStyle: hi != null ? { color: i === hi ? P[0] : dim, opacity: i === hi ? 1 : .3 + .12 * (i % 3) } : undefined })),
        }],
      });
    }
    /* 이름표는 하나도 숨기지 않는다: 자리가 모자라면 줄을 바꾼다 */
    const cat = { type: 'category', data: spec.labels, axisLine: { lineStyle: { color: css('--line2') || line, width: 2 } }, axisTick: { show: false },
      axisLabel: { color: ink, fontSize: F, fontWeight: 700, margin: 16, interval: 0, lineHeight: F * 1.25, overflow: 'break', width: horiz ? Math.min(320, W * .3) : Math.max(60, slot) } };
    /* 계기판 테마(--chart-ticks): 두 축에 자처럼 눈금을 단다 */
    const rule = css('--chart-ticks') ? { axisLine: { show: true, lineStyle: { color: dim, width: 1.5 } }, axisTick: { show: true, length: 12, lineStyle: { color: dim, width: 1.5 } }, minorTick: { show: true, splitNumber: 5, length: 6, lineStyle: { color: dim, width: 1 } } } : {};
    const val = { type: 'value', splitNumber: 4, ...rule, splitLine: { show: !every, lineStyle: { color: line } }, axisLabel: { show: !every, color: mute, fontSize: 22, formatter: v => Number(v).toLocaleString('en-US') } };
    /* 선이 여럿이면 끝값이 겹치기 쉽다: 위에서부터 글자 높이만큼 벌린다 */
    const H = ((el && el.clientHeight) || 600) - 150, all = spec.series.flatMap(s => s.data).filter(v => v != null), end = s => s.data.findLastIndex(v => v != null), hiV = Math.max(...all), loV = Math.min(0, ...all), push = {};
    if (isLine && nS > 1) {
      let prev = -1e9;
      spec.series.map((s, i) => [i, (hiV - s.data[end(s)]) / (hiV - loV || 1) * H]).sort((a, b) => a[1] - b[1]).forEach(([i, y]) => { const at = Math.max(y, prev + F * (fo < 0 ? 1.1 : 1.3)); push[i] = at - y; prev = at; });
    }
    if (whole) val.max = 100;
    if (loV < 0 && !isLine) val.min = o => o.min - (o.max - o.min) * (horiz ? .16 : .12);      /* 음수 쪽 값이 놓일 자리 */
    const top = s => s.data.indexOf(Math.max(...s.data.filter(v => v != null)));
    if (stack) {
      const len = horiz ? W * .8 - 60 : H + 40, last = spec.labels.map((_, i) => spec.series.findLastIndex(s => s.data[i])), wideOf = v => [...num(v)].reduce((n, c) => n + (c > '\u1100' ? .92 : /[.,]/.test(c) ? .3 : .64), 0) * F;
      const bars = spec.series.map((s, si) => {
        const dark = lum(P[si]) < .26;                     /* 조각 위의 글은 그 색과 가장 뚜렷한 쪽으로 */
        return { name: s.name, type: 'bar', stack: 'all', barMaxWidth: horiz ? 72 : 170, barCategoryGap: nL <= 3 ? '50%' : '34%',
          data: s.data.map((v, i) => ({ value: v ?? 0, itemStyle: { borderColor: css('--bg'), borderWidth: 2, borderRadius: si !== last[i] ? 0 : horiz ? [0, 8, 8, 0] : [8, 8, 0, 0] },
            /* 좁은 조각에는 적지 않는다(글이 옆 조각을 덮는다) */
            label: { show: !!v && v / (whole ? 100 : tall) * len > (horiz ? wideOf(v) + 12 : F * 1.3) } })),
          label: { show: true, position: 'inside', color: dark ? '#fff' : '#111', fontSize: F, fontWeight: 800, formatter: p => num(p.value) } };
      });
      if (!whole) bars.push({ name: (window.DECK || {}).lang ? 'Total' : '합계', type: 'line', data: sums.map(value => ({ value, label: { show: true } })), symbol: 'circle', symbolSize: 1, silent: true, lineStyle: { opacity: 0 }, itemStyle: { color: 'transparent' },
        label: { show: true, position: horiz ? 'right' : 'top', distance: 12, color: ink, fontSize: F + 2, fontWeight: 900, formatter: p => num(p.value) } });
      base.legend.data = spec.series.map(s => s.name);
      return Object.assign(base, { xAxis: horiz ? val : cat, yAxis: horiz ? Object.assign(cat, { inverse: true }) : val, series: bars });
    }
    return Object.assign(base, {
      xAxis: horiz ? val : cat, yAxis: horiz ? Object.assign(cat, { inverse: true }) : val,
      series: spec.series.map((s, si) => ({
        name: s.name, type: isLine ? 'line' : 'bar', data: s.data.map((v, i) => {
          const on = hi == null || nS > 1 || i === hi;
          const d = { value: v ?? '-', itemStyle: hi != null && nS === 1 && !isLine ? { color: on ? P[0] : dim, opacity: on ? 1 : .45 } : undefined };
          if (!isLine && v < 0) d.itemStyle = Object.assign({ borderRadius: horiz ? [8, 0, 0, 8] : [0, 0, 8, 8] }, d.itemStyle);
          if (isLine) d.symbolSize = hi != null && nS === 1 && i === hi ? 22 : 13;
          /* 선이 길면 처음·끝·가장 큰 값만 적는다 */
          d.label = { show: every || (isLine ? (nS === 1 ? [s.data.findIndex(x => x != null), end(s), top(s), hi].includes(i) : i === end(s)) : false), color: fo >= 0 && si !== fo ? mute : on ? ink : mute, fontSize: hi != null && on && nS === 1 ? F + 6 : si === fo ? FV + (isLine ? 6 : 0) : FV };
          if (isLine && fo >= 0 && si !== fo) d.symbolSize = i === end(s) ? 9 : 0;
          if (!isLine && v < 0) d.label.position = horiz ? 'left' : 'bottom';      /* 음수는 막대 끝(아래·왼쪽)에 */
          return d;
        }),
        barMaxWidth: horiz ? 58 : 110, barGap: '8%', barCategoryGap: nL <= 3 ? '55%' : '38%', smooth: .2, smoothMonotone: 'x', symbol: 'circle', lineStyle: { width: fo < 0 ? 5 : si === fo ? 7 : 3 }, z: si === fo ? 4 : 2,
        /* 견줄 선이 먼저 서고, 강조한 선이 마지막에 그려진다 */
        ...(isLine && fo >= 0 ? { animationDelay: si === fo ? 700 : 0 } : {}),
        areaStyle: isLine && (nS === 1 || si === fo) ? { opacity: .12 } : undefined,
        itemStyle: { borderRadius: horiz ? [0, 8, 8, 0] : [8, 8, 0, 0] },
        label: { show: true, position: horiz || isLine && nS > 1 ? 'right' : 'top', distance: 12, offset: [0, push[si] || 0], fontWeight: 800, formatter: p => (isLine && nS > 1 ? s.name + '  ' : '') + num(p.value) },
      })),
    });
  };

  /* 관계도: 가운데 노드 + 둘레 노드. 위치는 d3-force로 한 번 계산(같은 자료면 같은 모양) */
  Deck.drawGraph = function (el, spec) {
    const W = el.clientWidth || 1000, H = el.clientHeight || 680;
    const nodes = [{ id: spec.center, c: 1 }].concat(spec.nodes.map(n => ({ id: n })));
    const links = (spec.links && spec.links.length ? spec.links : spec.nodes.map(n => [spec.center, n])).map(([s, t]) => ({ source: s, target: t }));
    const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`), under = svg.append('g');
    const G = svg.append('g').selectAll('g').data(nodes).join('g').attr('class', d => 'nd' + (d.c ? ' c' : ''));
    G.append('circle');
    /* 긴 이름은 띄어쓰기에서 두세 줄로 접는다: 줄 수마다 가장 긴 줄이 짧아지는 자리를 고른다 */
    const wrap = (t, most) => {
      const w = String(t).split(/\s+/).flatMap(x => { const m = x.length > 7 && x.match(/^(.{3,}?)(통합플랫폼|관리시스템|시스템|플랫폼|서비스|지원센터|센터|협의회|위원회|데이터베이스|데이터)$/); return m ? [m[1], m[2]] : x; }), best = [String(t)];
      if (best[0].length <= 5) return best;
      let pick = best, cost = best[0].length;
      const cut = (from, left, acc) => {
        if (left === 1) { const L = acc.concat(w.slice(from).join(' ')), c = Math.max(...L.map(x => x.length)) + L.length * .6; if (c < cost) { cost = c; pick = L; } return; }
        for (let k = from + 1; k <= w.length - left + 1; k++) cut(k, left - 1, acc.concat(w.slice(from, k).join(' ')));
      };
      for (let n = 2; n <= Math.min(most, w.length); n++) cut(0, n, []);
      return pick;
    };
    G.append('text').each(function (d) {
      const L = wrap(d.id, d.c ? 3 : 2), t = d3.select(this);
      if (L.length === 1) t.text(L[0]);
      else L.forEach((x, i) => t.append('tspan').attr('x', 0).attr('dy', (i ? 1.22 : -(L.length - 1) * .61) + 'em').text(x));
    });
    /* 동그라미는 글의 네 모서리가 들어갈 만큼. 가운데는 자리가 정해져 있어 대신 글씨를 줄인다 */
    G.each(function (d) {
      const g = d3.select(this), q = this.querySelector('text').getBBox(), many = this.querySelectorAll('tspan').length > 1, need = many ? Math.hypot(q.width, q.height * .82) / 2 + 14 : q.width / 2 + 26;
      if (!d.c) return g.select('circle').attr('r', d.r = Math.max(58, need));
      const r = Math.min(120, Math.max(96, need - (many ? 0 : 12)));
      g.select('circle').attr('r', d.r = r);
      if (need > r + 12) g.select('text').style('font-size', parseFloat(getComputedStyle(this.querySelector('text')).fontSize) * (r - 12) / (need - 12) + 'px');
    });
    nodes.forEach((n, i) => { const a = i / (nodes.length - 1) * Math.PI * 2; n.x = n.c ? W / 2 : W / 2 + Math.cos(a) * 260; n.y = n.c ? H / 2 : H / 2 + Math.sin(a) * 220; });
    const sim = d3.forceSimulation(nodes)
      .force('link', d3.forceLink(links).id(d => d.id).distance(d => Math.max((d.source.c || d.target.c) ? 220 : 170, d.source.r + d.target.r + 46)).strength(.7))
      .force('charge', d3.forceManyBody().strength(-1300))
      .force('center', d3.forceCenter(W / 2, H / 2))
      .force('collide', d3.forceCollide(d => d.r + 16))
      .stop();
    if (spec.links && spec.links.length) for (let i = 0; i < 320; i++) sim.tick();
    else {
      /* 가운데와만 이어지면 12시부터 시계 방향으로 타원에 고르게 — 원고 순서대로 읽힌다 */
      const out = nodes.slice(1), big = Math.max(...out.map(n => n.r)), hub = nodes[0];
      hub.x = hub.y = 0;
      let ry = Math.max(H / 2 - big - 18, hub.r + big + 40), rx = Math.max(ry, Math.min(W / 2 - big - 14, ry * 1.4));
      for (let k = 0; k < 30; k++) {
        out.forEach((n, i) => { const a = (i / out.length - .25) * Math.PI * 2; n.x = Math.cos(a) * rx; n.y = Math.sin(a) * ry; });
        if (nodes.every((p, i) => nodes.slice(i + 1).every(q => Math.hypot(p.x - q.x, p.y - q.y) > p.r + q.r + 18))) break;
        rx *= 1.05; ry *= 1.05;
      }
    }
    /* 그림이 칸을 채우게 맞춘다(너무 커지지 않게 1.35배까지) */
    const lo = k => Math.min(...nodes.map(n => n[k] - n.r)), hi = k => Math.max(...nodes.map(n => n[k] + n.r));
    const bw = hi('x') - lo('x') + 28, bh = hi('y') - lo('y') + 36, z = Math.min(1.35, W / bw, H / bh);
    svg.attr('viewBox', `${(lo('x') + hi('x')) / 2 - W / z / 2} ${(lo('y') + hi('y')) / 2 - H / z / 2} ${W / z} ${H / z}`);
    const L = under.selectAll('line').data(links).join('line').attr('class', 'lk')
      .attr('x1', d => d.source.x).attr('y1', d => d.source.y).attr('x2', d => d.target.x).attr('y2', d => d.target.y);
    G.attr('transform', d => `translate(${d.x},${d.y})`);
    /* 등장: 가운데 → 선 그리기(Anime.js) → 둘레 노드 */
    const lines = L.nodes(), outer = G.filter(d => !d.c).nodes(), center = G.filter(d => d.c).nodes();
    gsap.fromTo(center, { scale: 0, transformOrigin: '50% 50%' }, { scale: 1, duration: .7, ease: 'back.out(1.7)' });
    if (window.anime) anime({ targets: lines, strokeDashoffset: [anime.setDashoffset, 0], duration: 700, delay: anime.stagger(Math.min(70, 350 / lines.length), { start: 250 }), easing: 'easeInOutQuad' });
    gsap.fromTo(outer, { opacity: 0, scale: .4, transformOrigin: '50% 50%' }, { opacity: 1, scale: 1, duration: .6, ease: 'back.out(1.6)', stagger: Math.min(.07, .4 / outer.length), delay: .45 });
    if (!/[?&](still|print)\b/.test(location.search)) gsap.to(outer, { y: '+=8', duration: 2.4, ease: 'sine.inOut', yoyo: true, repeat: 3, stagger: { each: .2, from: 'random' }, delay: 1.6 });
  };
})();
