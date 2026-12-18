/* ==========================================================================
   AI ENGINEERING ATLAS — interactive learning layer
   1. Mermaid rendering with dark/light theme sync
   2. Browser-local quizzes
   3. Chapter completion tracking (localStorage)
   4. Progress dashboard
   NOTE: sab progress SIRF browser ke localStorage me rehti hai —
   koi fake backend nahi, koi cross-device sync nahi.
   ========================================================================== */
(function () {
  "use strict";

  var COMPLETION_KEY = "atlas-progress-completed";
  var QUIZ_KEY_PREFIX = "atlas-quiz:";

  function storageGet(key, fallback) {
    try {
      var raw = window.localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch (err) {
      return fallback;
    }
  }

  function storageSet(key, value) {
    try {
      window.localStorage.setItem(key, JSON.stringify(value));
    } catch (err) {
      /* storage blocked — feature gracefully degrades */
    }
  }

  /* ------------------------------------------------------------------
     1. Mermaid — theme-aware rendering (race-safe: scheme-change guard
        + serialized runs, warna Material ka palette init mid-render
        mutation trigger kar ke render tod deta hai)
  ------------------------------------------------------------------ */
  var _rendering = false;
  var _pendingRerender = false;
  var _lastScheme = null;
  var _debounceTimer = null;
  var _retryCount = 0;

  function schemeIsDark() {
    return document.body.getAttribute("data-md-color-scheme") === "slate";
  }

  function rememberSource(el) {
    if (!el.dataset.atlasSource) {
      el.dataset.atlasSource = el.textContent;
    }
    return el.dataset.atlasSource;
  }

  function renderMermaid(force) {
    if (typeof window.mermaid === "undefined") return;
    var scheme = schemeIsDark();
    if (!force && scheme === _lastScheme) return;     /* same scheme — skip */
    if (_rendering) { _pendingRerender = true; return; }  /* serialize runs */
    var nodes = document.querySelectorAll(".mermaid");
    if (!nodes.length) return;

    _rendering = true;
    _lastScheme = scheme;
    window.mermaid.initialize({
      startOnLoad: false,
      securityLevel: "loose",
      theme: scheme ? "dark" : "default",
      flowchart: { curve: "smooth" }
    });

    nodes.forEach(function (el) {
      el.innerHTML = rememberSource(el);
      el.removeAttribute("data-processed");
    });

    window.mermaid
      .run({ nodes: Array.prototype.slice.call(nodes) })
      .then(function () {
        _rendering = false;
        _retryCount = 0;
        if (_pendingRerender) {
          _pendingRerender = false;
          renderMermaid(true);
        }
      })
      .catch(function (err) {
        console.error("Mermaid render failed:", err);
        _rendering = false;
        /* max 3 retries — transition/layout races recover karne ke liye */
        if (_retryCount < 3) {
          _retryCount++;
          setTimeout(function () {
            renderMermaid(true);
          }, 500);
        }
      });
  }

  document$.subscribe(function () {
    /* Instant-navigation transition ke दौरान mermaid text-measure fail hota hai
       (getBBox) — layout settle hone ke baad render karte hain */
    setTimeout(function () {
      renderMermaid(true);
    }, 120);
  });

  /* Theme toggle ke baad (debounced) diagrams dobara render karo */
  var themeObserver = new MutationObserver(function () {
    if (_debounceTimer) clearTimeout(_debounceTimer);
    _debounceTimer = setTimeout(function () {
      renderMermaid(true);
    }, 120);
  });
  document$.subscribe(function () {
    themeObserver.observe(document.body, {
      attributes: true,
      attributeFilter: ["data-md-color-scheme"]
    });
  });

  /* ------------------------------------------------------------------
     2. Quizzes — <div class="atlas-quiz"> + embedded JSON
  ------------------------------------------------------------------ */
  function pagePath() {
    return window.location.pathname;
  }

  function buildQuiz(container, quizIndex) {
    var dataEl = container.querySelector('script[type="application/json"]');
    var body = container.querySelector(".atlas-quiz-body");
    if (!dataEl || !body) return;

    var data;
    try {
      data = JSON.parse(dataEl.textContent);
    } catch (err) {
      console.error("Quiz JSON invalid:", err);
      return;
    }

    var storageKey = QUIZ_KEY_PREFIX + pagePath() + ":" + quizIndex;
    var best = storageGet(storageKey, null);

    var title = document.createElement("p");
    title.className = "atlas-quiz__title";
    title.textContent = "🧠 " + (container.dataset.title || "Knowledge check");
    body.appendChild(title);

    var answered = { correct: 0, total: data.questions.length };

    data.questions.forEach(function (q, qi) {
      var qEl = document.createElement("p");
      qEl.className = "atlas-quiz__question";
      qEl.textContent = (qi + 1) + ". " + q.q;
      body.appendChild(qEl);

      q.options.forEach(function (opt, oi) {
        var label = document.createElement("label");
        label.className = "atlas-quiz__option";
        var radio = document.createElement("input");
        radio.type = "radio";
        radio.name = "quiz-" + quizIndex + "-q" + qi;
        radio.value = String(oi);
        radio.style.marginRight = "0.5rem";
        label.appendChild(radio);
        label.appendChild(document.createTextNode(opt));
        body.appendChild(label);
      });

      var explain = document.createElement("div");
      explain.className = "atlas-quiz__explain";
      explain.textContent = "💡 " + (q.explain || "");
      body.appendChild(explain);
      q._explainEl = explain;
    });

    var actions = document.createElement("div");
    actions.className = "atlas-quiz__actions";

    var checkBtn = document.createElement("button");
    checkBtn.type = "button";
    checkBtn.className = "atlas-complete";
    checkBtn.textContent = "Check answers";
    actions.appendChild(checkBtn);

    var score = document.createElement("span");
    score.className = "atlas-quiz__score";
    if (best !== null) {
      score.textContent = "Best score: " + best + "/" + answered.total;
    }
    actions.appendChild(score);

    checkBtn.addEventListener("click", function () {
      var correct = 0;
      data.questions.forEach(function (q, qi) {
        var chosen = body.querySelector(
          'input[name="quiz-' + quizIndex + '-q' + qi + '"]:checked'
        );
        var labels = [];
        var radios = body.querySelectorAll(
          'input[name="quiz-' + quizIndex + '-q' + qi + '"]'
        );
        radios.forEach(function (r) {
          var label = r.closest(".atlas-quiz__option");
          label.classList.remove("is-correct", "is-wrong");
          if (Number(r.value) === q.answer) {
            label.classList.add("is-correct");
          }
          labels.push(label);
        });
        if (chosen && Number(chosen.value) === q.answer) {
          correct++;
          q._explainEl.classList.add("is-visible");
        } else if (chosen) {
          chosen
            .closest(".atlas-quiz__option")
            .classList.add("is-wrong");
          q._explainEl.classList.add("is-visible");
        }
      });

      score.textContent =
        "Score: " + correct + "/" + answered.total +
        (correct === answered.total ? " — shabaash! 🎉" : " — dubara try karo");

      var stored = storageGet(storageKey, 0);
      if (correct > stored) storageSet(storageKey, correct);
    });

    body.appendChild(actions);
  }

  document$.subscribe(function () {
    document
      .querySelectorAll(".atlas-quiz")
      .forEach(function (container, index) {
        if (container.dataset.atlasReady) return;
        container.dataset.atlasReady = "1";
        buildQuiz(container, index);
      });
  });

  /* ------------------------------------------------------------------
     3. Chapter completion button
  ------------------------------------------------------------------ */
  function completionMap() {
    return storageGet(COMPLETION_KEY, {});
  }

  function isCompleted(path) {
    var map = completionMap();
    return Object.keys(map).some(function (stored) {
      return stored.indexOf(path) !== -1;
    });
  }

  function toggleCompletion(path) {
    var map = completionMap();
    var hit = Object.keys(map).filter(function (stored) {
      return stored.indexOf(path) !== -1;
    })[0];
    if (hit) {
      delete map[hit];
    } else {
      map[pagePath()] = new Date().toISOString();
    }
    storageSet(COMPLETION_KEY, map);
  }

  function addCompletionButton() {
    var article = document.querySelector(".md-content__inner");
    if (!article) return;
    var existing = article.querySelector(".atlas-complete:not(.atlas-quiz .atlas-complete)");
    /* quiz buttons bhi .atlas-complete hote hain — completion button sirf
       article ke direct ant me add karte hain */
    if (article.querySelector("button.atlas-chapter-done")) return;

    var path = pagePath();
    if (path === "/" || path.endsWith("/index/") || path.endsWith("index.html")) {
      /* Home / section indexes pe completion button zaroori nahi */
      return;
    }

    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "atlas-complete atlas-chapter-done";
    var paint = function () {
      if (isCompleted(path)) {
        btn.classList.add("is-done");
        btn.textContent = "✓ Chapter complete (click to undo)";
      } else {
        btn.classList.remove("is-done");
        btn.textContent = "Mark chapter as complete";
      }
    };
    paint();
    btn.addEventListener("click", function () {
      toggleCompletion(path);
      paint();
    });

    /* Prev/next footer se pehle inject karo */
    var footer = article.querySelector(".md-content__footer");
    if (footer) {
      article.insertBefore(btn, footer);
    } else {
      article.appendChild(btn);
    }
  }

  document$.subscribe(addCompletionButton);

  /* ------------------------------------------------------------------
     4. Progress dashboard (progress.md pe render hota hai)
  ------------------------------------------------------------------ */
  function buildProgressDashboard() {
    var body = document.querySelector(".atlas-progress-body");
    var registryEl = document.querySelector("script.atlas-registry");
    if (!body || !registryEl) return;

    var registry;
    try {
      registry = JSON.parse(registryEl.textContent);
    } catch (err) {
      console.error("Registry JSON invalid:", err);
      return;
    }

    var done = 0;
    /* Site base root nikalo (GH Pages project site: /<repo>/progress/ par
       yeh page serve hota hai, isliye base root derive karte hain) */
    var siteRoot = window.location.pathname.replace(/progress\/?$/, "");

    var ul = document.createElement("ul");
    ul.className = "atlas-progress__list";

    registry.chapters.forEach(function (ch) {
      var li = document.createElement("li");
      li.className = "atlas-progress__item";

      var link = document.createElement("a");
      link.href = siteRoot + ch.path;
      link.textContent = ch.title;
      li.appendChild(link);

      var status = document.createElement("span");
      if (isCompleted(ch.path)) {
        done++;
        status.className = "status-done";
        status.textContent = "✓ done";
      } else {
        status.className = "status-pending";
        status.textContent = "○ pending";
      }
      status.style.marginLeft = "auto";
      li.appendChild(status);
      ul.appendChild(li);
    });

    var total = registry.chapters.length;
    var pct = total ? Math.round((done / total) * 100) : 0;

    var heading = document.createElement("h3");
    heading.textContent = "Overall progress: " + pct + "% (" + done + "/" + total + ")";

    var bar = document.createElement("div");
    bar.className = "atlas-progress__bar";
    var fill = document.createElement("div");
    fill.className = "atlas-progress__bar-fill";
    fill.style.width = pct + "%";
    bar.appendChild(fill);

    body.innerHTML = "";
    body.appendChild(heading);
    body.appendChild(bar);
    body.appendChild(ul);

    var note = document.createElement("p");
    note.innerHTML =
      "<small>⚠️ Yeh progress sirf is browser ke localStorage me store hoti hai — " +
      "doosre device ya browser par sync nahi hogi.</small>";
    body.appendChild(note);
  }

  document$.subscribe(buildProgressDashboard);

  /* ------------------------------------------------------------------
     5. Theme Preset Selector (Dark Black / Blue Book / Midnight / Light)
        + Subtle Background Snowfall (localStorage persisted)
  ------------------------------------------------------------------ */
  var THEME_KEY = "atlas-theme-preset";
  var SNOW_KEY = "atlas-snow-enabled";
  var THEMES = [
    { id: "black", label: "Dark Black", scheme: "slate" },
    { id: "bluebook", label: "Blue Book Slate", scheme: "slate" },
    { id: "midnight", label: "Midnight Emerald", scheme: "slate" },
    { id: "light", label: "Daylight Light", scheme: "default" }
  ];

  function applyThemePreset(presetId) {
    var chosen = THEMES.filter(function (t) { return t.id === presetId; })[0] || THEMES[0];
    document.body.setAttribute("data-atlas-theme", chosen.id);
    if (document.body.getAttribute("data-md-color-scheme") !== chosen.scheme) {
      document.body.setAttribute("data-md-color-scheme", chosen.scheme);
    }
    storageSet(THEME_KEY, chosen.id);
    if (typeof renderMermaid === "function") {
      setTimeout(function () { renderMermaid(true); }, 100);
    }
  }

  function initThemeAndSnowUI() {
    if (document.querySelector(".atlas-theme-bar")) return;

    var currentScheme = document.body.getAttribute("data-md-color-scheme") || "slate";
    var savedTheme = storageGet(THEME_KEY, currentScheme === "default" ? "light" : "black");
    if (currentScheme === "default" && savedTheme !== "light") {
      /* Respect initial light system preference unless user explicitly switches */
      savedTheme = storageGet(THEME_KEY, "light");
    }
    applyThemePreset(savedTheme);

    var bar = document.createElement("div");
    bar.className = "atlas-theme-bar";
    bar.setAttribute("aria-label", "Theme and snowfall controls");

    var select = document.createElement("select");
    select.title = "Select reading theme";
    select.setAttribute("aria-label", "Select reading theme");
    THEMES.forEach(function (t) {
      var opt = document.createElement("option");
      opt.value = t.id;
      opt.textContent = t.label;
      if (t.id === savedTheme) opt.selected = true;
      select.appendChild(opt);
    });
    select.addEventListener("change", function () {
      applyThemePreset(select.value);
    });

    var snowEnabled = storageGet(SNOW_KEY, true);
    var snowBtn = document.createElement("button");
    snowBtn.type = "button";
    snowBtn.title = "Toggle background snowfall";
    var paintSnowBtn = function () {
      snowBtn.textContent = snowEnabled ? "❄️ Snow: On" : "❄️ Snow: Off";
    };
    paintSnowBtn();

    bar.appendChild(select);
    bar.appendChild(snowBtn);
    document.body.appendChild(bar);

    /* Subtle Snowfall Canvas */
    var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var canvas = document.createElement("canvas");
    canvas.id = "atlas-snow";
    document.body.appendChild(canvas);
    var ctx = canvas.getContext("2d");
    var flakes = [];
    var rafId = null;

    function resize() {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
    }

    function seedFlakes() {
      flakes = [];
      var count = Math.min(48, Math.max(22, Math.floor(window.innerWidth / 32)));
      for (var i = 0; i < count; i++) {
        flakes.push({
          x: Math.random() * canvas.width,
          y: Math.random() * canvas.height,
          r: 0.9 + Math.random() * 1.6,
          vy: 0.35 + Math.random() * 0.65,
          vx: (Math.random() - 0.5) * 0.35,
          alpha: 0.25 + Math.random() * 0.4
        });
      }
    }

    function drawSnow() {
      if (!snowEnabled || reduceMotion || !ctx) {
        if (ctx) ctx.clearRect(0, 0, canvas.width, canvas.height);
        rafId = null;
        return;
      }
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      var dark = schemeIsDark();
      for (var i = 0; i < flakes.length; i++) {
        var f = flakes[i];
        f.y += f.vy;
        f.x += f.vx + Math.sin(f.y * 0.015) * 0.2;
        if (f.y > canvas.height + 4) { f.y = -4; f.x = Math.random() * canvas.width; }
        if (f.x > canvas.width + 4) f.x = -4;
        if (f.x < -4) f.x = canvas.width + 4;
        ctx.beginPath();
        ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
        ctx.fillStyle = dark
          ? "rgba(226, 232, 240, " + f.alpha + ")"
          : "rgba(56, 189, 248, " + (f.alpha * 0.65) + ")";
        ctx.fill();
      }
      rafId = window.requestAnimationFrame(drawSnow);
    }

    function syncSnow() {
      canvas.style.display = (snowEnabled && !reduceMotion) ? "block" : "none";
      if (snowEnabled && !reduceMotion && !rafId) {
        resize();
        if (!flakes.length) seedFlakes();
        drawSnow();
      }
    }

    snowBtn.addEventListener("click", function () {
      snowEnabled = !snowEnabled;
      storageSet(SNOW_KEY, snowEnabled);
      paintSnowBtn();
      syncSnow();
    });

    window.addEventListener("resize", function () {
      resize();
      seedFlakes();
    });
    syncSnow();
  }

  document$.subscribe(initThemeAndSnowUI);
})();
