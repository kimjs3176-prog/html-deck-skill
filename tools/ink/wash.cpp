// 먹과 물(ink) 테마의 종이·먹 결 그림을 만든다. 이어 붙여도 끊기지 않는 512×512 그림 한 장에 세 가지를 담는다.
//   R 한지의 섬유(길고 가는 올) · G 먹이 물에 번지는 얼룩(휘어진 구름 무늬) · B 마른 붓의 가로 결(갈필)
// c++ -O2 -o wash wash.cpp && ./wash 작업폴더      → 작업폴더/wash.ppm   (묶기는 pack.py)
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
static const int N = 512;
static unsigned rs = 20260101u;
static float rnd() { rs = rs * 1664525u + 1013904223u; return (rs >> 8) / 16777216.f; }
static float lat(int x, int y, int p, unsigned seed) { x = ((x % p) + p) % p; y = ((y % p) + p) % p; unsigned h = (unsigned)x * 374761393u + (unsigned)y * 668265263u + seed * 2246822519u; h = (h ^ (h >> 13)) * 1274126177u; return ((h ^ (h >> 16)) & 0xffffff) / 16777215.f; }
// 주기 p 로 이어지는 부드러운 잡음
static float vnoise(float x, float y, int p, unsigned seed) {
  int xi = (int)floorf(x), yi = (int)floorf(y); float fx = x - xi, fy = y - yi; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
  float a = lat(xi, yi, p, seed), b = lat(xi + 1, yi, p, seed), c = lat(xi, yi + 1, p, seed), d = lat(xi + 1, yi + 1, p, seed);
  return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy;
}
static float fbm(float u, float v, int px, int py, int oct, unsigned seed) { float s = 0, a = .5f, n = 0; for (int o = 0; o < oct; o++) { s += a * vnoise(u * px, v * py, px > py ? px : py, seed + o * 17); n += a; a *= .5f; px *= 2; py *= 2; } return s / n; }
int main(int argc, char** argv) {
  std::string out = argc > 1 ? argv[1] : "."; std::vector<float> R(N * N, 0), G(N * N), B(N * N);
  // 섬유: 살짝 휜 긴 올 900 가닥을 엷게 겹쳐 긋는다(끝이 반대편으로 이어진다)
  for (int k = 0; k < 900; k++) {
    float x = rnd() * N, y = rnd() * N, a = rnd() * 6.2832f, bend = (rnd() - .5f) * .012f, w = .25f + rnd() * .5f; int len = 40 + (int)(rnd() * 220);
    for (int s = 0; s < len; s++) { x += cosf(a); y += sinf(a); a += bend; int xi = ((int)x % N + N) % N, yi = ((int)y % N + N) % N; R[yi * N + xi] += w * (1 - fabsf(s * 2.f / len - 1)); }
  }
  for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) {
    float u = (float)x / N, v = (float)y / N;
    R[y * N + x] = fminf(1, .46f + .5f * fminf(R[y * N + x], 1.f) + .16f * (fbm(u, v, 48, 48, 3, 7) - .5f));
    // 번짐: 잡음으로 자리를 휘게 한 뒤 다시 잡음을 읽는다. 가장자리가 물기에 밀려 뭉친 모양이 된다
    float wx = fbm(u, v, 4, 4, 4, 31) - .5f, wy = fbm(u, v, 4, 4, 4, 57) - .5f, g = fbm(u + wx * .35f, v + wy * .35f, 6, 6, 5, 91);
    G[y * N + x] = fminf(1, fmaxf(0, (g - .28f) / .44f));
    // 갈필: 가로로 길게 늘인 잡음을 거칠게 끊는다
    float b = fbm(u, v, 3, 96, 4, 133) * .7f + fbm(u, v, 24, 192, 2, 151) * .3f;
    B[y * N + x] = fminf(1, fmaxf(0, (b - .34f) / .3f));
  }
  FILE* f = fopen((out + "/wash.ppm").c_str(), "wb"); if (!f) { perror("wash.ppm"); return 1; }
  fprintf(f, "P6\n%d %d\n255\n", N, N);
  for (int i = 0; i < N * N; i++) { unsigned char p[3] = {(unsigned char)(R[i] * 255 + .5f), (unsigned char)(G[i] * 255 + .5f), (unsigned char)(B[i] * 255 + .5f)}; fwrite(p, 1, 3, f); }
  fclose(f); printf("wash.ppm %dx%d\n", N, N); return 0;
}
