#!/usr/bin/env bash
# engine/deck.src.css(Tailwind + DaisyUI) → engine/deck.css. 스타일 원본을 고친 뒤에만 실행합니다.
set -e
cd "$(dirname "$0")/.."
NODE_PATH="${NODE_PATH:-$(npm root -g)}" npx --yes -p tailwindcss@3.4.17 -p daisyui@4.12.24 tailwindcss -c engine/tailwind.config.js -i engine/deck.src.css -o engine/deck.css --minify
echo "engine/deck.css 만들었습니다"
