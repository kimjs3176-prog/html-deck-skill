// 심해 탐험(deep) 소재 셈. 남의 그림을 쓰지 않고 모두 여기서 만든다.  c++ -O3 -fopenmp sea.cpp -o sea && ./sea 나올폴더
//  물빛: 물결을 지난 햇빛 알갱이 수천만 개가 꺾여 바닥에 모이는 자리를 센다(이어 붙는 무늬)
//  바위: 갈라진 결과 패인 자리(높이와 기울기)      산호: 폴립 돌기 · 뇌산호의 구불구불한 골(반응-확산)      부채: 가지가 빈 곳을 찾아 자라는 부채산호
#include <cstdio>
#include <cmath>
#include <vector>
#include <string>
#include <random>
#include <algorithm>
using namespace std; typedef vector<float> F; const float PI = 3.14159265f;
static float h2(int x, int y, int s) { unsigned n = x * 374761393u + y * 668265263u + s * 2147483647u; n = (n ^ (n >> 13)) * 1274126177u; return ((n ^ (n >> 16)) & 0xffffff) / 16777216.f; }
static int wrap(int a, int n) { return ((a % n) + n) % n; }
static float vn(float x, float y, int P, int s) { int i = floorf(x), j = floorf(y); float u = x - i, v = y - j; u = u * u * u * (u * (u * 6 - 15) + 10); v = v * v * v * (v * (v * 6 - 15) + 10); auto g = [&](int a, int b) { return h2(wrap(a, P), wrap(b, P), s); }; return (g(i, j) * (1 - u) + g(i + 1, j) * u) * (1 - v) + (g(i, j + 1) * (1 - u) + g(i + 1, j + 1) * u) * v; }
static void cell(float x, float y, int P, int s, float &a, float &b) { a = b = 9; int i = floorf(x), j = floorf(y); for (int q = -1; q < 2; q++) for (int p = -1; p < 2; p++) { int c = wrap(i + p, P), d = wrap(j + q, P); float X = i + p + .1f + .8f * h2(c, d, s) - x, Y = j + q + .1f + .8f * h2(c, d, s + 7) - y, r = sqrtf(X * X + Y * Y); if (r < a) { b = a; a = r; } else if (r < b) b = r; } }
static void norm(F &f) { float a = 1e9, b = -1e9; for (float v : f) { a = min(a, v); b = max(b, v); } for (float &v : f) v = (v - a) / (b - a); }
static void save(const string &p, int N, const vector<const F *> &c) { FILE *o = fopen(p.c_str(), "wb"); fprintf(o, "P6 %d %d 255\n", N, N); for (int i = 0; i < N * N; i++) for (int k = 0; k < 3; k++) fputc((int)(min(1.f, max(0.f, (*c[k])[i])) * 255 + .5f), o); fclose(o); }

int main(int n, char **v) {
  string D = v[1]; D += "/";
  { /* 물빛 */
    const int N = 512, M = 2600; F a(N * N, 0); mt19937 g(5); uniform_real_distribution<float> U(0, 1); struct W { float x, y, a, p; }; vector<W> w;
    for (int i = 0; i < 46; i++) { float r = 2 + 9 * powf(U(g), 1.3f), t = U(g) * 2 * PI; float x = roundf(r * cosf(t)), y = roundf(r * sinf(t)); float l = hypotf(x, y); if (l < 1) continue; w.push_back({x, y, .0021f / powf(l, 1.05f), U(g) * 2 * PI}); }
    vector<F> part(8, F(N * N, 0));
#pragma omp parallel for num_threads(8)
    for (int k = 0; k < 8; k++) for (int j = k; j < M; j += 8) for (int i = 0; i < M; i++) { float x = (i + .5f) / M, y = (j + .5f) / M, gx = 0, gy = 0; for (auto &q : w) { float c = cosf(2 * PI * (q.x * x + q.y * y) + q.p) * q.a * 2 * PI; gx += c * q.x; gy += c * q.y; }
      float X = (x - gx * .36f) * N - .5f, Y = (y - gy * .36f) * N - .5f; int p = floorf(X), r = floorf(Y); float s = X - p, t = Y - r; auto add = [&](int A, int B, float m) { part[k][wrap(B, N) * N + wrap(A, N)] += m; }; add(p, r, (1 - s) * (1 - t)); add(p + 1, r, s * (1 - t)); add(p, r + 1, (1 - s) * t); add(p + 1, r + 1, s * t); }
    float e = float(M) * M / (N * N); for (auto &f : part) for (int i = 0; i < N * N; i++) a[i] += f[i] / e;
    for (float &x : a) x = powf(min(1.f, x / 5.f), .6f); save(D + "caustic.ppm", N, {&a, &a, &a});
  }
  { /* 바위: 기울기 두 칸 + 높이 */
    const int N = 512; F h(N * N), X(N * N), Y(N * N);
#pragma omp parallel for
    for (int j = 0; j < N; j++) for (int i = 0; i < N; i++) { float x = float(i) / N, y = float(j) / N, wx = x + .05f * (vn(x * 5, y * 5, 5, 3) - .5f), wy = y + .05f * (vn(x * 5, y * 5, 5, 4) - .5f), s = 0, am = .5f; int P = 4; for (int o = 0; o < 7; o++, P *= 2, am *= .52f) s += am * (1 - fabsf(2 * vn(wx * P, wy * P, P, 11 + o) - 1)); float a, b, c, d; cell(wx * 7, wy * 7, 7, 31, a, b); cell(wx * 23, wy * 23, 23, 37, c, d); h[j * N + i] = s * .9f + .28f * min(1.f, (b - a) * 2.2f) - .22f * max(0.f, 1 - c * 2.6f); }
    norm(h); for (int j = 0; j < N; j++) for (int i = 0; i < N; i++) { auto q = [&](int a, int b) { return h[wrap(b, N) * N + wrap(a, N)]; }; X[j * N + i] = .5f + (q(i - 1, j) - q(i + 1, j)) * 2.6f; Y[j * N + i] = .5f + (q(i, j - 1) - q(i, j + 1)) * 2.6f; }
    save(D + "rock.ppm", N, {&X, &Y, &h});
  }
  { /* 산호 겉면: R 폴립, G 뇌산호의 골, B 잔모래 */
    const int N = 512; F p(N * N), s(N * N), A(N * N, 1), B(N * N, 0), a2(N * N), b2(N * N); mt19937 g(9); for (int k = 0; k < 420; k++) { int cx = g() % N, cy = g() % N; for (int j = -4; j < 5; j++) for (int i = -4; i < 5; i++) B[wrap(cy + j, N) * N + wrap(cx + i, N)] = 1; }
    for (int t = 0; t < 9000; t++) {
#pragma omp parallel for
      for (int j = 0; j < N; j++) for (int i = 0; i < N; i++) { int l = wrap(i - 1, N), r = wrap(i + 1, N), u = wrap(j - 1, N), d = wrap(j + 1, N), c = j * N + i; auto L = [&](F &f) { return .2f * (f[j * N + l] + f[j * N + r] + f[u * N + i] + f[d * N + i]) + .05f * (f[u * N + l] + f[u * N + r] + f[d * N + l] + f[d * N + r]) - f[c]; }; float q = A[c] * B[c] * B[c]; a2[c] = A[c] + L(A) - q + .046f * (1 - A[c]); b2[c] = B[c] + .5f * L(B) + q - (.046f + .063f) * B[c]; }
      A.swap(a2); B.swap(b2); }
#pragma omp parallel for
    for (int j = 0; j < N; j++) for (int i = 0; i < N; i++) { float x = float(i) / N, y = float(j) / N, a, b; cell(x * 26, y * 26, 26, 51, a, b); float d = max(0.f, 1 - a * 2.1f); p[j * N + i] = d * d * (3 - 2 * d) * (a < .13f ? .45f + a * 4 : 1.f); s[j * N + i] = .5f * vn(x * 64, y * 64, 64, 61) + .5f * vn(x * 200, y * 200, 200, 62); }
    norm(B); norm(s); save(D + "coral.ppm", N, {&p, &B, &s});
  }
  { /* 부채산호: 점들을 향해 가지가 자라고, 밑동으로 갈수록 굵어진다 */
    const int N = 512; mt19937 g(21); uniform_real_distribution<float> U(0, 1); struct P { float x, y; }; vector<P> at; while (at.size() < 9000) { float x = U(g) * 2 - 1, y = U(g); float r = hypotf(x * .98f, (y - .44f) * 1.9f); if (r < .93f && y > .03f) at.push_back({x * .5f + .5f, y * .96f + .02f}); }
    struct Q { float x, y; int p; float w; }; vector<Q> nd = {{.5f, .0f, -1, 0}}; for (int i = 1; i < 9; i++) nd.push_back({.5f, i * .008f, i - 1, 0});
    for (int it = 0; it < 260; it++) { vector<float> sx(nd.size(), 0), sy(nd.size(), 0); vector<P> keep; for (auto &a : at) { int b = -1; float m = 9; for (size_t i = 0; i < nd.size(); i++) { float d = hypotf(nd[i].x - a.x, nd[i].y - a.y); if (d < m) { m = d; b = i; } } if (m < .0095f) continue; keep.push_back(a); if (m < .2f) { sx[b] += (a.x - nd[b].x) / m; sy[b] += (a.y - nd[b].y) / m; } } at.swap(keep); size_t c = nd.size(); for (size_t i = 0; i < c; i++) { float l = hypotf(sx[i], sy[i]); if (l > .01f) { float t = (U(g) - .5f) * .5f, cx = sx[i] / l, cy = sy[i] / l; nd.push_back({nd[i].x + .0075f * (cx - t * cy), nd[i].y + .0075f * (cy + t * cx), (int)i, 0}); } } if (nd.size() == c || nd.size() > 26000) break; }
    for (size_t i = nd.size(); i-- > 1;) { nd[i].w = max(nd[i].w, 1.f); nd[nd[i].p].w += nd[i].w; }
    F a(N * N, 0), b(N * N, 0); for (size_t i = 1; i < nd.size(); i++) { auto &q = nd[i], &r = nd[q.p]; float R = (.0012f + .00022f * powf(q.w, .48f)) * N; for (int k = 0; k <= 6; k++) { float x = (q.x + (r.x - q.x) * k / 6) * N, y = (1 - (q.y + (r.y - q.y) * k / 6)) * N; for (int Y = max(0, int(y - R - 2)); Y <= min(N - 1, int(y + R + 2)); Y++) for (int X = max(0, int(x - R - 2)); X <= min(N - 1, int(x + R + 2)); X++) { float d = hypotf(X + .5f - x, Y + .5f - y), c = min(1.f, max(0.f, R + .7f - d)); float &o = a[Y * N + X]; o = max(o, c); b[Y * N + X] = max(b[Y * N + X], c * (.45f + .55f * (1 - d / (R + .7f)))); } } }
    save(D + "fan.ppm", N, {&a, &b, &a});
  }
}
