/* 블렌더로 구운 소재를 푸는 공용 연장 — three.js r170(MIT). 테마의 world.src.js 가 불러 쓰고 esbuild 가 한 파일로 묶는다(scripts/build_three.sh)
   쓰는 테마: stage(3D 무대) · paper(종이 조형). 소재는 tools/<이름>/bake.py 가 만든다: 꼭짓점은 상자 기준 16비트 정수 → 앞 값과의 차이 → zlib → base64 */
import { BufferGeometry, BufferAttribute, Texture, LinearFilter, ClampToEdgeWrapping } from 'three';
import { unzlibSync } from 'three/examples/jsm/libs/fflate.module.js';

export const unzip = s => unzlibSync(Uint8Array.from(atob(s), c => c.charCodeAt(0)));
/* q: { n 꼭짓점 수, t 세모 수, lo·hi 상자, g 묶은 값 } → position · uv(빛 그림 자리) · aC(색) · normal */
export function bakedGeometry(q) {
  const b = unzip(q.g), n = q.n, g = new BufferGeometry(), P = new Float32Array(n * 3), uv = new Float32Array(n * 2), c = new Float32Array(n * 3), N = new Float32Array(n * 3), o = n * 10;
  for (let k = 0; k < 5; k++) { let a = 0; for (let j = 0; j < n; j++) { a = (a + (b[k * n + j] | b[(k + 5) * n + j] << 8)) & 65535; if (k < 3) P[j * 3 + k] = q.lo[k] + a / 65535 * (q.hi[k] - q.lo[k]); else uv[j * 2 + k - 3] = a / 65535; } }
  for (let k = 0; k < 3; k++) for (let j = 0; j < n; j++) { c[j * 3 + k] = Math.pow(b[o + k * n + j] / 255, 2); N[j * 3 + k] = (b[o + (k + 3) * n + j] - 128) / 127; }
  const e = o + n * 6, wide = n > 65535 ? 4 : 2, ix = new Uint32Array(q.t * 3); for (let k = 0; k < 3; k++) for (let j = 0; j < q.t; j++) { const a = e + (k * q.t + j) * wide; ix[j * 3 + k] = b[a] | b[a + 1] << 8 | (wide > 2 ? b[a + 2] << 16 : 0); }
  g.setAttribute('position', new BufferAttribute(P, 3)); g.setAttribute('uv', new BufferAttribute(uv, 2)); g.setAttribute('aC', new BufferAttribute(c, 3)); g.setAttribute('normal', new BufferAttribute(N, 3)); g.setIndex(new BufferAttribute(ix, 1));
  return g;
}
/* 그림(data: 주소)을 무늬로. 다 실리면 done() */
export function picture(src, done, o) {
  const t = new Texture(), im = new Image(); t.wrapS = t.wrapT = ClampToEdgeWrapping; t.flipY = false; t.minFilter = t.magFilter = LinearFilter; t.generateMipmaps = false; Object.assign(t, o);
  im.onload = () => { t.image = im; t.needsUpdate = true; if (done) done(); }; im.src = src; return t;
}
