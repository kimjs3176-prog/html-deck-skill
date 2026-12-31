"""paper 테마(종이 조형): 블렌더로 구운 색종이 풍경 소재와, 글이 읽히게 받치는 종이 한 장."""
import base64, json, os, re, subprocess, sys, zlib

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(TOP, 'plugin', 'skills', 'html-deck')
T = os.path.join(ROOT, 'themes', 'paper')
read = lambda *p: open(os.path.join(*p), encoding='utf-8').read()


def assets():
    s = read(T, 'assets.js')
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def lum(h):
    f = lambda v: v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    return sum(k * f(int(h[i:i + 2], 16) / 255) for k, i in zip((.2126, .7152, .0722), (1, 3, 5)))


def test_sample_builds_offline(tmp_path):
    out = tmp_path / 's.html'
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'build.py'), os.path.join(ROOT, 'examples', 'sample.yaml'), '--theme', 'paper', '-o', str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    html = out.read_text(encoding='utf-8')
    assert 'PAPER_ASSETS' in html and html.index('PAPER_ASSETS') < html.index('window.paperWorld')      # 소재가 3D 코드보다 먼저
    assert out.stat().st_size < 6_000_000
    assert not re.search(r'<(?:script|link|img)[^>]+(?:src|href)="https?:', html)


def test_paper_mesh_is_whole_and_small():
    A = assets(); q = A['paper']
    assert os.path.getsize(os.path.join(T, 'assets.js')) < 800_000
    b, n, wide = zlib.decompress(base64.b64decode(q['g'])), q['n'], 4 if q['n'] > 65535 else 2
    assert len(b) == n * 16 + q['t'] * 3 * wide
    planes, m = b[n * 16:], q['t'] * 3
    assert max(int.from_bytes(planes[i * wide:i * wide + wide], 'little') for i in range(m)) < n
    assert q['lo'][0] < 0 and q['hi'][0] > 80 and q['lo'][2] > -0.2 and q['hi'][2] < 5      # 가로로 긴 풍경, 종이는 카메라 쪽으로 몇 겹만
    assert q['l'].startswith('data:image/webp') and A['fibre'].startswith('data:image/webp')


def test_every_slide_gets_its_own_shot_and_the_landscape_rises():
    w = read(T, 'world.src.js'); g = lambda k: float(re.search(k + r' = ([\d.]+)', w).group(1))
    q = assets()['paper']; shots = re.findall(r'\{ a: (-?[\d.]+), r: ([\d.]+), y: ([\d.]+)', w[w.index('const SHOTS'):w.index('LAST =')])
    assert len(shots) >= 6 and q['lo'][0] < g('XA') - 12 and g('XB') + 9 < q['hi'][0]
    for (a, r, y), (b, p, z) in zip(shots, shots[1:] + shots[:1]):      # 이웃한 장의 구도는 눈에 띄게 다르다
        assert abs(float(a) - float(b)) >= 10 or abs(float(r) - float(p)) >= 4, (a, r, b, p)
    assert len({float(a) < 0 for a, _, _ in shots if float(a)}) == 2 and max(abs(float(a)) for a, _, _ in shots) <= 25      # 양쪽에서 비껴 보되, 납작한 종이가 드러날 만큼 돌지는 않는다
    assert 'smoothstep(uX - 5., uX + 6., p.x)' in w and 'day(uD)' in w      # 앞쪽 풍경이 솟아오르고, 빛이 아침에서 저녁으로 간다


def test_text_stays_readable_on_paper():
    css = read(T, 'tokens.css'); tok = dict(re.findall(r'--([\w-]+):(#[0-9A-Fa-f]{6})', css))
    con = lambda a, b: (max(lum(a), lum(b)) + .05) / (min(lum(a), lum(b)) + .05)
    for k in ('ink', 'ink2', 'mute', 'ac1', 'ac2', 'ac3'):
        assert con(tok[k], tok['bg']) >= 4.5, (k, con(tok[k], tok['bg']))
    assert '.sheet' not in css and '--dim-bg:linear-gradient' in css      # 화면을 덮는 종이 대신 엔진의 옅은 받침
    src = read(TOP, 'tools', 'paper', 'relief.py'); pal = re.findall(r"(\w+)='(#[0-9A-Fa-f]{6})'", src[src.index('PAL = '):src.index('rnd = ')])
    assert len(pal) > 12 and all(lum(h) > .4 for _, h in pal), [k for k, h in pal if lum(h) <= .4]      # 종이는 모두 옅은 색: 짙은 글씨와 같은 계열이 되지 않게


def test_export_flags_and_fallbacks():
    w = read(T, 'world.src.js')
    for k in ('deckSkip', 'deckDraw', 'deckRes', 'deckQ', 'deckHold', 'deckLayer', "has('flat')", 'prefers-reduced-motion'):
        assert k in w, k
    b = read(T, 'bg.js')
    assert 'paperWorld.go' in b and 'instant' in b


def test_shared_loader_and_docs():
    assert "from '../../engine/baked3d.js'" in read(T, 'world.src.js') and "from '../../engine/baked3d.js'" in read(ROOT, 'themes', 'stage', 'world.src.js')
    assert 'paper' in read(ROOT, 'references', 'WRITING.md') and '<b>paper</b>' in read(TOP, 'README.md') and os.path.exists(os.path.join(TOP, 'docs', 'previews', 'paper.jpg'))
    for f in ('relief.py', 'fibre.cpp', 'bake.py', 'README.md'):
        assert os.path.exists(os.path.join(TOP, 'tools', 'paper', f)), f
