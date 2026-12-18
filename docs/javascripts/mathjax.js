/* AI ENGINEERING ATLAS — MathJax bootstrap (official Material pattern) */
window.MathJax = {
  tex: {
    inlineMath: [["\\(", "\\)"]],
    displayMath: [["\\[", "\\]"]],
    processEscapes: true,
    processEnvironments: true
  },
  options: {
    ignoreHtmlClass: ".*|tex2jax_ignore",
    processHtmlClass: "tex2jax_ignore"
  }
};

document$.subscribe(() => {
  MathJax.startup.output.clearCache();
  MathJax.typesetPromise();
});
