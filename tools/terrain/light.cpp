// 산과 호수: 땅이 받는 빛을 미리 계산한다.   c++ -O3 -march=native -fopenmp -o light light.cpp && ./light 작업폴더
// 들어감  h2.f32 (2048×2048 높이, bake.py 가 씀)
// 나옴    sky.f32 (1024×1024) 하늘빛이 드는 양 + 맞은편 산이 되비추는 빛 · hor.u8 (2048×2048) 해가 지나는 방위 16곳의 산마루 높이각(4×4칸)
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>
using namespace std;
const int N = 2048; const double SZ = 1200, C = SZ / N;
static vector<float> h(size_t(N) * N);
static float at(double x, double z) { x = clamp(x, 0., N - 1.001); z = clamp(z, 0., N - 1.001); int i = x, j = z; double a = x - i, b = z - j; size_t p = size_t(j) * N + i; return (h[p] * (1 - a) + h[p + 1] * a) * (1 - b) + (h[p + N] * (1 - a) + h[p + N + 1] * a) * b; }
// (x,z) 에서 방위 (dx,dz) 로 보이는 가장 높은 산마루의 기울기. 어디였는지도 돌려준다
static double horizon(double x, double z, double dx, double dz, double from, double top, double *hx = nullptr, double *hz = nullptr) {
  double y = at(x, z) + .15, m = -1; for (double t = from; t < 760 / C; t += max(1., t * .022)) { double u = x + dx * t, v = z + dz * t; if (u < 0 || v < 0 || u >= N - 1 || v >= N - 1 || m * t * C > top - y) break;
    double s = (at(u, v) - y) / (t * C); if (s > m) { m = s; if (hx) { *hx = u; *hz = v; } } } return m; }
int main(int n, char **a) {
  string S = n > 1 ? a[1] : "."; FILE *f = fopen((S + "/h2.f32").c_str(), "rb"); if (!f || fread(h.data(), 4, h.size(), f) != h.size()) { puts("h2.f32 없음"); return 1; } fclose(f);
  double top = *max_element(h.begin(), h.end()); const int M = 1024, A = 48; vector<float> V(size_t(M) * M), E(V.size()), snow(V.size());
  vector<int> hit(V.size() * A, -1); vector<float> hs(V.size() * A);
#pragma omp parallel for schedule(dynamic, 8)
  for (int j = 0; j < M; j++) for (int i = 0; i < M; i++) {
    size_t p = size_t(j) * M + i; double x = i * 2 + .5, z = j * 2 + .5, gx = (at(x + 2, z) - at(x - 2, z)) / (4 * C), gz = (at(x, z + 2) - at(x, z - 2)) / (4 * C), l = 1 / sqrt(1 + gx * gx + gz * gz), s = 0, w = 0;
    snow[p] = clamp((double(at(x, z)) - 70) / 50, 0., 1.);
    for (int k = 0; k < A; k++) { double t = (k + ((i * 7 + j * 13) % 8) / 8.) / A * 2 * M_PI, cx = cos(t), cz = sin(t), hx = 0, hz = 0, q = max(0., horizon(x, z, cx, cz, 1.2, top, &hx, &hz)), e = atan(q);
      double nh = -(gx * cx + gz * cz) * l, full = 0, part = 0;      // 땅이 기운 쪽을 더 무겁게(코사인) 하늘 조각을 더한다
      for (int r = 0; r < 8; r++) { double el = (r + .5) / 8 * M_PI / 2, c = max(0., nh * cos(el) + l * sin(el)) * cos(el); full += c; if (el > e) part += c * clamp((el - e) / .2, 0., 1.); else if (hx) hs[p * A + k] += c; }
      s += part; w += max(full, 0.); if (q > 0) hit[p * A + k] = min(M - 1, int(hz / 2)) * M + min(M - 1, int(hx / 2)); }
    V[p] = s / (A * 2.55); for (int k = 0; k < A; k++) hs[p * A + k] /= A * 2.55;
  }
  E = V; for (int b = 0; b < 3; b++) { vector<float> O(V.size());      // 되비치는 빛 세 번
#pragma omp parallel for
    for (size_t p = 0; p < V.size(); p++) { double s = V[p]; for (int k = 0; k < A; k++) if (hit[p * A + k] >= 0) { int q = hit[p * A + k]; s += hs[p * A + k] * E[q] * (.24 + .5 * snow[q]); } O[p] = s; } E = O; }
  f = fopen((S + "/sky.f32").c_str(), "wb"); fwrite(E.data(), 4, E.size(), f); fclose(f);
  const int K = 512; vector<uint8_t> o(size_t(4 * K) * 4 * K);
#pragma omp parallel for collapse(2) schedule(dynamic, 16)
  for (int k = 0; k < 16; k++) for (int j = 0; j < K; j++) for (int i = 0; i < K; i++) { double s = 0;
    for (int q = 0; q < 4; q++) { double az = (-90 + 14.4 * k) * M_PI / 180; s += atan(max(0., horizon((i + .25 + .5 * (q & 1)) * 4, (j + .25 + .5 * (q >> 1)) * 4, sin(az), -cos(az), 4., top))); }
    o[(size_t(k / 4) * K + j) * 4 * K + (k % 4) * K + i] = uint8_t(min(1., s / 4 / 1.2) * 255 + .5); }
  f = fopen((S + "/hor.u8").c_str(), "wb"); fwrite(o.data(), 1, o.size(), f); fclose(f); puts("빛 계산 끝");
}
