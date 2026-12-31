"""스마트팜의 작물 모형: 상추·딸기·토마토 줄기·사과나무·새싹·열매. 모두 식으로 지은 것이라 받아 쓴 소재가 없다.
   꼭짓점마다 자리·방향·색·가려진 정도(ao)·흔들리는 정도(sway)를 갖는다. 뿌리가 원점, z 위"""
import math
import bpy  # noqa: F401  (mathutils 를 쓰려면 먼저)
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

lin = lambda h: np.array([(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)])
GOLD = math.pi * (3 - math.sqrt(5))


class Plant:
    def __init__(s, seed=1): s.v, s.n, s.c, s.w, s.f, s.R = [], [], [], [], [], np.random.default_rng(seed)

    def _add(s, v, n, c, w, f):
        k = len(s.v); s.v += list(v); s.n += list(n); s.c += list(c); s.w += list(w); s.f += [(a + k, b + k, d + k) for a, b, d in f]

    def leaf(s, at, az, L, W, up, droop, ca, cb, nu=4, ruffle=0., fold=.25, puff=.45, out=None, sway=1., tip=.0):
        """잎 한 장: at 에서 az 쪽으로. up 처음 치켜든 각, droop 끝까지 숙는 각, puff 둥글게 부푼 음영"""
        v, c, w = [], [], []; p = np.array(at, float); el = up; h = np.array([math.cos(az), math.sin(az), 0]); side = np.array([-h[1], h[0], 0]); ph = s.R.random() * 6
        for i in range(nu + 1):
            t = i / nu; ww = W * (math.sin(math.pi * min(1, t * .86 + .10)) ** .8 if i < nu else tip); nrm = -h * math.sin(el) + np.array([0, 0, math.cos(el)])
            for j in (-1, 0, 1): v.append(p + side * j * ww + nrm * (abs(j) * ww * fold + (ruffle * W * math.sin(t * 9 + j * 2 + ph) if j else 0))); c.append(ca * (1 - t) + cb * t if j else (ca * (1 - t) + cb * t) * 1.12); w.append(sway * t)
            p = p + (h * math.cos(el) + np.array([0, 0, math.sin(el)])) * L / nu; el -= droop / nu
        f = [q for i in range(nu) for j in range(2) for a in [i * 3 + j] for q in ((a, a + 3, a + 4), (a, a + 4, a + 1))]
        v = np.array(v); n = np.zeros_like(v)
        for a, b, d in f: m = np.cross(v[b] - v[a], v[d] - v[a]); n[[a, b, d]] += m
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; n *= np.where(n[:, 2:] < 0, -1, 1); o = v - (np.array(out) if out is not None else np.array(at) - [0, 0, L * .4]); o /= np.linalg.norm(o, axis=1, keepdims=True) + 1e-9; n = n * (1 - puff) + o * puff
        s._add(v, n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9), np.clip(c, 0, 1), w, f)

    def tube(s, pts, rs, col, seg=6, sway=(0, 0)):
        v, n, c, w = [], [], [], []; pts = [np.array(p, float) for p in pts]; m = len(pts)
        for i, p in enumerate(pts):
            d = pts[min(i + 1, m - 1)] - pts[max(i - 1, 0)]; d /= np.linalg.norm(d); a = np.cross(d, [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(d, a)
            for k in range(seg): q = 2 * math.pi * k / seg; o = a * math.cos(q) + b * math.sin(q); v.append(p + o * rs[i]); n.append(o); c.append(col); w.append(sway[0] + (sway[1] - sway[0]) * i / (m - 1))
        s._add(v, n, c, w, [t for i in range(m - 1) for k in range(seg) for a, b in [(i * seg + k, i * seg + (k + 1) % seg)] for t in ((a, a + seg, b + seg), (a, b + seg, b))])

    def fruit(s, at, r, col, cap=lin('#2F8A2C'), seg=10, rings=7, squash=.9, sway=.5, calyx=True, ribs=0, dent=.16, taper=0.):
        v, n, c = [], [], []; at = np.array(at, float)
        for i in range(rings + 1):
            th = math.pi * i / rings
            for k in range(seg):
                ph = 2 * math.pi * k / seg; q = (1 + (ribs * abs(math.cos(ph * 4)) - ribs * .5 if ribs else 0)) * (1 - taper * (i / rings) ** 1.4); d = np.array([math.sin(th) * math.cos(ph) * q, math.sin(th) * math.sin(ph) * q, math.cos(th) * squash - dent * math.exp(-(th / .45) ** 2)]); v.append(at + d * r); n.append(d / np.linalg.norm(d)); c.append(col)
        s._add(v, n, c, [sway] * len(v), [t for i in range(rings) for k in range(seg) for a, b in [(i * seg + k, i * seg + (k + 1) % seg)] for t in ((a, a + seg, b + seg), (a, b + seg, b))])
        if calyx:
            for k in range(5): s.leaf(at + [0, 0, r * (squash - dent)], k * 1.257 + r * 40, r * .75, r * .17, .5, 1.5, cap, cap * 1.2, nu=2, puff=.2, sway=0); s.w[-9:] = [sway] * 9

    def done(s, ao=.0, far=1.2, flat=1.):
        """둘레 잎에 가려진 만큼 어둡게"""
        v, n, f = np.array(s.v), np.array(s.n), np.array(s.f); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; T = BVHTree.FromPolygons([tuple(p) for p in v], [tuple(map(int, t)) for t in f]); g = [(math.sqrt(1 - (z := (k + .5) / 40) ** 2) * math.cos(k * GOLD), math.sqrt(1 - z * z) * math.sin(k * GOLD), z) for k in range(40)]; A = np.ones(len(v))
        for i, (p, m) in enumerate(zip(v, n)):
            m = Vector(m); q = m.to_track_quat('Z', 'X'); o = Vector(p) + m * .015; A[i] = 1 - sum(T.ray_cast(o, q @ Vector(d), far)[0] is not None for d in g) / len(g)
        return dict(p=v.astype('f4'), n=n.astype('f4'), c=np.clip(np.array(s.c), 0, 1).astype('f4'), uv=np.stack([np.clip(A * .85 + .15, 0, 1), np.clip(s.w, 0, 1)], 1).astype('f4'), t=f.astype('i4'))


def lettuce():
    s = Plant(3); a, b = lin('#E4F59A'), lin('#4FBF2E')
    for k in range(22): t = k / 21; s.leaf((0, 0, .04), k * GOLD, .24 + .28 * t, .11 + .11 * t, 1.42 - .95 * t, .4 + .6 * t, a, b * (1.25 - .35 * t), ruffle=.22, out=(0, 0, -.1), puff=.5, sway=.25 * t, tip=.55)
    return s.done(far=.5)


def berry():
    s = Plant(5); a, b = lin('#7CC24A'), lin('#1F8A35')
    for k in range(9):
        az = k * GOLD; t = .4 + .6 * k / 8; q = np.array([math.cos(az) * .22 * t, math.sin(az) * .22 * t, .30 + .10 * (1 - t)]); s.tube([(0, 0, 0), q * [.5, .5, .75], q], [.016, .013, .011], a, 4, (0, .4))
        for d in (-1.0, 0, 1.0): s.leaf(q, az + d, .20, .10, .35, .9, b, b * 1.3, nu=3, out=(0, 0, 0), sway=.5)
    for k in range(7): az = k * .9 + .3; q = np.array([math.cos(az) * .40, math.sin(az) * .40, .10 + .05 * (k % 3)]); s.tube([(0, 0, .06), q * [.6, .6, 0] + [0, 0, .33], q + [0, 0, .09]], [.01] * 3, a, 4, (0, .4)); s.fruit(q, .095, lin('#F2142A') if k % 6 else lin('#FF6A5A'), cap=lin('#3FA53A'), seg=9, rings=7, squash=1.15, dent=.05, taper=.62)
    return s.done(far=.5)


def tomato():
    s = Plant(7); a, b = lin('#63B53C'), lin('#1E7A2C'); H = 4.3; at = lambda z: np.array([.07 * math.sin(z * 2.1), .06 * math.cos(z * 1.7) - .06, z]); s.tube([at(z) for z in np.linspace(0, H, 15)], list(np.linspace(.035, .015, 15)), a, 5, (0, .4))
    for k in range(25):
        z = .7 + k * .145; az = k * GOLD; L = .52 * (1 - .45 * max(0, (z - 3) / 1.4)); h = np.array([math.cos(az), math.sin(az), 0]); q = [at(z) + h * L * t + np.array([0, 0, .16 * math.sin(t * 2.4) - .22 * t * t]) for t in (0, .35, .7, 1)]; s.tube(q, [.012, .010, .008, .005], a, 3, (.1, .7)); g = b * (1 + .5 * s.R.random())
        for t, d in ((1, -1.05), (1, 1.05), (2, -.95), (2, .95), (3, 0)): s.leaf(q[t], az + d, .27 if t < 3 else .30, .085, .15, 1.0, g, g * 1.35, nu=3, out=at(z) - [0, 0, .5], puff=.35, sway=.8)
    red = [lin('#E8160F'), lin('#F23A12'), lin('#FF8A1C'), lin('#A6CF3C')]
    for j, z in enumerate((.95, 1.55, 2.15, 2.75, 3.3)):
        az = j * 2.1 - .6; o = at(z) + np.array([math.cos(az), math.sin(az), 0]) * .20; s.tube([at(z + .12), o + [0, 0, .1], o - [0, 0, .28]], [.012, .012, .008], a, 3, (.1, .5))
        for k in range(6): d = k * 2.4; r = .098 * (1 - .06 * k) * (1 - .10 * j); s.fruit(o + np.array([math.cos(d) * .09, math.sin(d) * .09, .02 - k * .075]), r, red[max(0, min(3, j - 2 + (k > 3)))], seg=9, rings=6)
    return s.done(far=.7)


def tree():
    s = Plant(11); bark, a, b = lin('#8A5A34'), lin('#2E9438'), lin('#6CC93A'); s.tube([(0, 0, 0), (.04, 0, .6), (0, .05, 1.3), (0, 0, 1.9)], [.17, .12, .10, .07], bark, 8, (0, .1)); C = [(0, 0, 2.75, 1.0), (.72, .15, 2.25, .72), (-.66, .32, 2.3, .74), (.08, -.72, 2.2, .72), (-.1, .7, 2.45, .70), (.35, -.2, 3.25, .62)]
    for x, y, z, r in C[1:5]: s.tube([(0, 0, 1.2), (x * .5, y * .5, 1.75), (x, y, z)], [.07, .05, .03], bark, 5, (0, .2))
    for x, y, z, r in C:      # 속은 짙은 덩어리, 겉은 잎
        s.fruit((x, y, z), r * .80, lin('#1B6B2A'), seg=12, rings=8, squash=.95, calyx=False, dent=0, sway=.25); N = int(150 * r * r)
        for k in range(N):
            u = 1 - 1.75 * (k + .5) / N; q = k * GOLD; d = np.array([math.sqrt(1 - u * u) * math.cos(q), math.sqrt(1 - u * u) * math.sin(q), u]); p = np.array([x, y, z]) + d * r * (.80 + .14 * s.R.random())
            if any(np.linalg.norm(p - np.array(c[:3])) < c[3] * .72 for c in C if c[:3] != (x, y, z)): continue
            g = a + (b - a) * np.clip(.45 * (u + 1) * .8 + .3 * s.R.random(), 0, 1); s.leaf(p, q + s.R.normal() * .4, .25, .085, u * 1.1 + .25, .9, g, g * 1.25, nu=2, out=(x, y, z), puff=.7, sway=.5)
    for k in range(26):
        x, y, z, r = C[k % 6]; q = k * GOLD * 1.3; u = -.5 + .9 * ((k * .37) % 1); d = np.array([math.sqrt(1 - u * u) * math.cos(q), math.sqrt(1 - u * u) * math.sin(q), u]); p = np.array([x, y, z]) + d * r * .98
        if any(np.linalg.norm(p - np.array(c[:3])) < c[3] * .85 for c in C if c[:3] != (x, y, z)): continue
        s.fruit(p, .13, lin('#F2281E') if k % 5 else lin('#FFB01F'), seg=10, rings=7, sway=.4)
    return s.done(far=1.)


def sprout():
    s = Plant(13); a, b = lin('#B7E86A'), lin('#3DBB3A'); pt = [(0, 0, 0), (.05, .02, .5), (-.02, .03, 1.05), (0, 0, 1.55)]; s.tube(pt, [.075, .06, .05, .035], a, 10, (0, .3))
    for k, (z, L, W, up) in enumerate(((.62, .75, .26, .55), (.66, .75, .26, .55), (1.1, .85, .30, .75), (1.14, .82, .30, .75), (1.52, .62, .22, 1.15), (1.54, .58, .20, 1.2))): s.leaf((0, 0, z), (k % 2) * math.pi + (k // 2) * 1.45 + .4, L, W, up, 1.2, a, b, nu=8, ruffle=.05, fold=.3, puff=.25, sway=.7)
    return s.done(far=.9)


def crop(seed=1):
    """한 알: 색은 화면에서 입히므로 흰색, 꼭지만 초록(흔들림 자리에 1을 적어 꼭지를 가린다)"""
    s = Plant(seed); s.fruit((0, 0, 0), 1, np.ones(3), seg=22, rings=15, squash=.88, ribs=.07, calyx=False, dent=.2); n = len(s.v); s.w = [0.] * n
    for k in range(6): s.leaf((0, 0, .70), k * 1.047, .55, .13, .5, 1.3, lin('#2F8A2C'), lin('#58B53A'), nu=3, puff=.2, sway=0)
    s.tube([(0, 0, .66), (.03, 0, .86), (.12, 0, 1.0)], [.07, .05, .05], lin('#4F8A2C'), 6); s.w = [0.] * n + [1.] * (len(s.v) - n); o = s.done(far=.5); o['uv'][:n, 0] = 1 - .5 * np.exp(-((1 - o['p'][:n, 2] / .8).clip(0) / .16) ** 2) * (np.hypot(o['p'][:n, 0], o['p'][:n, 1]) < .55); return o


KINDS = dict(lettuce=lettuce, berry=berry, tomato=tomato, tree=tree, sprout=sprout, crop=crop)
