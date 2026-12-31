// 종이 조형(paper)의 종이 결: 가는 섬유 수십만 가닥을 이음매 없이 흩뿌리고 얼룩을 더해 512×512 무늬 한 장으로
//   c++ -O3 -march=native -fopenmp -o fibre fibre.cpp && ./fibre <작업 폴더>      → fibre.u8 (밝기 한 칸, 가운데가 128)
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <random>
#include <string>
#include <vector>
using namespace std;
int main(int n, char **a) {
  if (n < 2) return 1; const int N = 512, FIB = 260000; vector<double> A(N * N, 0.); mt19937 g(5); uniform_real_distribution<double> u(0, 1);
  auto dab = [&](double x, double y, double w) { x -= floor(x / N) * N; y -= floor(y / N) * N; int X = x, Y = y; double fx = x - X, fy = y - Y; int X1 = (X + 1) % N, Y1 = (Y + 1) % N; A[Y * N + X] += w * (1 - fx) * (1 - fy); A[Y * N + X1] += w * fx * (1 - fy); A[Y1 * N + X] += w * (1 - fx) * fy; A[Y1 * N + X1] += w * fx * fy; };
  for (int i = 0; i < FIB; i++) {      // 가닥 하나: 조금씩 휘며 6~40칸을 감. 밝은 가닥과 어두운 가닥이 섞인다
    double x = u(g) * N, y = u(g) * N, t = u(g) * 2 * M_PI, bend = (u(g) - .5) * .16, w = (u(g) < .5 ? 1 : -1) * (.25 + u(g) * .75); int len = 6 + int(u(g) * u(g) * 34);
    for (int s = 0; s < len * 2; s++) { dab(x, y, w * sin(M_PI * (s + .5) / (len * 2))); x += cos(t) * .5; y += sin(t) * .5; t += bend * .5; } }
  vector<double> B(N * N, 0.);      // 큰 얼룩: 이음매 없는 물결 몇 겹
  struct O { int fx, fy; double p, a; }; vector<O> os; for (int k = 0; k < 40; k++) { int fx = int(u(g) * 9) - 4, fy = int(u(g) * 9) - 4; if (!fx && !fy) fx = 1; os.push_back({fx, fy, u(g) * 2 * M_PI, 1. / (1 + hypot(fx, fy))}); }
#pragma omp parallel for
  for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) { double s = 0; for (auto &o : os) s += o.a * sin(2 * M_PI * (o.fx * x + o.fy * y) / N + o.p); B[y * N + x] = s; }
  auto norm = [&](vector<double> &v) { double m = 0, d = 0; for (double q : v) m += q; m /= v.size(); for (double q : v) d += (q - m) * (q - m); d = sqrt(d / v.size()); for (double &q : v) q = (q - m) / d; };
  norm(A); norm(B); vector<uint8_t> out(N * N); for (int i = 0; i < N * N; i++) out[i] = uint8_t(clamp(128 + 34 * A[i] + 16 * B[i], 0., 255.));
  FILE *f = fopen((string(a[1]) + "/fibre.u8").c_str(), "wb"); fwrite(out.data(), 1, out.size(), f); fclose(f); printf("종이 결 %d×%d, 가닥 %d\n", N, N, FIB);
}
