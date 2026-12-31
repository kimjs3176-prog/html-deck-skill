// 색의 방(spaces)의 계산.   c++ -O3 -march=native -fopenmp -o sim sim.cpp
//   ./sim balls 작업폴더          공 130개가 천장에서 쏟아져 쌓이는 움직임 → balls.i16 (공마다 반지름, 그다음 장면마다 x y z)
//   ./sim caustics 작업폴더       물결에 꺾인 빛이 모이는 무늬, 이음매 없이 되풀이되는 16장면 → caustics.u8 (4×4칸, 칸 256)
//   ./sim denoise 작업폴더 방 크기   라이트맵의 잡티 지우기(같은 면·가까운 자리끼리만) → clean{방}.f32
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
using namespace std;
struct Rng { uint64_t s; double operator()() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return (s >> 11) * (1. / 9007199254740992.); } };
static void put(const string &f, const void *p, size_t n) { FILE *o = fopen(f.c_str(), "wb"); fwrite(p, 1, n, o); fclose(o); }

// 공: 위치 기반 방식(매우 잘게 나눈 걸음 + 겹침 풀기). 못의 턱·벽·바닥과 부딪친다. 방 가운데가 원점, z 위
static void balls(const string &S) {
  const int N = 130, F = 80, SUB = 48; const double DT = 1. / 20 / SUB, G = 9.8; struct B { double p[3], v[3], q[3], r, t; }; vector<B> b(N); Rng R{0x2545F4914F6CDD1Dull};
  for (int i = 0; i < N; i++) { auto &o = b[i]; o.r = i < 9 ? .66 + .2 * R() : .27 + .24 * R(); int k = i < 9 ? i : (i - 9) % 16, g = i < 9 ? 3 : 4; double w = i < 9 ? 1.8 : 1.2; o.t = i < 9 ? 0 : .30 + (i - 9) / 16 * .17 + R() * .02; o.p[0] = 1.75 + (k % g) * w + (R() - .5) * .1; o.p[1] = 1.75 + (k / g) * w + (R() - .5) * .1; o.p[2] = 9.6; o.v[0] = (R() - .5); o.v[1] = (R() - .5); o.v[2] = -6; }
  // 못: x,y 0.9..7, 턱은 0.4..0.9 · 높이 1.1
  auto wall = [&](B &o) {
    auto push = [&](int a, double lim, int s) { if ((o.p[a] - lim) * s < o.r) o.p[a] = lim + s * o.r; };
    push(0, 7, -1); push(1, 7, -1); push(0, -7, 1); push(1, -7, 1); bool in = o.p[0] > .65 && o.p[1] > .65; push(2, in ? .06 : 0, 1);
    for (int a = 0; a < 2; a++) { if (o.p[1 - a] < .4 - o.r) continue; double cx = clamp(o.p[a], .4, .9), cz = min(o.p[2], 1.1), dx = o.p[a] - cx, dz = o.p[2] - cz, d = sqrt(dx * dx + dz * dz); if (d < 1e-9) { o.p[a] = o.p[a] > .65 ? .9 + o.r : .4 - o.r; continue; } if (d < o.r) { o.p[a] = cx + dx / d * o.r; o.p[2] = cz + dz / d * o.r; } }
  };
  vector<int16_t> out; for (auto &o : b) out.push_back(int16_t(o.r * 1000)); double t = 0;
  for (int f = 0; f < F; f++) {
    for (auto &o : b) for (int a = 0; a < 3; a++) out.push_back(int16_t(clamp(o.p[a], -30., 30.) * 1000));
    for (int s = 0; s < SUB; s++) { t += DT; for (auto &o : b) { memcpy(o.q, o.p, sizeof o.p); if (t < o.t) continue; o.v[2] -= G * DT; for (int a = 0; a < 3; a++) o.p[a] += o.v[a] * DT; }
      for (int it = 0; it < 3; it++) { for (int i = 0; i < N; i++) { if (t < b[i].t) continue; for (int j = i + 1; j < N; j++) { if (t < b[j].t) continue; double d[3], l = 0, m = b[i].r + b[j].r; for (int a = 0; a < 3; a++) { d[a] = b[j].p[a] - b[i].p[a]; l += d[a] * d[a]; } if (l >= m * m || l < 1e-12) continue; l = sqrt(l); double wi = pow(b[j].r, 3), wj = pow(b[i].r, 3), k = (m - l) / l / (wi + wj); for (int a = 0; a < 3; a++) { b[i].p[a] -= d[a] * k * wi; b[j].p[a] += d[a] * k * wj; } } } for (auto &o : b) if (t >= o.t) wall(o); }
      double damp = t > 2.6 ? .985 : .9985; for (auto &o : b) if (t >= o.t) { double sp = 0, was = sqrt(o.v[0] * o.v[0] + o.v[1] * o.v[1] + o.v[2] * o.v[2]); for (int a = 0; a < 3; a++) { double nv = (o.p[a] - o.q[a]) / DT; if (a == 2 && nv > 0 && o.v[2] < -1.5) nv = min(nv, -o.v[2] * .45); o.v[a] = nv * damp; sp += o.v[a] * o.v[a]; } if (sp > was * was && sp > .16) { double k = max(was, .4) / sqrt(sp); for (int a = 0; a < 3; a++) o.v[a] *= k; } if (sp < 4e-4 && t > 3) for (int a = 0; a < 3; a++) { o.p[a] = o.q[a]; o.v[a] = 0; } } }
  }
  put(S + "/balls.i16", out.data(), out.size() * 2); int in = 0; double mv = 0; for (auto &o : b) { in += o.p[0] > .65 && o.p[1] > .65; mv = max(mv, sqrt(o.v[0] * o.v[0] + o.v[1] * o.v[1] + o.v[2] * o.v[2])); } printf("공 %d개 중 못 안 %d, 끝 빠르기 최대 %.3f\n", N, in, mv);
}

static void caustics(const string &S) {
  const int N = 256, F = 16, Q = 1600; struct W { int x, y, k; double p, a; }; vector<W> w; Rng R{88172645463325252ull};
  for (int i = 0; i < 26; i++) { double k = 2 + R() * 6, a = R() * 2 * M_PI; W o{int(lround(k * cos(a))), int(lround(k * sin(a))), 1 + int(R() * 2), R() * 2 * M_PI, 0}; double l = hypot(o.x, o.y); if (l < 1) continue; o.a = .0125 / pow(l, 1.55); w.push_back(o); }
  vector<uint8_t> out(N * N * F);
#pragma omp parallel for
  for (int f = 0; f < F; f++) { vector<double> A(N * N, 0.);
    for (int j = 0; j < Q; j++) for (int i = 0; i < Q; i++) { double u = (i + .5) / Q, v = (j + .5) / Q, gx = 0, gy = 0; for (auto &o : w) { double c = cos(2 * M_PI * (o.x * u + o.y * v + double(o.k * f) / F) + o.p) * o.a * 2 * M_PI; gx += c * o.x; gy += c * o.y; }
        for (int c = 0; c < 1; c++) { double x = (u - gx * .30) * N, y = (v - gy * .30) * N; x -= floor(x / N) * N; y -= floor(y / N) * N; int X = x, Y = y; double a = x - X, b = y - Y; X %= N; Y %= N; int X1 = (X + 1) % N, Y1 = (Y + 1) % N; A[Y * N + X] += (1 - a) * (1 - b); A[Y * N + X1] += a * (1 - b); A[Y1 * N + X] += (1 - a) * b; A[Y1 * N + X1] += a * b; } }
    double k = double(N) * N / (double(Q) * Q); for (int j = 0; j < N; j++) for (int i = 0; i < N; i++) out[((f / 4) * N + j) * 4 * N + (f % 4) * N + i] = uint8_t(clamp(pow(A[j * N + i] * k / 6, .6), 0., 1.) * 255); }
  put(S + "/caustics.u8", out.data(), out.size()); puts("물빛 끝");
}

static void denoise(const string &S, const string &id, int N) {
  auto get = [&](const char *k) { vector<float> v(size_t(N) * N * 4); FILE *f = fopen((S + "/" + k + id + ".f32").c_str(), "rb"); if (!f || fread(v.data(), 4, v.size(), f) != v.size()) { printf("%s%s 없음\n", k, id.c_str()); exit(1); } fclose(f); return v; };
  auto L = get("light"), P = get("pos"), M = get("nor"); size_t n = size_t(N) * N; vector<char> ok(n); for (size_t p = 0; p < n; p++) ok[p] = M[p * 4 + 3] > .5 && L[p * 4 + 3] > .5 && isfinite(L[p * 4] + L[p * 4 + 1] + L[p * 4 + 2]) && isfinite(M[p * 4] + M[p * 4 + 1] + M[p * 4 + 2]) && isfinite(P[p * 4] + P[p * 4 + 1] + P[p * 4 + 2]);
  // 한 점만 튀는 밝은 점: 둘레 값의 최대로 누름
  vector<float> A = L; for (int y = 1; y < N - 1; y++) for (int x = 1; x < N - 1; x++) { size_t p = size_t(y) * N + x; if (!ok[p]) continue; for (int c = 0; c < 3; c++) { vector<float> v; for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) if ((i || j) && ok[p + j * N + i]) v.push_back(L[(p + j * N + i) * 4 + c]); if (v.size() > 3) { sort(v.begin(), v.end()); A[p * 4 + c] = clamp(L[p * 4 + c], v[1], v[v.size() - 2]); } } }
  vector<float> B = A;
  for (int it = 0; it < 5; it++) { int st = 1 << it; double sg = .42 / (1 + it * .55);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) { size_t p = size_t(y) * N + x; if (!ok[p]) continue; double s[3] = {0, 0, 0}, W = 0, lp = A[p * 4] + A[p * 4 + 1] + A[p * 4 + 2];
      for (int j = -2; j < 3; j++) for (int i = -2; i < 3; i++) { int u = x + i * st, v = y + j * st; if (u < 0 || v < 0 || u >= N || v >= N) continue; size_t q = size_t(v) * N + u; if (!ok[q]) continue; double nd = 0, pd = 0; for (int c = 0; c < 3; c++) { nd += (M[p * 4 + c] - .5) * (M[q * 4 + c] - .5) * 4; double e = P[p * 4 + c] - P[q * 4 + c]; pd += e * e; } if (nd < .9 && (i || j)) continue;
        double lq = A[q * 4] + A[q * 4 + 1] + A[q * 4 + 2], dl = (lp - lq) / (sg * (.25 + .5 * (lp + lq))); static const double k5[3] = {.375, .25, .0625}; double w = k5[abs(i)] * k5[abs(j)] * exp(-dl * dl - pd * 1.2); W += w; for (int c = 0; c < 3; c++) s[c] += w * A[q * 4 + c]; }
      for (int c = 0; c < 3; c++) B[p * 4 + c] = s[c] / W; }
    A = B; }
  // 빈 곳을 가까운 색으로 채워 이음매가 비치지 않게
  for (int it = 0; it < 24; it++) { auto o2 = ok; for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) { size_t p = size_t(y) * N + x; if (ok[p]) continue; double s[3] = {0, 0, 0}; int k = 0; for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) { int u = x + i, v = y + j; if (u < 0 || v < 0 || u >= N || v >= N || !ok[size_t(v) * N + u]) continue; k++; for (int c = 0; c < 3; c++) s[c] += A[(size_t(v) * N + u) * 4 + c]; } if (k) { for (int c = 0; c < 3; c++) A[p * 4 + c] = s[c] / k; o2[p] = 1; } } ok = o2; }
  double m[3] = {0, 0, 0}; size_t k = 0; for (size_t p = 0; p < n; p++) if (ok[p]) { k++; for (int c = 0; c < 3; c++) m[c] += A[p * 4 + c]; } else for (int c = 0; c < 3; c++) A[p * 4 + c] = -1; for (size_t p = 0; p < n; p++) if (A[p * 4] < 0) for (int c = 0; c < 3; c++) A[p * 4 + c] = m[c] / k;
  put(S + "/clean" + id + ".f32", A.data(), A.size() * 4); printf("방 %s 평균 빛 %.2f %.2f %.2f\n", id.c_str(), m[0] / k, m[1] / k, m[2] / k);
}
int main(int n, char **a) { if (n < 3) return 1; string k = a[1]; if (k == "balls") balls(a[2]); else if (k == "caustics") caustics(a[2]); else if (k == "denoise" && n > 4) denoise(a[2], a[3], atoi(a[4])); }
