/* AI ENGINEERING ATLAS — MathJax bootstrap (official Material pattern) */
window.MathJax = {
  tex: {
    inlineMath: [["\\(", "\\)"]],
    displayMath: [["\\[", "\\]"]],
    processEscapes: true,
    processEnvironments: true
  },
  options: {
    ignoreHtmlClass: ".*|",
    processHtmlClass: "arithmatex"
  }
};

document$.subscribe(() => {
  try {
    if (window.MathJax && window.MathJax.startup && window.MathJax.typesetPromise) {
      if (window.MathJax.startup.output && window.MathJax.startup.output.clearCache) {
        window.MathJax.startup.output.clearCache();
      }
      Promise.resolve(window.MathJax.typesetPromise()).catch(() => {});
    }
  } catch (_err) {
    /* Graceful no-op when MathJax vendor bundle is unavailable; raw TeX stays readable */
  }
});
