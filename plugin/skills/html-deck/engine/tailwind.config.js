/* engine/deck.src.css → engine/deck.css (scripts/build_css.sh) */
module.exports = {
  content: ['./engine/deck.js', './engine/viz.js', './scripts/build.py', './themes/*/bg.js'],
  corePlugins: { preflight: true },
  theme: { extend: {} },
  plugins: [require('daisyui')],
  daisyui: { themes: ['dark', 'light'], base: false, logs: false, prefix: '' },
};
