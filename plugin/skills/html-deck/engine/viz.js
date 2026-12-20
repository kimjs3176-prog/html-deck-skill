/* 차트(ECharts) · 관계도(D3) — 해당 장이 있을 때만 들어간다. 색은 테마 토큰(--ac1 …)을 읽는다. */
(function () {
  const Deck = window.Deck = window.Deck || {};
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const pal = () => [css('--ac1'), css('--ac2'), css('--ac3'), css('--mute')];

  Deck.chartOption = function (spec, el) {
    const P = pal(), ink = css('--ink'), mute = css('--mute'), line = css('--line');
    const font = { fontFamily: 'Pretendard, sans-serif' };
    const unit = spec.unit || '';
    const base = {
      animationDuration: 1300, animationEasing: 'cubicOut', animationDelay: i => i * 90,
      textStyle: font, color: P,
      grid: { left: 20, right: 30, top: spec.series.length > 1 ? 70 : 40, bottom: 20, containLabel: true },
      legend: spec.series.length > 1 ? { top: 0, left: 0, textStyle: { color: mute, fontSize: 20, fontWeight: 700 }, itemWidth: 18, itemHeight: 12 } : undefined,
    };
    /* 마우스 오버(hover)가 켜져 있으면 막대·조각에 값 풀이 */
    const hv = (window.DECK || {}).hover;
    if (hv && hv !== 'off') {
      base.tooltip = {
        trigger: spec.type === 'donut' || spec.type === 'pie' ? 'item' : 'axis', axisPointer: { type: 'shadow' },
        backgroundColor: css('--menu-bg'), borderColor: css('--line2'), borderWidth: 1, padding: [12, 16],
        textStyle: { color: ink, fontSize: 20, fontWeight: 700, fontFamily: 'Pretendard, sans-serif' },
        valueFormatter: v => Number(v).toLocaleString('en-US') + unit,
      };
    }
    const hi = spec.highlight; // 강조할 막대 번호(0부터) — 나머지는 흐리게
    const lab = { show: true, color: ink, fontSize: 22, fontWeight: 800, formatter: p => Number(p.value).toLocaleString('en-US') + unit };
    if (spec.type === 'donut' || spec.type === 'pie') {
      return Object.assign(base, {
        legend: { bottom: 0, textStyle: { color: mute, fontSize: 20, fontWeight: 700 } },
        series: [{
          type: 'pie', radius: spec.type === 'donut' ? ['46%', '72%'] : '72%', center: ['50%', '45%'],
          itemStyle: { borderColor: css('--bg'), borderWidth: 4, borderRadius: 8 },
          label: { color: ink, fontSize: 22, fontWeight: 800, formatter: p => `${p.name}\n${p.value}${unit}` },
          data: spec.labels.map((l, i) => ({ name: l, value: spec.series[0].data[i] })),
        }],
      });
    }
    const horiz = spec.type === 'hbar';
    const cat = { type: 'category', data: spec.labels, axisLine: { lineStyle: { color: line } }, axisTick: { show: false }, axisLabel: { color: ink, fontSize: 22, fontWeight: 700, margin: 16 } };
    const val = { type: 'value', splitLine: { lineStyle: { color: line } }, axisLabel: { color: mute, fontSize: 18 } };
    return Object.assign(base, {
      xAxis: horiz ? val : cat, yAxis: horiz ? Object.assign(cat, { inverse: true }) : val,
      series: spec.series.map((s, si) => ({
        name: s.name, type: spec.type === 'line' ? 'line' : 'bar', data: s.data.map((v, i) => ({
          value: v, itemStyle: hi != null && spec.series.length === 1 ? { color: i === hi ? P[0] : mute, opacity: i === hi ? 1 : .45 } : undefined,
        })),
        barMaxWidth: 70, smooth: true, symbolSize: 12, lineStyle: { width: 5 },
        areaStyle: spec.type === 'line' && spec.series.length === 1 ? { opacity: .15 } : undefined,
        itemStyle: { borderRadius: horiz ? [0, 10, 10, 0] : [10, 10, 0, 0] },
        label: Object.assign({}, lab, { position: horiz ? 'right' : 'top' }),
      })),
    });
  };

  /* 관계도: 가운데 노드 + 둘레 노드. 위치는 d3-force로 한 번 계산(같은 자료면 같은 모양) */
  Deck.drawGraph = function (el, spec) {
    const W = el.clientWidth || 1000, H = el.clientHeight || 680;
    const nodes = [{ id: spec.center, c: 1 }].concat(spec.nodes.map(n => ({ id: n })));
    const links = (spec.links && spec.links.length ? spec.links : spec.nodes.map(n => [spec.center, n])).map(([s, t]) => ({ source: s, target: t }));
    nodes.forEach((n, i) => { const a = i / (nodes.length - 1) * Math.PI * 2; n.x = n.c ? W / 2 : W / 2 + Math.cos(a) * 260; n.y = n.c ? H / 2 : H / 2 + Math.sin(a) * 220; });
    const sim = d3.forceSimulation(nodes)
      .force('link', d3.forceLink(links).id(d => d.id).distance(d => (d.source.c || d.target.c) ? 250 : 170).strength(.7))
      .force('charge', d3.forceManyBody().strength(-1300))
      .force('center', d3.forceCenter(W / 2, H / 2))
      .force('collide', d3.forceCollide(d => d.c ? 120 : 90))
      .stop();
    for (let i = 0; i < 320; i++) sim.tick();
    nodes.forEach(n => { n.x = Math.max(90, Math.min(W - 90, n.x)); n.y = Math.max(70, Math.min(H - 70, n.y)); });
    const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`);
    const L = svg.append('g').selectAll('line').data(links).join('line').attr('class', 'lk')
      .attr('x1', d => d.source.x).attr('y1', d => d.source.y).attr('x2', d => d.target.x).attr('y2', d => d.target.y);
    const G = svg.append('g').selectAll('g').data(nodes).join('g').attr('class', d => 'nd' + (d.c ? ' c' : ''))
      .attr('transform', d => `translate(${d.x},${d.y})`);
    G.append('circle').attr('r', d => d.c ? 96 : 0);
    G.append('text').text(d => d.id);
    G.each(function (d) { if (!d.c) { const t = this.querySelector('text').getBBox(); d3.select(this).select('circle').attr('r', Math.max(58, t.width / 2 + 26)); } });
    /* 등장: 가운데 → 선 그리기(Anime.js) → 둘레 노드 */
    const lines = L.nodes(), outer = G.filter(d => !d.c).nodes(), center = G.filter(d => d.c).nodes();
    gsap.fromTo(center, { scale: 0, transformOrigin: '50% 50%' }, { scale: 1, duration: .7, ease: 'back.out(1.7)' });
    if (window.anime) anime({ targets: lines, strokeDashoffset: [anime.setDashoffset, 0], duration: 900, delay: anime.stagger(70, { start: 300 }), easing: 'easeInOutQuad' });
    gsap.fromTo(outer, { opacity: 0, scale: .4, transformOrigin: '50% 50%' }, { opacity: 1, scale: 1, duration: .6, ease: 'back.out(1.6)', stagger: .07, delay: .6 });
    gsap.to(outer, { y: '+=8', duration: 2.4, ease: 'sine.inOut', yoyo: true, repeat: 3, stagger: { each: .2, from: 'random' }, delay: 1.6 });
  };
})();
