/* 긴 글을 넣은 덱에서 제목·큰 숫자·표가 제자리에 맞는지 잰다 → JSON 한 줄 */
const { chromium } = require('playwright');
const { pathToFileURL } = require('url');
(async () => {
  const b = await chromium.launch(), out = {};
  for (const f of process.argv.slice(2)) {
    const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
    await p.goto(pathToFileURL(f).href + '?still&nomenu');
    await p.waitForFunction(() => window.Deck && Deck.cur >= 0);
    out[f] = await p.evaluate(() => {
      const of = l => Deck.slides.find(s => s.dataset.layout === l), r = document.createRange();
      const lines = t => { r.selectNodeContents(t); const ys = Array.from(r.getClientRects()).filter(q => q.width > 1).map(q => Math.round(q.top / 12)); return new Set(ys).size; };
      const inside = s => { const k = Array.from(s.children).filter(c => c.offsetHeight && getComputedStyle(c).position !== 'absolute'); return Math.min(...k.map(c => c.offsetTop)) >= 0 && Math.max(...k.map(c => c.offsetTop + c.offsetHeight)) <= 1080; };
      const tb = of('table').querySelector('.tbl');
      return {
        cover: inside(of('cover')),
        titleLines: lines(of('table').querySelector('.title')),
        table: tb.scrollHeight <= tb.clientHeight + 4 && tb.getBoundingClientRect().bottom <= of('table').getBoundingClientRect().bottom - 60,
        pyramid: Array.from(of('infographic').querySelectorAll('.ps')).every(e => getComputedStyle(e).clipPath.startsWith('polygon')),
        even: new Set(Array.from(of('stats').querySelectorAll('.v')).map(v => getComputedStyle(v).fontSize)).size === 1,
        nums: Array.from(of('stats').querySelectorAll('.v')).every(v => v.scrollWidth <= v.clientWidth + 2),
      };
    });
    await p.close();
  }
  console.log(JSON.stringify(Object.values(out)));
  await b.close();
})();
