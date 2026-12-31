// 행성 항해(voyage)의 소재를 계산한다: 가스 행성의 흐름, 구름 낀 바다 행성, 운석 구덩이 행성, 나선 은하
//   c++ -O3 -march=native -fopenmp -o planets planets.cpp && ./planets 작업폴더
// 나오는 파일: k0.u8 k1.u8 k2.u8 (2048×4096 회색, 네 칸: 밝기·구름·기울기x·기울기y), galaxy.f32 (1600×1600×3)
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>
using namespace std;
struct V { double x, y, z; };
static V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static V operator*(V a, double k) { return {a.x * k, a.y * k, a.z * k}; }
static double dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static V norm(V a) { return a * (1 / sqrt(dot(a, a) + 1e-30)); }
static double sm(double a, double b, double v) { v = clamp((v - a) / (b - a), 0., 1.); return v * v * (3 - 2 * v); }
static double mix(double a, double b, double k) { return a + (b - a) * k; }

static uint32_t h3(int x, int y, int z) { uint32_t h = x * 374761393u + y * 668265263u + z * 2147483647u; h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16; h *= 2246822519u; return h ^ (h >> 13); }
static double grad(uint32_t h, double x, double y, double z) { h &= 15; double u = h < 8 ? x : y, v = h < 4 ? y : (h == 12 || h == 14 ? x : z); return (h & 1 ? -u : u) + (h & 2 ? -v : v); }
static double noise(V p) {
  int X = floor(p.x), Y = floor(p.y), Z = floor(p.z); double x = p.x - X, y = p.y - Y, z = p.z - Z;
  auto f = [](double t) { return t * t * t * (t * (t * 6 - 15) + 10); }; double u = f(x), v = f(y), w = f(z);
  auto g = [&](int i, int j, int k) { return grad(h3(X + i, Y + j, Z + k), x - i, y - j, z - k); };
  return mix(mix(mix(g(0, 0, 0), g(1, 0, 0), u), mix(g(0, 1, 0), g(1, 1, 0), u), v), mix(mix(g(0, 0, 1), g(1, 0, 1), u), mix(g(0, 1, 1), g(1, 1, 1), u), v), w);
}
static double fbm(V p, int o, double gain = .5) { double s = 0, a = 1, n = 0; for (int i = 0; i < o; i++) { s += a * noise(p); n += a; a *= gain; p = p * 2.03 + V{13.7, 7.1, 3.3}; } return s / n * 1.6; }
static double ridge(V p, int o) { double s = 0, a = 1, n = 0, w = 1; for (int i = 0; i < o; i++) { double r = 1 - fabs(noise(p) * 1.6); r = max(r, 0.); r *= r; s += a * r * w; w = clamp(r * 1.6, 0., 1.); n += a; a *= .5; p = p * 2.05 + V{5.2, 9.1, 1.7}; } return s / n; }

struct Rng { uint64_t s; double operator()() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return (s >> 11) * (1. / 9007199254740992.); } };
static V onSphere(Rng &r) { double z = r() * 2 - 1, a = r() * 2 * M_PI, q = sqrt(1 - z * z); return {q * cos(a), z, q * sin(a)}; }

const int W = 2048, H = 1024, VW = 2048, VH = 1024;
static V dirOf(double i, double j, int w, int h) { double lo = i / w * 2 * M_PI, la = M_PI / 2 - j / h * M_PI; return {cos(la) * cos(lo), sin(la), cos(la) * sin(lo)}; }
static void uvOf(V p, double &i, double &j, int w, int h) { double lo = atan2(p.z, p.x); if (lo < 0) lo += 2 * M_PI; i = lo / (2 * M_PI) * w; j = (M_PI / 2 - asin(clamp(p.y, -1., 1.))) / M_PI * h; }

// 구면 위의 흐름: 위도별 제트 + 소용돌이(흐름 함수의 회전이라 새거나 모이지 않는다)
struct Flow {
  vector<V> v = vector<V>(VW * (VH + 1));
  template <class P> void make(P psi) {
#pragma omp parallel for schedule(dynamic, 8)
    for (int j = 0; j <= VH; j++) for (int i = 0; i < VW; i++) {
      V n = dirOf(i, j, VW, VH); const double e = 2e-3; double c = psi(n);
      V g{(psi(norm(n + V{e, 0, 0})) - c) / e, (psi(norm(n + V{0, e, 0})) - c) / e, (psi(norm(n + V{0, 0, e})) - c) / e};
      v[j * VW + i] = cross(n, g);
    }
  }
  V at(V p) const { double i, j; uvOf(p, i, j, VW, VH); int a = int(i) % VW, b = min(int(j), VH - 1); double u = i - floor(i), w = j - b; int c = (a + 1) % VW;
    return (v[b * VW + a] * (1 - u) + v[b * VW + c] * u) * (1 - w) + (v[(b + 1) * VW + a] * (1 - u) + v[(b + 1) * VW + c] * u) * w; }
  // 지금 이 자리에 온 공기가 처음에 어디 있었는지 거슬러 올라간다
  V back(V p, int n, double dt) const { for (int k = 0; k < n; k++) { V m = norm(p - at(p) * (dt * .5)); p = norm(p - at(m) * dt); } return p; }
};
struct Vortex { V c; double r, s; };
static double swirl(const vector<Vortex> &L, V n) { double s = 0; for (auto &o : L) { double d = 1 - dot(n, o.c), q = d / (o.r * o.r * .5); if (q < 12) s += o.s * o.r * o.r * exp(-q); } return s; }

typedef vector<float> Map;
static void save(const string &f, const Map &tone, const Map &cloud, const Map &hgt, double k) {
  vector<uint8_t> o(size_t(W) * H * 4); auto q = [](double v) { return uint8_t(clamp(v, 0., 1.) * 255 + .5); };
  for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) {
    size_t p = size_t(j) * W + i; double c = max(cos((.5 - (j + .5) / H) * M_PI), .08);
    double gx = hgt.empty() ? 0 : (hgt[size_t(j) * W + (i + 1) % W] - hgt[size_t(j) * W + (i + W - 1) % W]) / c;
    double gy = hgt.empty() ? 0 : hgt[size_t(min(j + 1, H - 1)) * W + i] - hgt[size_t(max(j - 1, 0)) * W + i];
    auto s = [&](double g) { g *= k; return .5 + .5 * g / sqrt(1 + g * g); };
    o[p] = q(tone[p]); o[p + size_t(W) * H] = q(cloud[p]); o[p + size_t(W) * H * 2] = q(s(gx)); o[p + size_t(W) * H * 3] = q(s(gy));
  }
  FILE *fp = fopen(f.c_str(), "wb"); fwrite(o.data(), 1, o.size(), fp); fclose(fp); printf("%s\n", f.c_str());
}
// 흐름을 거슬러 올라간 무늬는 아주 가늘어지므로 점 하나를 네 번 나눠 재어 평균 낸다
template <class F> static void each4(Map &t, Map &c, F f) {
#pragma omp parallel for schedule(dynamic, 4)
  for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) { double a = 0, b = 0; for (int k = 0; k < 4; k++) { double x = 0, y = 0; f(dirOf(i + .25 + .5 * (k & 1), j + .25 + .5 * (k >> 1), W, H), x, y); a += x; b += y; } t[size_t(j) * W + i] = a / 4; c[size_t(j) * W + i] = b / 4; }
}
template <class F> static void each(F f) {
#pragma omp parallel for schedule(dynamic, 4)
  for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) f(size_t(j) * W + i, dirOf(i + .5, j + .5, W, H));
}

static void gas(const string &out) {
  Rng r{88172645463325252ull}; vector<Vortex> L{{norm({.62, -.36, .70}), .20, 1.5}, {norm({-.75, .42, .5}), .11, -1.3}};
  for (int k = 0; k < 46; k++) { V c = onSphere(r); if (fabs(c.y) > .85) continue; L.push_back({c, .025 + .05 * r() * r(), (r() < .5 ? -1 : 1) * (.8 + r())}); }
  auto jet = [](double y) { return .30 * sin(y * 15.) + .16 * sin(y * 27. + 1.1); };
  Flow F; F.make([&](V n) { double e = .55 + .45 * fabs(sin(n.y * 15.)); return jet(n.y) * .16 + (fbm(n * 5.5, 3) * .013 + fbm(n * 12., 2) * .0034) * e + swirl(L, n) * .55; });
  Map t(size_t(W) * H), c(size_t(W) * H);
  each4(t, c, [&](V n, double &T, double &C) {
    V m = F.back(n, 10, .06), o = F.back(m, 20, .06); double y = o.y + fbm(o * 3., 4) * .045;
    double b = .5 + .24 * sin(y * 15. + .6) + .13 * sin(y * 31. + 2.) + .08 * sin(y * 63.) + fbm({o.x * 5, o.y * 26, o.z * 5}, 5) * .17 + fbm(m * 16., 4) * .07;
    double spot = 0; for (int k = 0; k < 2; k++) spot = max(spot, exp(-(1 - dot(o, L[k].c)) / (L[k].r * L[k].r * .22)));
    T = mix(b, .97, spot * .75) * (1 - .30 * sm(.72, 1., fabs(n.y))); C = clamp(.5 + fbm({o.x * 3 + 4, o.y * 11, o.z * 3}, 4) * .5, 0., 1.) * .8 + spot * .5;
  });
  save(out + "/k0.u8", t, c, t, 1.6);
}
static void ocean(const string &out) {
  Rng r{362436069362436069ull}; vector<Vortex> L;
  for (int k = 0; k < 26; k++) { V c = onSphere(r); double a = fabs(c.y); if (a < .16 || a > .86) continue; L.push_back({c, .07 + .10 * r(), (c.y > 0 ? 1. : -1.) * (.9 + .7 * r())}); }
  Flow F; F.make([&](V n) { return -.05 * cos(n.y * 9.) + fbm(n * 3.2, 3) * .035 + fbm(n * 8., 2) * .006 + swirl(L, n) * .75; });
  Map t(size_t(W) * H), c(size_t(W) * H), h(size_t(W) * H);
  each([&](size_t p, V n) {
    V w = n * 1.45 + V{3.1, .4, 8.2}; V q{fbm(w * 1.7, 5), fbm(w * 1.7 + V{9, 2, 4}, 5), fbm(w * 1.7 + V{1, 7, 3}, 5)};
    double e = fbm(w + q * .42, 9, .54) - .09, land = sm(-.004, .012, e), m = ridge(n * 4.2 + q * .5, 8) * sm(.02, .28, e);
    double shelf = exp(-max(-e, 0.) * 22), dry = clamp(.5 + fbm(n * 2.6 + q, 5) * .7 - fabs(n.y) * .3, 0., 1.);
    double ice = sm(.93, .97, fabs(n.y) + fbm(n * 6., 5) * .07);
    // 밝기 0–.45 바다(깊이) · .5–1 땅(마른 정도)
    t[p] = mix(mix(.05 + .06 * fbm(n * 5, 4) + .34 * shelf, .52 + .36 * dry + .14 * (m - .3) , land), .99, ice);
    h[p] = land * (e * .55 + m * .42 + fbm(n * 40., 4) * .03);
  });
  Map u(size_t(W) * H); each4(c, u, [&](V n, double &C, double &) {
    V s = F.back(n, 7, .06), o = F.back(s, 13, .06); double d = fbm(o * V{2.6, 0, 0}.x, 6, .56) + .55 * fbm(s * 7., 6, .6) + .12 * cos(n.y * 14.);
    double wisp = fbm({s.x * 5 + 8, s.y * 17, s.z * 5}, 6, .6), eye = 0; for (auto &v : L) eye = max(eye, exp(-(1 - dot(n, v.c)) / (v.r * v.r * .035)));
    C = clamp(sm(-.02, .72, d) * 1.05 + .28 * sm(.1, .9, wisp), 0., 1.) * (1 - .7 * eye);
  });
  save(out + "/k1.u8", t, c, h, 9.);
}
static void rock(const string &out) {
  Map t(size_t(W) * H), c(size_t(W) * H), h(size_t(W) * H), ray(size_t(W) * H, 0.f);
  each([&](size_t p, V n) { V q{fbm(n * 2, 4), fbm(n * 2 + V{5, 1, 2}, 4), fbm(n * 2 + V{2, 8, 1}, 4)}; h[p] = fbm(n * 1.8 + q * .4, 8) * .10 - .05 * sm(.72, .96, ridge(n * 1.7 + q * .25, 3)) + ridge(n * 7 + q, 6) * .012; });
  // 운석 구덩이: 큰 것부터 작은 것까지 차례로 파고, 두른 턱과 튄 흙을 쌓는다(나중 것이 앞의 것을 지운다)
  Rng r{521288629546311ull}; vector<Vortex> L; for (int k = 0; k < 5200; k++) L.push_back({onSphere(r), min(.17, .0052 * pow(1 - r(), -.62)), r()});
  stable_sort(L.begin(), L.end(), [](const Vortex &a, const Vortex &b) { return a.r > b.r; });
  for (auto &o : L) {
    double R = o.r, reach = R * (R > .03 ? 5. : 2.2), la = asin(o.c.y); int j0 = max(0, int((M_PI / 2 - la - reach) / M_PI * H)), j1 = min(H - 1, int((M_PI / 2 - la + reach) / M_PI * H) + 1);
    double i0, jj; uvOf(o.c, i0, jj, W, H); double cl = 0; int ci = clamp(int(jj), 0, H - 1); cl = h[size_t(ci) * W + int(i0) % W]; double fresh = o.s > .86 ? 1 : 0, seed = o.s * 50;
    V tx = norm(cross(o.c, {.3, .9, .2})), ty = cross(o.c, tx);
#pragma omp parallel for if (R > .02)
    for (int j = j0; j <= j1; j++) {
      double lat = M_PI / 2 - (j + .5) / H * M_PI, cs = cos(lat), half = cs < reach ? M_PI : min(M_PI, asin(min(1., reach / cs)) * 1.05); int w = int(half / (2 * M_PI) * W) + 1; w = min(w, W / 2);
      for (int di = -w; di < w; di++) {
        int i = ((int(i0) + di) % W + W) % W; V n = dirOf(i + .5, j + .5, W, H), d = n - o.c; double x = sqrt(dot(d, d)) / R; if (x > reach / R) continue; size_t p = size_t(j) * W + i;
        double an = atan2(dot(d, ty), dot(d, tx)); x *= 1 + .07 * noise({cos(an) * 1.7 + seed, sin(an) * 1.7, seed}); double dep = R * (R > .05 ? .13 : .22);
        if (x < 1) { double bowl = dep * (R > .05 ? sm(.45, 1., x) - 1 + .35 * exp(-x * x * 40) : x * x - 1); h[p] = mix(cl + bowl + dep * .3 * x * x, h[p], .15 * sm(.6, 1., x)); }
        else h[p] += dep * .32 * exp(-(x - 1) * 4.2);
        if (fresh && R > .012) { double s = pow(max(0., noise({cos(an) * 5 + seed, sin(an) * 5, seed}) + .25), 1.5); ray[p] = max(ray[p], float(exp(-x * .55) * (x < 1.1 ? .6 : s * 1.5))); }
      }
    }
  }
  // 하늘이 얼마나 보이는지(구덩이 안쪽 그늘): 16방향 지평선
  Map ao(size_t(W) * H);
  each([&](size_t p, V n) { int i = p % W, j = p / W; double cs = max(cos((.5 - (j + .5) / H) * M_PI), .1), s = 0; for (int a = 0; a < 16; a++) { double m = 0, cx = cos(a * M_PI / 8), cy = sin(a * M_PI / 8);
      for (double q = 1.5; q < 60; q *= 1.45) { int x = ((int(i + cx * q / cs) % W) + W) % W, y = clamp(int(j + cy * q), 0, H - 1); m = max(m, (h[size_t(y) * W + x] - h[p]) / (q * M_PI / H)); } s += 1 - m / sqrt(1 + m * m); } ao[p] = s / 16; });
  each([&](size_t p, V n) { double a = pow(ao[p], 3.); t[p] = clamp((.46 + fbm(n * 2.4, 6) * .30 + h[p] * .5 + ray[p] * .42) * (.2 + .8 * a), 0., 1.); c[p] = clamp(sm(.1, .6, fbm(n * 1.6 + V{4, 4, 1}, 7)) * .8 + ray[p] * .3, 0., 1.); });
  save(out + "/k2.u8", t, c, h, 85.);
}
static void galaxy(const string &out) {
  const int N = 1600, T = 8; const long M = 26000000; vector<Map> acc(T, Map(size_t(N) * N * 3, 0.f));
#pragma omp parallel for
  for (int t = 0; t < T; t++) { Rng r{0x9E3779B97F4A7C15ull * (t + 3)}; auto g = [&] { return sqrt(-2 * log(1 - r())) * cos(2 * M_PI * r()); };
    for (long k = 0; k < M / T; k++) {
      double R, A, u = r(); float cr, cg, cb; double w = 1;
      if (u < .22) { R = fabs(g()) * .085; A = r() * 2 * M_PI; cr = 1.; cg = .80; cb = .58; }                                              // 가운데 늙은 별
      else { R = -.27 * log(1 - r() * .985); int arm = r() < .7 ? int(r() * 2) : 2 + int(r() * 2); double pull = u < .60 ? .34 : 1.7; R *= 1 + g() * .05; A = arm * M_PI + (arm > 1 ? M_PI / 2 : 0) + log(R / .05 + .4) / .30 + g() * pull * (.55 + .4 * (1 - R));
        double hot = u < .60 ? 1 : 0; V q{R * cos(A) * 5, R * sin(A) * 5, .5}; double cl = fbm(q * 1.1, 6, .6); w = exp(cl * (hot ? 2.6 : 1.1)) * .8;
        cr = mix(.95, .50, hot * min(1., R * 3.2)); cg = mix(.80, .66, hot); cb = mix(.70, 1.1, hot); if (hot && r() < .012) { w *= 14; cr = 1.2; cg = .45; cb = .62; } }                                      // 팔의 젊은 별 · 붉은 성운
      if (R > .98) continue; w *= 1 - sm(.62, .98, R);
      double x = (R * cos(A) * .5 + .5) * N, y = (R * sin(A) * .5 + .5) * N; int i = x, j = y; if (i < 0 || j < 0 || i >= N || j >= N) continue; float *p = &acc[t][(size_t(j) * N + i) * 3]; p[0] += w * cr; p[1] += w * cg; p[2] += w * cb;
    } }
  Map o(size_t(N) * N * 3); double k = double(N) * N / M;
#pragma omp parallel for
  for (int j = 0; j < N; j++) for (int i = 0; i < N; i++) {
    double x = (i + .5) / N * 2 - 1, y = (j + .5) / N * 2 - 1, R = hypot(x, y), A = atan2(y, x), ph = A - log(R / .05 + .4) / .30 + .42; double lane = pow(.5 + .5 * cos(ph * 2), 9) * sm(.04, .14, R) * (1 - sm(.6, .95, R));
    double tau = lane * (.5 + 1.6 * max(0., fbm({x * 9, y * 9, 3}, 6) + .35)) + 1.1 * sm(.2, .8, ridge({x * 3.3, y * 3.3, 7}, 7)) * sm(.05, .3, R); size_t p = (size_t(j) * N + i) * 3;
    for (int c = 0; c < 3; c++) { double s = 0; for (int t = 0; t < T; t++) s += acc[t][p + c]; o[p + c] = s * k * exp(-tau * (c == 0 ? .75 : c == 1 ? 1. : 1.25)); }
  }
  FILE *fp = fopen((out + "/galaxy.f32").c_str(), "wb"); fwrite(o.data(), 4, o.size(), fp); fclose(fp); puts("galaxy");
}
int main(int n, char **a) { string o = n > 1 ? a[1] : "."; string w = n > 2 ? a[2] : "all"; if (w == "all" || w == "gas") gas(o); if (w == "all" || w == "ocean") ocean(o); if (w == "all" || w == "rock") rock(o); if (w == "all" || w == "galaxy") galaxy(o); }
