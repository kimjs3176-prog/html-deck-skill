#!/usr/bin/env bash
# 3D 를 쓰는 테마(stage·tree·field)와 기관 소개(org)가 three.js(r170, MIT) 하나를 같이 쓰게 묶는다.
#   vendor/three.bundle.js  — 네 곳이 부르는 이름만 추린 three (window.THREE3)
#   *.bundle.js             — 앱 코드만. 'three' 는 window.THREE3 를 가리킨다
# 3D 원본(*.src.js)을 고친 뒤에만 실행한다. 준비: npm i three@0.170.0 esbuild@0.25.5 후 NODE_PATH=…/node_modules
set -e
cd "$(dirname "$0")/.."
node scripts/build_three.js
