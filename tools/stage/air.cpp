// 3D 무대(stage)의 셈: 구운 빛 그림의 잡티 지우기, 그리고 홀 안 공기에 빛이 얼마나 닿는지(기둥 그늘이 진 빛줄기)
//   c++ -O3 -march=native -fopenmp -o air air.cpp
//   ./air denoise <작업 폴더> 2048     light·pos·nor.f32 → clean.f32
//   ./air volume  <작업 폴더>          map.txt → vol.u8 (40×20×160 칸, 색 셋, 제곱근으로 담음) · vol.txt (가장 밝은 값)
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
using namespace std;
struct V { double x, y, z; };
static V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static V operator*(V a, double k) { return {a.x * k, a.y * k, a.z * k}; }
static double dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static V unit(V a) { return a * (1 / sqrt(dot(a, a))); }
struct Box { double a[6]; };
struct Cyl { double x, y, r, z0, z1; };
struct Ball { V c; double r; };
struct Light { V p, d, u, v; double w, h, c[3], e; int round; };
static vector<Box> boxes; static vector<Cyl> cyls; static vector<Ball> balls; static vector<Light> lights; static double HX0, HX1, HY0, HY1, HH;
static void put(const string &f, const void *p, size_t n) { FILE *o = fopen(f.c_str(), "wb"); fwrite(p, 1, n, o); fclose(o); }

static void readMap(const string &S) {
  FILE *f = fopen((S + "/map.txt").c_str(), "r"); if (!f) { puts("map.txt 없음 — hall.py 를 먼저"); exit(1); } char k[16];
  while (fscanf(f, "%15s", k) == 1) { string s = k;
    if (s == "hall") { if (fscanf(f, "%lf%lf%lf%lf%lf", &HX0, &HX1, &HY0, &HY1, &HH) != 5) exit(1); }
    else if (s == "box") { Box b; for (double &q : b.a) if (fscanf(f, "%lf", &q) != 1) exit(1); boxes.push_back(b); }
    else if (s == "cyl") { Cyl c; if (fscanf(f, "%lf%lf%lf%lf%lf", &c.x, &c.y, &c.r, &c.z0, &c.z1) != 5) exit(1); cyls.push_back(c); }
    else if (s == "ball") { Ball b; if (fscanf(f, "%lf%lf%lf%lf", &b.c.x, &b.c.y, &b.c.z, &b.r) != 4) exit(1); balls.push_back(b); }
    else if (s == "light") { Light l; if (fscanf(f, "%lf%lf%lf%lf%lf%lf%lf%lf%lf%lf%lf%lf%d", &l.p.x, &l.p.y, &l.p.z, &l.d.x, &l.d.y, &l.d.z, &l.w, &l.h, &l.c[0], &l.c[1], &l.c[2], &l.e, &l.round) != 13) exit(1);
      V up = fabs(l.d.z) < .5 ? V{0, 0, 1} : V{0, 1, 0}; l.u = unit(cross(up, l.d)); l.v = cross(l.d, l.u); lights.push_back(l); } }
  fclose(f);
}
// a 에서 b 까지 가는 길이 막혔는가
static bool blocked(V a, V b) {
  V d = b - a;
  for (auto &q : boxes) { double t0 = 0, t1 = 1; bool hit = true; const double o[3] = {a.x, a.y, a.z}, e[3] = {d.x, d.y, d.z};
    for (int k = 0; k < 3 && hit; k++) { if (fabs(e[k]) < 1e-12) { if (o[k] < q.a[k * 2] || o[k] > q.a[k * 2 + 1]) hit = false; continue; } double u = (q.a[k * 2] - o[k]) / e[k], v = (q.a[k * 2 + 1] - o[k]) / e[k]; if (u > v) swap(u, v); t0 = max(t0, u); t1 = min(t1, v); if (t0 > t1) hit = false; }
    if (hit) return true; }
  for (auto &c : cyls) { double ox = a.x - c.x, oy = a.y - c.y, A = d.x * d.x + d.y * d.y, B = 2 * (ox * d.x + oy * d.y), C = ox * ox + oy * oy - c.r * c.r, D = B * B - 4 * A * C; if (A < 1e-12 || D < 0) continue;
    double s = sqrt(D), t0 = max(0., (-B - s) / (2 * A)), t1 = min(1., (-B + s) / (2 * A)); if (t0 > t1) continue; double z0 = a.z + d.z * t0, z1 = a.z + d.z * t1; if (max(z0, z1) < c.z0 || min(z0, z1) > c.z1) continue; return true; }
  for (auto &s : balls) { V o = a - s.c; double A = dot(d, d), B = 2 * dot(o, d), C = dot(o, o) - s.r * s.r, D = B * B - 4 * A * C; if (D < 0) continue; double q = sqrt(D), t0 = (-B - q) / (2 * A), t1 = (-B + q) / (2 * A); if (t1 > 0 && t0 < 1) return true; }
  return false;
}
static void volume(const string &S) {
  readMap(S); const int NX = 40, NZ = 20, NY = 160, Q = 9; vector<float> A(size_t(NX) * NZ * NY * 3);
#pragma omp parallel for schedule(dynamic, 2)
  for (int j = 0; j < NY; j++) for (int k = 0; k < NZ; k++) for (int i = 0; i < NX; i++) {
    V p = {HX0 + (i + .5) / NX * (HX1 - HX0), HY0 + (j + .5) / NY * (HY1 - HY0), (k + .5) / NZ * HH}; double c[3] = {0, 0, 0};
    for (auto &l : lights) { double s = 0;
      for (int a = 0; a < Q; a++) for (int b = 0; b < Q; b++) { double u = (a + .5) / Q - .5, v = (b + .5) / Q - .5; if (l.round && u * u + v * v > .25) continue;
        V q = l.p + l.u * (u * l.w) + l.v * (v * l.h), e = q - p; double d2 = dot(e, e), co = -dot(e, l.d) / sqrt(d2); if (co <= 0 || blocked(p, q - l.d * -.02)) continue; s += co / max(d2, 1.4); }
      s *= l.e * l.w * l.h / (Q * Q); for (int m = 0; m < 3; m++) c[m] += s * l.c[m]; }
    size_t o = ((size_t(j) * NZ + k) * NX + i) * 3; for (int m = 0; m < 3; m++) A[o + m] = c[m]; }
  vector<float> v(A); nth_element(v.begin(), v.begin() + size_t(v.size() * .998), v.end()); double top = v[size_t(v.size() * .998)]; vector<uint8_t> out(A.size());
  for (size_t i = 0; i < A.size(); i++) out[i] = uint8_t(sqrt(min(1., A[i] / top)) * 255 + .5);
  put(S + "/vol.u8", out.data(), out.size()); FILE *f = fopen((S + "/vol.txt").c_str(), "w"); fprintf(f, "%d %d %d %.4f\n", NX, NZ, NY, top); fclose(f); printf("공기의 빛 %d×%d×%d, 가장 밝은 값 %.3f\n", NX, NZ, NY, top);
}
static void denoise(const string &S, int N) {
  auto get = [&](const char *k) { vector<float> v(size_t(N) * N * 4); FILE *f = fopen((S + "/" + k + ".f32").c_str(), "rb"); if (!f || fread(v.data(), 4, v.size(), f) != v.size()) { printf("%s 없음\n", k); exit(1); } fclose(f); return v; };
  auto L = get("light"), P = get("pos"), M = get("nor"); size_t n = size_t(N) * N; vector<char> ok(n);
  for (size_t p = 0; p < n; p++) ok[p] = M[p * 4 + 3] > .5 && L[p * 4 + 3] > .5 && isfinite(L[p * 4] + L[p * 4 + 1] + L[p * 4 + 2]) && isfinite(M[p * 4] + M[p * 4 + 1] + M[p * 4 + 2]) && isfinite(P[p * 4] + P[p * 4 + 1] + P[p * 4 + 2]);
  vector<float> A = L;      // 한 점만 튀는 밝은 점은 둘레 값 안으로 누름
  for (int y = 1; y < N - 1; y++) for (int x = 1; x < N - 1; x++) { size_t p = size_t(y) * N + x; if (!ok[p]) continue; for (int c = 0; c < 3; c++) { vector<float> v; for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) if ((i || j) && ok[p + j * N + i]) v.push_back(L[(p + j * N + i) * 4 + c]); if (v.size() > 3) { sort(v.begin(), v.end()); A[p * 4 + c] = clamp(L[p * 4 + c], v[1], v[v.size() - 2]); } } }
  vector<float> B = A;      // 같은 면, 가까운 자리, 비슷한 밝기끼리만 섞는다(그늘의 가장자리는 남김)
  for (int it = 0; it < 5; it++) { int st = 1 << it; double sg = .42 / (1 + it * .55);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) { size_t p = size_t(y) * N + x; if (!ok[p]) continue; double s[3] = {0, 0, 0}, W = 0, lp = A[p * 4] + A[p * 4 + 1] + A[p * 4 + 2];
      for (int j = -2; j < 3; j++) for (int i = -2; i < 3; i++) { int u = x + i * st, v = y + j * st; if (u < 0 || v < 0 || u >= N || v >= N) continue; size_t q = size_t(v) * N + u; if (!ok[q]) continue; double nd = 0, pd = 0; for (int c = 0; c < 3; c++) { nd += (M[p * 4 + c] - .5) * (M[q * 4 + c] - .5) * 4; double e = P[p * 4 + c] - P[q * 4 + c]; pd += e * e; } if (nd < .9 && (i || j)) continue;
        double lq = A[q * 4] + A[q * 4 + 1] + A[q * 4 + 2], dl = (lp - lq) / (sg * (.25 + .5 * (lp + lq))); static const double k5[3] = {.375, .25, .0625}; double w = k5[abs(i)] * k5[abs(j)] * exp(-dl * dl - pd * 1.2); W += w; for (int c = 0; c < 3; c++) s[c] += w * A[q * 4 + c]; }
      for (int c = 0; c < 3; c++) B[p * 4 + c] = s[c] / W; }
    A = B; }
  for (int it = 0; it < 24; it++) { auto o2 = ok;      // 빈 곳을 가까운 색으로 채워 이음매가 비치지 않게
    for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) { size_t p = size_t(y) * N + x; if (ok[p]) continue; double s[3] = {0, 0, 0}; int k = 0; for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) { int u = x + i, v = y + j; if (u < 0 || v < 0 || u >= N || v >= N || !ok[size_t(v) * N + u]) continue; k++; for (int c = 0; c < 3; c++) s[c] += A[(size_t(v) * N + u) * 4 + c]; } if (k) { for (int c = 0; c < 3; c++) A[p * 4 + c] = s[c] / k; o2[p] = 1; } } ok = o2; }
  double m[3] = {0, 0, 0}; size_t k = 0; for (size_t p = 0; p < n; p++) if (ok[p]) { k++; for (int c = 0; c < 3; c++) m[c] += A[p * 4 + c]; } else for (int c = 0; c < 3; c++) A[p * 4 + c] = -1;
  for (size_t p = 0; p < n; p++) if (A[p * 4] < 0) for (int c = 0; c < 3; c++) A[p * 4 + c] = m[c] / k;
  put(S + "/clean.f32", A.data(), A.size() * 4); printf("평균 빛 %.3f %.3f %.3f\n", m[0] / k, m[1] / k, m[2] / k);
}
int main(int n, char **a) { if (n < 3) return 1; string k = a[1]; if (k == "volume") volume(a[2]); else if (k == "denoise" && n > 3) denoise(a[2], atoi(a[3])); }
