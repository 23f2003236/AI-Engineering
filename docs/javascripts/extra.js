/* ==========================================================================
   AI ENGINEERING ATLAS v2 — Interactive Learning Engine & Platform Layer
   1. Mermaid rendering with dark/light theme sync
   2. Embedded Quizzes (localStorage: atlas-quiz:...)
   3. Chapter completion tracking + Streak + XP + Badges + Export/Import
   4. Progress dashboard & Start Here 3-Track Wizard
   5. Theme Preset Switcher + Ambient Snowfall
   6. Reading time, Backlinks/Related box, Helpfulness Feedback,
      Knowledge Graph, Flashcards Spaced Repetition, Glossary Filter,
      Mock Interview Timer, GPU VRAM Calculator, Random Chapter & Shortcuts (?)
   ========================================================================== */
(function () {
  "use strict";

  var COMPLETION_KEY = "atlas-progress-completed";
  var QUIZ_KEY_PREFIX = "atlas-quiz:";
  var STREAK_KEY = "atlas-study-days";
  var LAST_VISITED_KEY = "atlas-last-visited";
  var TRACK_KEY = "atlas-selected-track";
  var CARDS_KEY = "atlas-flashcards-progress";
  var FEEDBACK_KEY = "atlas-page-feedback";
  var THEME_KEY = "atlas-theme-preset";
  var SNOW_KEY = "atlas-snow-enabled";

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
      /* storage blocked */
    }
  }

  function siteScopeUrl() {
    if (typeof window.__md_scope !== "undefined" && window.__md_scope && window.__md_scope.href) {
      return window.__md_scope.href;
    }
    return window.location.origin + "/";
  }

  function assetUrl(relPath) {
    try {
      return new URL(relPath, siteScopeUrl()).href;
    } catch (err) {
      return "/" + relPath;
    }
  }

  function pagePath() {
    return window.location.pathname;
  }

  function todayIso() {
    return new Date().toISOString().slice(0, 10);
  }

  function recordStudyDay() {
    var days = storageGet(STREAK_KEY, []);
    var today = todayIso();
    if (days.indexOf(today) === -1) {
      days.push(today);
      days.sort();
      if (days.length > 180) days = days.slice(-180);
      storageSet(STREAK_KEY, days);
    }
  }

  function computeStreak() {
    var days = storageGet(STREAK_KEY, []);
    if (!days.length) return 0;
    var set = {};
    days.forEach(function (d) { set[d] = true; });
    var streak = 0;
    var cursor = new Date();
    for (var i = 0; i < 365; i++) {
      var key = cursor.toISOString().slice(0, 10);
      if (set[key]) {
        streak++;
        cursor.setUTCDate(cursor.getUTCDate() - 1);
      } else if (i === 0) {
        cursor.setUTCDate(cursor.getUTCDate() - 1);
      } else {
        break;
      }
    }
    return streak;
  }

  function trackLastVisited() {
    var path = pagePath();
    if (path === "/" || path.endsWith("/progress/") || path.endsWith("/index.html")) return;
    var h1 = document.querySelector(".md-content h1");
    var title = h1 ? h1.textContent.trim() : document.title;
    storageSet(LAST_VISITED_KEY, { path: path, title: title });
    recordStudyDay();
  }

  /* ------------------------------------------------------------------
     Shared graph.json & flashcards.json fetch cache
  ------------------------------------------------------------------ */
  var _graphCache = null;
  var _graphPromise = null;
  function loadGraphData() {
    if (_graphCache) return Promise.resolve(_graphCache);
    if (_graphPromise) return _graphPromise;
    _graphPromise = fetch(assetUrl("assets/data/graph.json"))
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) { _graphCache = data; return data; })
      .catch(function () { return null; });
    return _graphPromise;
  }

  function loadFlashcardsData() {
    return fetch(assetUrl("assets/data/flashcards.json"))
      .then(function (r) { return r.ok ? r.json() : null; })
      .catch(function () { return null; });
  }

  var _statsCache = null;
  var _statsPromise = null;
  function loadStatsData() {
    if (_statsCache) return Promise.resolve(_statsCache);
    if (_statsPromise) return _statsPromise;
    _statsPromise = fetch(assetUrl("assets/data/stats.json"))
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) { _statsCache = d; return d; })
      .catch(function () { return null; });
    return _statsPromise;
  }

  var _badgesCache = null;
  var _badgesPromise = null;
  function loadVerifiedBadges() {
    if (_badgesCache) return Promise.resolve(_badgesCache);
    if (_badgesPromise) return _badgesPromise;
    _badgesPromise = fetch(assetUrl("assets/data/verified_badges.json"))
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) { _badgesCache = d; return d; })
      .catch(function () { return null; });
    return _badgesPromise;
  }

  function relSiteUrlFromCurrent(nodeUrl) {
    return new URL(nodeUrl || "", siteScopeUrl()).href;
  }

  function currentRelUrl(graph) {
    if (!graph || !graph.nodes) return null;
    var pathname = window.location.pathname;
    var scopePath = new URL(siteScopeUrl()).pathname;
    var rel = pathname.indexOf(scopePath) === 0 ? pathname.slice(scopePath.length) : pathname.replace(/^\//, "");
    rel = rel.replace(/index\.html$/, "");
    if (graph.outgoing && Object.prototype.hasOwnProperty.call(graph.outgoing, rel)) {
      return rel;
    }
    return null;
  }

  /* ------------------------------------------------------------------
     1. Mermaid — theme-aware rendering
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
      if (el.querySelector("svg")) return null;
      var codeEl = el.querySelector("code");
      var raw = (codeEl ? codeEl.textContent : el.textContent).trim();
      if (!raw || raw.charAt(0) === "#") return null;
      el.dataset.atlasSource = raw;
    }
    return el.dataset.atlasSource;
  }

  function renderMermaid(force) {
    if (typeof window.mermaid === "undefined" || typeof window.mermaid.run !== "function") {
      document.querySelectorAll(".mermaid").forEach(function (el) {
        if (!el.querySelector("svg")) {
          el.classList.add("atlas-mermaid-fallback");
        }
      });
      return;
    }
    var scheme = schemeIsDark();
    if (!force && scheme === _lastScheme) return;
    if (_rendering) { _pendingRerender = true; return; }
    var allNodes = Array.prototype.slice.call(document.querySelectorAll(".mermaid"));
    var nodes = [];
    allNodes.forEach(function (el) {
      var src = rememberSource(el);
      if (src) {
        el.textContent = src;
        el.removeAttribute("data-processed");
        nodes.push(el);
      }
    });
    if (!nodes.length) { _lastScheme = scheme; return; }

    _rendering = true;
    _lastScheme = scheme;
    try {
      window.mermaid.initialize({
        startOnLoad: false,
        securityLevel: "loose",
        theme: scheme ? "dark" : "default",
        flowchart: { curve: "smooth" }
      });

      window.mermaid
        .run({ nodes: nodes })
        .then(function () {
          _rendering = false;
          _retryCount = 0;
          if (_pendingRerender) {
            _pendingRerender = false;
            renderMermaid(true);
          }
        })
        .catch(function () {
          _rendering = false;
          if (_retryCount < 2) {
            _retryCount++;
            setTimeout(function () { renderMermaid(true); }, 500);
          } else {
            nodes.forEach(function (el) { el.classList.add("atlas-mermaid-fallback"); });
          }
        });
    } catch (_err) {
      _rendering = false;
      nodes.forEach(function (el) { el.classList.add("atlas-mermaid-fallback"); });
    }
  }

  document$.subscribe(function () {
    setTimeout(function () { renderMermaid(true); }, 120);
    trackLastVisited();
  });

  var themeObserver = new MutationObserver(function () {
    if (_debounceTimer) clearTimeout(_debounceTimer);
    _debounceTimer = setTimeout(function () { renderMermaid(true); }, 120);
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

    var total = data.questions.length;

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
      score.textContent = "Best score: " + best + "/" + total;
    }
    actions.appendChild(score);

    checkBtn.addEventListener("click", function () {
      var correct = 0;
      data.questions.forEach(function (q, qi) {
        var chosen = body.querySelector('input[name="quiz-' + quizIndex + '-q' + qi + '"]:checked');
        var radios = body.querySelectorAll('input[name="quiz-' + quizIndex + '-q' + qi + '"]');
        radios.forEach(function (r) {
          var label = r.closest(".atlas-quiz__option");
          label.classList.remove("is-correct", "is-wrong");
          if (Number(r.value) === q.answer) {
            label.classList.add("is-correct");
          }
        });
        if (chosen && Number(chosen.value) === q.answer) {
          correct++;
          q._explainEl.classList.add("is-visible");
        } else if (chosen) {
          chosen.closest(".atlas-quiz__option").classList.add("is-wrong");
          q._explainEl.classList.add("is-visible");
        }
      });

      score.textContent =
        "Score: " + correct + "/" + total +
        (correct === total ? " — shabaash! 🎉" : " — dubara try karo");

      var stored = storageGet(storageKey, 0);
      if (correct > stored) storageSet(storageKey, correct);
      recordStudyDay();
    });

    body.appendChild(actions);
  }

  document$.subscribe(function () {
    document.querySelectorAll(".atlas-quiz").forEach(function (container, index) {
      if (container.dataset.atlasReady) return;
      container.dataset.atlasReady = "1";
      buildQuiz(container, index);
    });
  });

  /* ------------------------------------------------------------------
     3. Chapter completion button + Reading time + Backlinks + Feedback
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
      recordStudyDay();
    }
    storageSet(COMPLETION_KEY, map);
  }

  function computeXP() {
    var doneCount = Object.keys(completionMap()).length;
    var quizScoreSum = 0;
    try {
      for (var i = 0; i < window.localStorage.length; i++) {
        var k = window.localStorage.key(i);
        if (k && k.indexOf(QUIZ_KEY_PREFIX) === 0) {
          quizScoreSum += Number(storageGet(k, 0)) || 0;
        }
      }
    } catch (e) { /* ignore */ }
    var cardBox = storageGet(CARDS_KEY, {});
    var cardReviewed = Object.keys(cardBox).length;
    return doneCount * 50 + quizScoreSum * 15 + cardReviewed * 5;
  }

  function enhanceArticle() {
    var article = document.querySelector(".md-content__inner");
    if (!article) return;

    var path = pagePath();
    var isHome = path === "/" || path.endsWith("/AI-Engineering/") || path.endsWith("index.html");

    /* Reading time pill */
    if (!isHome && !article.querySelector(".atlas-pill--readtime")) {
      var words = (article.textContent || "").trim().split(/\s+/).length;
      var mins = Math.max(1, Math.round(words / 180));
      var strip = article.querySelector(".atlas-meta-strip");
      if (!strip) {
        strip = document.createElement("div");
        strip.className = "atlas-meta-strip";
        var h1 = article.querySelector("h1");
        if (h1 && h1.parentNode) {
          h1.parentNode.insertBefore(strip, h1.nextSibling);
        } else {
          article.insertBefore(strip, article.firstChild);
        }
      }
      var rt = document.createElement("span");
      rt.className = "atlas-pill atlas-pill--readtime";
      rt.textContent = "⏱️ ~" + mins + " min read";
      strip.appendChild(rt);

      loadVerifiedBadges().then(function (badges) {
        if (!badges || article.querySelector(".atlas-pill--verified")) return;
        var scopePath = new URL(siteScopeUrl()).pathname;
        var relPath = window.location.pathname;
        if (relPath.indexOf(scopePath) === 0) relPath = relPath.slice(scopePath.length);
        var partKey = (relPath.replace(/^\//, "").split("/")[0] || "").trim();
        var badgeInfo = badges[partKey];
        if (!badgeInfo) return;
        var vb = document.createElement("span");
        vb.className = "atlas-pill atlas-pill--verified";
        vb.textContent = "✅ Verified " + badgeInfo.date + " · " + badgeInfo.versions;
        strip.appendChild(vb);
      });
    }

    /* Completion button (skip indexes & hubs) */
    if (!isHome && !path.endsWith("/progress/") && !path.endsWith("/atlas-graph/") &&
        !path.endsWith("/flashcards/") && !article.querySelector("button.atlas-chapter-done")) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "atlas-complete atlas-chapter-done";
      var paint = function () {
        if (isCompleted(path)) {
          btn.classList.add("is-done");
          btn.textContent = "✓ Chapter complete (+50 XP — click to undo)";
        } else {
          btn.classList.remove("is-done");
          btn.textContent = "Mark chapter as complete (+50 XP)";
        }
      };
      paint();
      btn.addEventListener("click", function () {
        toggleCompletion(path);
        paint();
      });
      var footer = article.querySelector(".md-content__footer");
      if (footer) article.insertBefore(btn, footer);
      else article.appendChild(btn);
    }

    /* Related & Backlinks + Helpfulness Feedback */
    if (!isHome && !article.querySelector(".atlas-feedback")) {
      loadGraphData().then(function (graph) {
        if (!graph || article.querySelector(".atlas-backlinks")) return;
        var rel = currentRelUrl(graph);
        if (rel === null) return;
        var outLinks = (graph.outgoing && graph.outgoing[rel]) || [];
        var inLinks = (graph.backlinks && graph.backlinks[rel]) || [];
        if (outLinks.length || inLinks.length) {
          var box = document.createElement("div");
          box.className = "atlas-backlinks";
          var title = document.createElement("strong");
          title.textContent = "🔗 Digital Garden Connections (Related & Backlinks)";
          box.appendChild(title);

          var cols = document.createElement("div");
          cols.className = "atlas-backlinks__cols";
          var addCol = function (heading, items) {
            if (!items.length) return;
            var col = document.createElement("div");
            var h = document.createElement("p");
            h.innerHTML = "<small><strong>" + heading + "</strong></small>";
            col.appendChild(h);
            var ul = document.createElement("ul");
            items.slice(0, 6).forEach(function (item) {
              var li = document.createElement("li");
              var a = document.createElement("a");
              a.href = relSiteUrlFromCurrent(item.url);
              a.textContent = item.title;
              li.appendChild(a);
              ul.appendChild(li);
            });
            col.appendChild(ul);
            cols.appendChild(col);
          };
          addCol("Yeh bhi padho (Outgoing)", outLinks);
          addCol("Referenced from (Backlinks)", inLinks);
          box.appendChild(cols);
          var ftr = article.querySelector(".md-content__footer");
          if (ftr) article.insertBefore(box, ftr);
          else article.appendChild(box);
        }
      });

      /* Helpfulness feedback widget */
      var fbStore = storageGet(FEEDBACK_KEY, {});
      var fb = document.createElement("div");
      fb.className = "atlas-feedback";
      var label = document.createElement("span");
      label.textContent = "Kya yeh page helpful tha?";
      fb.appendChild(label);

      ["👍 Yes", "👎 Needs work"].forEach(function (txt, idx) {
        var b = document.createElement("button");
        b.type = "button";
        b.textContent = txt;
        var val = idx === 0 ? "yes" : "no";
        if (fbStore[path] === val) b.classList.add("is-selected");
        b.addEventListener("click", function () {
          var map = storageGet(FEEDBACK_KEY, {});
          map[path] = val;
          storageSet(FEEDBACK_KEY, map);
          fb.querySelectorAll("button").forEach(function (x) { x.classList.remove("is-selected"); });
          b.classList.add("is-selected");
          note.textContent = val === "yes" ? "Shukriya! 🎉" : "Noted — GitHub issue se bata sakte ho kya improve karein.";
        });
        fb.appendChild(b);
      });

      var note = document.createElement("span");
      note.style.opacity = "0.8";
      fb.appendChild(note);

      var issueLink = document.createElement("a");
      issueLink.style.marginLeft = "auto";
      issueLink.target = "_blank";
      issueLink.rel = "noopener";
      issueLink.href =
        "https://github.com/23f2003236/AI-Engineering/issues/new?template=bug_report.md&title=" +
        encodeURIComponent("[Feedback]: " + document.title) +
        "&body=" +
        encodeURIComponent("Page URL: " + window.location.href + "\n\nFeedback:\n");
      issueLink.textContent = "🐞 Report issue on GitHub";
      fb.appendChild(issueLink);

      var ftr2 = article.querySelector(".md-content__footer");
      if (ftr2) article.insertBefore(fb, ftr2);
      else article.appendChild(fb);
    }
  }

  document$.subscribe(enhanceArticle);

  /* ------------------------------------------------------------------
     4. Gamified Progress Dashboard (progress.md)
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
    var partTotals = {};
    var partDone = {};
    var ul = document.createElement("ul");
    ul.className = "atlas-progress__list";

    registry.chapters.forEach(function (ch) {
      var part = (ch.title.split(":")[0] || "Core").trim();
      partTotals[part] = (partTotals[part] || 0) + 1;

      var li = document.createElement("li");
      li.className = "atlas-progress__item";
      var link = document.createElement("a");
      link.href = relSiteUrlFromCurrent(ch.path);
      link.textContent = ch.title;
      li.appendChild(link);

      var status = document.createElement("span");
      if (isCompleted(ch.path)) {
        done++;
        partDone[part] = (partDone[part] || 0) + 1;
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
    var streak = computeStreak();
    var xp = computeXP();
    var lastVisited = storageGet(LAST_VISITED_KEY, null);

    body.innerHTML = "";

    /* Gamified summary cards */
    var stats = document.createElement("div");
    stats.className = "atlas-stats-bar";
    [
      { val: pct + "% (" + done + "/" + total + ")", lbl: "Chapters Completed" },
      { val: xp + " XP", lbl: "Engineering XP" },
      { val: "🔥 " + streak + " day(s)", lbl: "Active Study Streak" }
    ].forEach(function (item) {
      var card = document.createElement("div");
      card.className = "atlas-stat";
      card.innerHTML = "<strong>" + item.val + "</strong><span>" + item.lbl + "</span>";
      stats.appendChild(card);
    });
    body.appendChild(stats);

    if (lastVisited && lastVisited.path) {
      var cont = document.createElement("p");
      cont.innerHTML = "▶️ <strong>Continue where you left off:</strong> <a href='" + lastVisited.path + "'>" + lastVisited.title + "</a>";
      body.appendChild(cont);
    }

    var bar = document.createElement("div");
    bar.className = "atlas-progress__bar";
    var fill = document.createElement("div");
    fill.className = "atlas-progress__bar-fill";
    fill.style.width = pct + "%";
    bar.appendChild(fill);
    body.appendChild(bar);

    /* Badges */
    var badges = document.createElement("div");
    badges.className = "atlas-badges";
    var badgeDefs = [
      { label: "🚀 First Step (1+ ch)", ok: done >= 1 },
      { label: "🐍 Python & CS Builder (5+ ch)", ok: done >= 5 },
      { label: "🔍 RAG Specialist (P09 done)", ok: (partDone["P09"] || 0) >= 4 },
      { label: "🤖 Agent Architect (P10-13)", ok: ((partDone["P10"] || 0) + (partDone["P11"] || 0) + (partDone["P12"] || 0) + (partDone["P13"] || 0)) >= 4 },
      { label: "🏆 Atlas Finisher (25+ ch)", ok: done >= 25 }
    ];
    badgeDefs.forEach(function (b) {
      var span = document.createElement("span");
      span.className = "atlas-badge" + (b.ok ? " is-earned" : "");
      span.textContent = b.label;
      badges.appendChild(span);
    });
    body.appendChild(badges);

    /* Export / Import / Copy Controls */
    var tools = document.createElement("div");
    tools.className = "atlas-quiz__actions";
    tools.style.marginBottom = "1rem";

    var copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "atlas-complete";
    copyBtn.style.marginTop = "0";
    copyBtn.textContent = "📋 Copy Progress";
    copyBtn.addEventListener("click", function () {
      var summary = "AI Engineering Atlas Progress: " + done + "/" + total + " chapters (" + pct + "%) | " + xp + " XP | Streak: " + streak + "d";
      if (navigator.clipboard) navigator.clipboard.writeText(summary);
      copyBtn.textContent = "✓ Copied!";
      setTimeout(function () { copyBtn.textContent = "📋 Copy Progress"; }, 1800);
    });

    var exportBtn = document.createElement("button");
    exportBtn.type = "button";
    exportBtn.className = "atlas-complete";
    exportBtn.style.marginTop = "0";
    exportBtn.textContent = "⬇️ Export JSON";
    exportBtn.addEventListener("click", function () {
      var payload = {
        completed: completionMap(),
        studyDays: storageGet(STREAK_KEY, []),
        flashcards: storageGet(CARDS_KEY, {}),
        track: storageGet(TRACK_KEY, null)
      };
      var blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
      var a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "atlas-progress-backup.json";
      a.click();
    });

    var importLabel = document.createElement("label");
    importLabel.className = "atlas-complete";
    importLabel.style.marginTop = "0";
    importLabel.textContent = "⬆️ Import JSON";
    var fileIn = document.createElement("input");
    fileIn.type = "file";
    fileIn.accept = ".json";
    fileIn.style.display = "none";
    fileIn.addEventListener("change", function () {
      var f = fileIn.files && fileIn.files[0];
      if (!f) return;
      var reader = new FileReader();
      reader.onload = function () {
        try {
          var parsed = JSON.parse(reader.result);
          if (parsed.completed) storageSet(COMPLETION_KEY, parsed.completed);
          if (parsed.studyDays) storageSet(STREAK_KEY, parsed.studyDays);
          if (parsed.flashcards) storageSet(CARDS_KEY, parsed.flashcards);
          if (parsed.track) storageSet(TRACK_KEY, parsed.track);
          buildProgressDashboard();
        } catch (err) {
          alert("Invalid JSON backup file.");
        }
      };
      reader.readAsText(f);
    });
    importLabel.appendChild(fileIn);

    tools.appendChild(copyBtn);
    tools.appendChild(exportBtn);
    tools.appendChild(importLabel);
    body.appendChild(tools);

    body.appendChild(ul);
  }

  document$.subscribe(buildProgressDashboard);

  /* ------------------------------------------------------------------
     5. Start Here 3-Track Wizard (index.md)
  ------------------------------------------------------------------ */
  var TRACK_PLANS = {
    crash: {
      name: "30-Day GenAI App Crash Course",
      desc: "Working devs ke liye fast track: Python refresher → LLM APIs → NVIDIA NIM → FastAPI → RAG → Project 03.",
      steps: [
        { title: "P02: Python Engineering & Async", path: "python/async-concurrency/" },
        { title: "P06: LLM API Fundamentals", path: "generative-ai/llm-api-fundamentals/" },
        { title: "P07: NVIDIA Setup & First Call", path: "nvidia-nim/nvidia-setup/" },
        { title: "P08: AI APIs with FastAPI", path: "fastapi/ai-apis-fastapi/" },
        { title: "P09: RAG Introduction & Hybrid Retrieval", path: "rag/rag-introduction/" },
        { title: "P18: Build Project 03 & 04", path: "projects/" }
      ]
    },
    sprint: {
      name: "90-Day AI Engineer Job Sprint",
      desc: "Interview + Portfolio focused: Python + SQL + RAG + LangGraph + MCP + System Design + Mock Interviews.",
      steps: [
        { title: "P02: Python + Testing + Pydantic", path: "python/python-engineering/" },
        { title: "P04: SQL Essentials & 51 Exercises", path: "databases/sql-exercises/" },
        { title: "P05: Transformers & LLM Internals", path: "deep-learning/transformers/" },
        { title: "P09: Production RAG & Evaluation", path: "rag/evaluation-production/" },
        { title: "P11 & P12: LangGraph + MCP", path: "langgraph/graph-fundamentals/" },
        { title: "P16 & P17: DSA + AI System Design", path: "system-design/ai-system-designs/" },
        { title: "P19: Career Hub & Mock Interview", path: "interview-preparation/ai-engineer-interview-guide/" }
      ]
    },
    complete: {
      name: "6-Month Complete Zero-to-Pro Path",
      desc: "Absolute beginners ke liye full first-principles journey — CS se lekar Fine-Tuning, Capstone & Career Hub tak.",
      steps: [
        { title: "P01: Computer Science & Git", path: "computer-science/computer-fundamentals/" },
        { title: "P02: Python Zero to Advanced", path: "python/python-fundamentals/" },
        { title: "P03: Maths & ML Foundations", path: "mathematics/linear-algebra-essentials/" },
        { title: "P04: DBMS, SQL & pgvector", path: "databases/dbms-fundamentals/" },
        { title: "P05–09: DL, GenAI, NIM, FastAPI & RAG", path: "rag/" },
        { title: "P10–15: LangChain, LangGraph, MCP, Agents, DevOps", path: "agentic-ai/" },
        { title: "P20–23: Local LLMs, LoRA, Evals & Frontends", path: "local-llms/" }
      ]
    }
  };

  function initTrackWizard() {
    var box = document.getElementById("atlas-wizard");
    if (!box || box.dataset.ready) return;
    box.dataset.ready = "1";

    var saved = storageGet(TRACK_KEY, null);
    var html =
      "<h3>🎯 Start Here — Apna Learning Track Chuno</h3>" +
      "<div class='atlas-flashcard__controls'>" +
      "<label>Level: <select id='wiz-level'><option value='beginner'>Absolute Beginner</option><option value='dev'>Know Python / Backend</option></select></label>" +
      "<label>Goal: <select id='wiz-goal'><option value='job'>AI Engineer Job</option><option value='app'>Build GenAI App Fast</option><option value='full'>Deep Mastery</option></select></label>" +
      "<button type='button' id='wiz-go' class='atlas-complete' style='margin-top:0'>Recommend Track</button>" +
      "</div><div id='wiz-out'></div>";
    box.innerHTML = html;

    var renderPlan = function (key) {
      var plan = TRACK_PLANS[key] || TRACK_PLANS.sprint;
      storageSet(TRACK_KEY, key);
      var out = box.querySelector("#wiz-out");
      var listHtml = plan.steps.map(function (s) {
        var mark = isCompleted(s.path) ? "✅" : "⬜";
        return "<li>" + mark + " <a href='" + relSiteUrlFromCurrent(s.path) + "'>" + s.title + "</a></li>";
      }).join("");
      out.innerHTML = "<p><strong>" + plan.name + "</strong> — " + plan.desc + "</p><ul>" + listHtml + "</ul>";
    };

    box.querySelector("#wiz-go").addEventListener("click", function () {
      var lvl = box.querySelector("#wiz-level").value;
      var goal = box.querySelector("#wiz-goal").value;
      var pick = goal === "app" ? "crash" : (lvl === "beginner" || goal === "full" ? "complete" : "sprint");
      renderPlan(pick);
    });
    if (saved) renderPlan(saved);
  }

  document$.subscribe(initTrackWizard);

  /* ------------------------------------------------------------------
     6. Interactive Knowledge Graph (atlas-graph.md)
  ------------------------------------------------------------------ */
  function initKnowledgeGraph() {
    var canvas = document.getElementById("atlas-graph-canvas");
    if (!canvas || canvas.dataset.ready) return;
    canvas.dataset.ready = "1";

    var statsEl = document.getElementById("atlas-graph-stats");
    var searchEl = document.getElementById("atlas-graph-search");
    var resetBtn = document.getElementById("atlas-graph-reset");
    var tip = document.getElementById("atlas-graph-tooltip");
    var ctx = canvas.getContext("2d");

    loadGraphData().then(function (data) {
      if (!data || !data.nodes) {
        if (statsEl) statsEl.textContent = "Could not load graph.json";
        return;
      }
      var width = canvas.clientWidth || 760;
      var height = 520;
      canvas.width = width;
      canvas.height = height;

      var nodes = data.nodes.map(function (n, idx) {
        var angle = (idx / data.nodes.length) * Math.PI * 2;
        var rad = 110 + (idx % 5) * 35;
        return {
          url: n.url,
          title: n.title,
          part: n.part,
          reading_min: n.reading_min,
          x: width / 2 + Math.cos(angle) * rad,
          y: height / 2 + Math.sin(angle) * rad,
          vx: 0,
          vy: 0
        };
      });
      var byUrl = {};
      nodes.forEach(function (n) { byUrl[n.url] = n; });
      var edges = data.edges.filter(function (e) { return byUrl[e.source] && byUrl[e.target]; });

      /* Run quick static force layout with gentle central gravity */
      for (var iter = 0; iter < 160; iter++) {
        for (var i = 0; i < nodes.length; i++) {
          var a = nodes[i];
          a.vx += (width / 2 - a.x) * 0.018;
          a.vy += (height / 2 - a.y) * 0.018;
          for (var j = i + 1; j < nodes.length; j++) {
            var b = nodes[j];
            var dx = a.x - b.x;
            var dy = a.y - b.y;
            var d2 = dx * dx + dy * dy + 40;
            if (d2 > 14000) continue;
            var f = 95 / d2;
            a.vx += dx * f; a.vy += dy * f;
            b.vx -= dx * f; b.vy -= dy * f;
          }
        }
        edges.forEach(function (e) {
          var s = byUrl[e.source], t = byUrl[e.target];
          var dx = t.x - s.x, dy = t.y - s.y;
          s.vx += dx * 0.024; s.vy += dy * 0.024;
          t.vx -= dx * 0.024; t.vy -= dy * 0.024;
        });
        nodes.forEach(function (n) {
          n.vx *= 0.72; n.vy *= 0.72;
          n.x = Math.max(32, Math.min(width - 32, n.x + n.vx));
          n.y = Math.max(32, Math.min(height - 32, n.y + n.vy));
        });
      }

      if (statsEl) statsEl.textContent = nodes.length + " chapters · " + edges.length + " connections";

      var hovered = null;
      var query = "";
      function draw() {
        var dark = schemeIsDark();
        ctx.clearRect(0, 0, width, height);
        ctx.lineWidth = 1;
        ctx.strokeStyle = dark ? "rgba(148,163,184,0.18)" : "rgba(71,85,105,0.2)";
        edges.forEach(function (e) {
          var s = byUrl[e.source], t = byUrl[e.target];
          ctx.beginPath(); ctx.moveTo(s.x, s.y); ctx.lineTo(t.x, t.y); ctx.stroke();
        });
        nodes.forEach(function (n) {
          var match = !query || n.title.toLowerCase().indexOf(query) !== -1 || n.part.toLowerCase().indexOf(query) !== -1;
          var r = hovered === n ? 8 : (match && query ? 7 : 4.5);
          ctx.beginPath();
          ctx.arc(n.x, n.y, r, 0, Math.PI * 2);
          ctx.fillStyle = hovered === n ? "#fbbf24" : (match ? (dark ? "#38bdf8" : "#0284c7") : "rgba(148,163,184,0.25)");
          ctx.fill();
          if (hovered === n || (query && match)) {
            ctx.font = "11px Segoe UI, sans-serif";
            ctx.fillStyle = dark ? "#f8fafc" : "#0f172a";
            ctx.fillText(n.title.slice(0, 28), n.x + 10, n.y + 4);
          }
        });
      }

      function pickNode(ev) {
        var rect = canvas.getBoundingClientRect();
        var mx = (ev.clientX - rect.left) * (canvas.width / rect.width);
        var my = (ev.clientY - rect.top) * (canvas.height / rect.height);
        var best = null, bestD = 144;
        nodes.forEach(function (n) {
          var d = (n.x - mx) * (n.x - mx) + (n.y - my) * (n.y - my);
          if (d < bestD) { bestD = d; best = n; }
        });
        return best;
      }

      canvas.addEventListener("mousemove", function (ev) {
        var n = pickNode(ev);
        if (n !== hovered) { hovered = n; draw(); }
        if (n && tip) {
          tip.hidden = false;
          tip.style.left = (ev.offsetX + 12) + "px";
          tip.style.top = (ev.offsetY + 12) + "px";
          tip.textContent = n.title + " (" + n.part + " · " + n.reading_min + " min)";
          canvas.style.cursor = "pointer";
        } else if (tip) {
          tip.hidden = true;
          canvas.style.cursor = "grab";
        }
      });
      canvas.addEventListener("click", function (ev) {
        var n = pickNode(ev);
        if (n) window.location.href = relSiteUrlFromCurrent(n.url);
      });
      var a11yBox = document.getElementById("atlas-graph-a11y-list");
      function renderA11yList() {
        if (!a11yBox) return;
        var matching = nodes.filter(function (n) {
          return !query || n.title.toLowerCase().indexOf(query) !== -1 || n.part.toLowerCase().indexOf(query) !== -1;
        });
        if (!matching.length) {
          a11yBox.innerHTML = "<p>No matching chapters found.</p>";
          return;
        }
        var degree = {};
        edges.forEach(function (e) {
          degree[e.source] = (degree[e.source] || 0) + 1;
          degree[e.target] = (degree[e.target] || 0) + 1;
        });
        var ul = document.createElement("ul");
        ul.className = "atlas-graph-a11y-list";
        matching.forEach(function (n) {
          var li = document.createElement("li");
          var a = document.createElement("a");
          a.href = relSiteUrlFromCurrent(n.url);
          a.textContent = n.title;
          var meta = document.createElement("small");
          meta.textContent = " (" + n.part + " · " + (degree[n.url] || 0) + " links)";
          li.appendChild(a);
          li.appendChild(meta);
          ul.appendChild(li);
        });
        a11yBox.innerHTML = "";
        a11yBox.appendChild(ul);
      }

      if (searchEl) {
        searchEl.addEventListener("input", function () {
          query = searchEl.value.trim().toLowerCase();
          draw();
          renderA11yList();
        });
      }
      if (resetBtn) {
        resetBtn.addEventListener("click", function () {
          query = "";
          if (searchEl) searchEl.value = "";
          hovered = null;
          draw();
          renderA11yList();
        });
      }
      draw();
      renderA11yList();
    });
  }

  document$.subscribe(initKnowledgeGraph);

  /* ------------------------------------------------------------------
     7. Flashcards Spaced-Repetition App (flashcards.md)
  ------------------------------------------------------------------ */
  function initFlashcards() {
    var app = document.getElementById("atlas-flashcards-app");
    if (!app || app.dataset.ready) return;
    app.dataset.ready = "1";

    loadFlashcardsData().then(function (data) {
      if (!data || !data.cards || !data.cards.length) {
        app.innerHTML = "<p>No flashcards found yet.</p>";
        return;
      }
      var cards = data.cards;
      var parts = Array.from(new Set(cards.map(function (c) { return c.part; }))).sort();
      var idx = 0;
      var flipped = false;
      var filtered = cards.slice();

      app.innerHTML =
        "<div class='atlas-flashcard__controls'>" +
        "<select id='fc-part' aria-label='Filter flashcards by Part'><option value='all'>All Parts (" + cards.length + " cards)</option>" +
        parts.map(function (p) { return "<option value='" + p + "'>" + p + "</option>"; }).join("") +
        "</select>" +
        "<button type='button' id='fc-weak' class='atlas-complete' style='margin-top:0'>Weak Cards First</button>" +
        "<button type='button' id='fc-due' class='atlas-complete' style='margin-top:0'>🎯 Daily 10-Card Drill</button>" +
        "<span id='fc-counter'></span>" +
        "</div>" +
        "<div class='atlas-flashcard' id='fc-card'></div>" +
        "<div class='atlas-quiz__actions'>" +
        "<button type='button' id='fc-flip' class='atlas-complete' style='margin-top:0'>Flip Answer</button>" +
        "<button type='button' id='fc-again' class='atlas-complete' style='margin-top:0'>Again</button>" +
        "<button type='button' id='fc-good' class='atlas-complete' style='margin-top:0'>Good (+1)</button>" +
        "<button type='button' id='fc-easy' class='atlas-complete' style='margin-top:0'>Easy (+2)</button>" +
        "</div>";

      var paint = function () {
        var cardEl = app.querySelector("#fc-card");
        var cnt = app.querySelector("#fc-counter");
        if (!filtered.length) {
          cardEl.innerHTML = "<p>No cards in this filter.</p>";
          return;
        }
        if (idx >= filtered.length) idx = 0;
        var c = filtered[idx];
        var boxMap = storageGet(CARDS_KEY, {});
        var box = boxMap[c.id] || 0;
        var diffBadge = c.difficulty ? " · <span class='atlas-pill atlas-pill--diff'>" + c.difficulty + "</span>" : "";
        var tagStr = Array.isArray(c.tags) && c.tags.length ? " · <code>" + c.tags.slice(0, 3).join("</code> <code>") + "</code>" : "";
        cnt.textContent = "Card " + (idx + 1) + "/" + filtered.length + " · Leitner Box " + box;
        cardEl.innerHTML =
          "<p><small>" + c.chapter + diffBadge + tagStr + "</small></p>" +
          "<h3>" + c.question + "</h3>" +
          (flipped ? "<hr><p><strong>Answer:</strong> " + c.answer + "</p><p><a href='" + relSiteUrlFromCurrent(c.url) + "'>Open chapter →</a></p>" : "<p style='opacity:0.7'>Think of your answer, then click Flip Answer.</p>");
      };

      var advance = function (delta) {
        if (!filtered.length) return;
        var c = filtered[idx];
        var boxMap = storageGet(CARDS_KEY, {});
        boxMap[c.id] = delta === 0 ? 0 : Math.min(5, (boxMap[c.id] || 0) + delta);
        storageSet(CARDS_KEY, boxMap);
        recordStudyDay();
        flipped = false;
        idx = (idx + 1) % filtered.length;
        paint();
      };

      app.querySelector("#fc-part").addEventListener("change", function (e) {
        var val = e.target.value;
        filtered = val === "all" ? cards.slice() : cards.filter(function (c) { return c.part === val; });
        idx = 0; flipped = false; paint();
      });
      app.querySelector("#fc-weak").addEventListener("click", function () {
        var boxMap = storageGet(CARDS_KEY, {});
        var partVal = app.querySelector("#fc-part").value;
        var base = partVal === "all" ? cards.slice() : cards.filter(function (c) { return c.part === partVal; });
        filtered = base.sort(function (a, b) {
          return (boxMap[a.id] || 0) - (boxMap[b.id] || 0);
        });
        idx = 0; flipped = false; paint();
      });
      app.querySelector("#fc-due").addEventListener("click", function () {
        var boxMap = storageGet(CARDS_KEY, {});
        filtered = cards.slice().sort(function (a, b) { return (boxMap[a.id] || 0) - (boxMap[b.id] || 0); }).slice(0, 10);
        idx = 0; flipped = false; paint();
      });
      app.querySelector("#fc-flip").addEventListener("click", function () { flipped = !flipped; paint(); });
      app.querySelector("#fc-again").addEventListener("click", function () { advance(0); });
      app.querySelector("#fc-good").addEventListener("click", function () { advance(1); });
      app.querySelector("#fc-easy").addEventListener("click", function () { advance(2); });
      paint();
    });
  }

  document$.subscribe(initFlashcards);

  /* ------------------------------------------------------------------
     8. Glossary Filter + VRAM Calculator + Mock Interview Simulator
  ------------------------------------------------------------------ */
  function initPageWidgets() {
    var statEls = document.querySelectorAll("[data-atlas-stat]");
    var projBox = document.getElementById("atlas-projects-table");
    if (statEls.length || (projBox && !projBox.dataset.hydrated)) {
      loadStatsData().then(function (st) {
        if (!st) return;
        var map = {
          parts: st.parts + " Parts",
          pages: st.pages + " Pages",
          projects_tests: st.projects + " Projects",
          cards_notebooks: st.flashcards + " Cards",
          cheatsheets_desc: st.cheatsheets + " one-page interview revision sheets (Print / PDF ready)",
          flashcards_desc: st.flashcards + " auto-synced Q&A cards + " + st.notebooks + " executable notebooks",
          glossary_desc: st.glossary_terms + " core AI/RAG/Systems terms with quick filter & tooltips",
          sql_desc: st.sql_exercises + " Exercises",
          rag_desc: "Deepest Module — " + st.rag_chapters + " Chapters",
          career_desc: "Role Map, " + st.interview_qas + " Q&As, Resume (.docx), 90-Day Plan"
        };
        document.querySelectorAll("[data-atlas-stat]").forEach(function (el) {
          var k = el.getAttribute("data-atlas-stat");
          if (Object.prototype.hasOwnProperty.call(map, k)) {
            el.textContent = map[k];
          }
        });
        var barProj = document.querySelector('[data-atlas-stat="projects_tests"]');
        if (barProj && barProj.nextElementSibling) {
          barProj.nextElementSibling.textContent = st.tests + " CI Tests (" + st.tests_total_including_live + " incl. Live NIM)";
        }
        var barCards = document.querySelector('[data-atlas-stat="cards_notebooks"]');
        if (barCards && barCards.nextElementSibling) {
          barCards.nextElementSibling.textContent = st.quizzes + " Quizzes · " + st.notebooks + " Notebooks";
        }
        if (projBox && !projBox.dataset.hydrated && Array.isArray(st.project_details)) {
          projBox.dataset.hydrated = "1";
          var rows = st.project_details.map(function (p) {
            return "<tr>" +
              "<td>" + p.num + "</td>" +
              "<td><a href='" + relSiteUrlFromCurrent("projects/" + p.walkthrough) + "'>" + p.name + "</a> (<code>projects/" + p.folder + "</code>)</td>" +
              "<td>" + p.stack + "</td>" +
              "<td><strong>" + p.tests_ci_mock + "</strong> CI mock · <strong>" + p.tests_total + "</strong> total (+ " + p.live_smoke + " live)</td>" +
              "</tr>";
          }).join("");
          projBox.innerHTML =
            "<table><thead><tr><th>#</th><th>Project &amp; Walkthrough</th><th>Core Stack</th><th>Collected Tests (Total: " +
            st.tests + " CI / " + st.tests_total_including_live + " total)</th></tr></thead><tbody>" +
            rows + "</tbody></table>";
        }
      });
    }

    var glosIn = document.getElementById("atlas-glossary-filter");
    if (glosIn && !glosIn.dataset.ready) {
      glosIn.dataset.ready = "1";
      glosIn.addEventListener("input", function () {
        var q = glosIn.value.trim().toLowerCase();
        var rows = document.querySelectorAll("#atlas-glossary-list tbody tr");
        rows.forEach(function (tr) {
          tr.style.display = tr.textContent.toLowerCase().indexOf(q) !== -1 ? "" : "none";
        });
      });
    }

    var vramBox = document.getElementById("atlas-vram-calc");
    if (vramBox && !vramBox.dataset.ready) {
      vramBox.dataset.ready = "1";
      vramBox.innerHTML =
        "<h4>🧮 GPU VRAM Fit Calculator</h4>" +
        "<div class='atlas-flashcard__controls'>" +
        "<label>Model Params (B): <input id='vr-p' type='number' value='8' min='1' max='405' style='width:70px'></label>" +
        "<label>Precision: <select id='vr-q'><option value='2'>FP16 / BF16 (2 B/param)</option><option value='1'>INT8 (1 B/param)</option><option value='0.5' selected>4-bit GGUF/AWQ (0.5 B/param)</option></select></label>" +
        "<label>KV Overhead (%): <input id='vr-kv' type='number' value='20' min='5' max='100' style='width:65px'></label>" +
        "</div><p id='vr-out'></p>";
      var calc = function () {
        var p = Number(vramBox.querySelector("#vr-p").value) || 8;
        var bpp = Number(vramBox.querySelector("#vr-q").value) || 0.5;
        var ov = Number(vramBox.querySelector("#vr-kv").value) || 20;
        var weightsGb = p * bpp;
        var totalGb = weightsGb * (1 + ov / 100);
        var gpu = totalGb <= 8 ? "8 GB (RTX 4060 / Colab T4 16GB)" : (totalGb <= 24 ? "24 GB (RTX 3090/4090 / A10G)" : (totalGb <= 80 ? "80 GB (A100/H100)" : "Multi-GPU tensor parallel"));
        vramBox.querySelector("#vr-out").innerHTML = "<strong>Weights:</strong> " + weightsGb.toFixed(1) + " GB · <strong>Total Est VRAM:</strong> " + totalGb.toFixed(1) + " GB → <strong>Suggested GPU:</strong> " + gpu;
      };
      ["vr-p", "vr-q", "vr-kv"].forEach(function (id) { vramBox.querySelector("#" + id).addEventListener("input", calc); });
      calc();
    }

    var mockBox = document.getElementById("atlas-mock-interview");
    if (mockBox && !mockBox.dataset.ready) {
      mockBox.dataset.ready = "1";
      var WEAK_KEY = "atlas-mock-weak-topics";
      var readWeak = function () {
        try {
          var raw = JSON.parse(localStorage.getItem(WEAK_KEY) || "{}");
          return raw && typeof raw === "object" ? raw : {};
        } catch (e) {
          return {};
        }
      };
      var writeWeak = function (obj) {
        try {
          localStorage.setItem(WEAK_KEY, JSON.stringify(obj));
        } catch (e) {}
      };
      var escHtml = function (s) {
        return String(s || "")
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;");
      };
      loadFlashcardsData().then(function (data) {
        if (!data || !data.cards || !data.cards.length) return;
        var pool = data.cards;
        var parts = Array.from(new Set(pool.map(function (c) { return c.part || "general"; }))).sort();
        var current = null;
        var revealed = false;
        var secs = 120;
        var timer = null;
        var sessionPts = 0;
        var sessionAnswered = 0;
        var partOpts = '<option value="__all__">All Parts (' + pool.length + ' cards)</option>' +
          parts.map(function (p) { return '<option value="' + escHtml(p) + '">' + escHtml(p) + '</option>'; }).join("");
        mockBox.innerHTML =
          "<div class='atlas-flashcard__controls'>" +
          "<label for='mi-part' class='atlas-sr-only'>Filter Part</label><select id='mi-part'>" + partOpts + "</select>" +
          "<label for='mi-mode' class='atlas-sr-only'>Order</label><select id='mi-mode'><option value='random'>Random from Deck</option><option value='weak'>Weak Topics First</option></select>" +
          "<button type='button' id='mi-next' class='atlas-complete' style='margin-top:0'>Start / Next Question</button>" +
          "<span id='mi-timer' style='font-weight:700'>02:00</span>" +
          "</div><div class='atlas-flashcard' id='mi-card'><p>Select a Part (or All Parts) and click Start to draw a timed question from the full " + pool.length + "-card deck.</p></div>" +
          "<div class='atlas-flashcard__controls'>" +
          "<button type='button' id='mi-reveal' class='atlas-complete' style='margin-top:0'>Reveal Model Answer</button>" +
          "<button type='button' id='mi-nailed' class='atlas-complete' style='margin-top:0;display:none'>Nailed (2)</button>" +
          "<button type='button' id='mi-partial' class='atlas-complete' style='margin-top:0;display:none'>Partial (1)</button>" +
          "<button type='button' id='mi-missed' class='atlas-complete' style='margin-top:0;display:none'>Missed (0)</button>" +
          "</div><div id='mi-summary' class='atlas-callout'></div>";

        var renderSummary = function () {
          var weak = readWeak();
          var rows = Object.keys(weak).map(function (k) {
            var item = weak[k];
            var weight = (item.missed || 0) * 2 + (item.partial || 0) - Math.floor((item.nailed || 0) / 2);
            return { topic: k, weight: weight, missed: item.missed || 0, partial: item.partial || 0, nailed: item.nailed || 0 };
          }).filter(function (r) { return r.missed > 0 || r.partial > 0; }).sort(function (a, b) { return b.weight - a.weight; });
          var weakHtml = rows.length
            ? "<strong>Weak Topics to Revise:</strong> " + rows.slice(0, 6).map(function (r) {
                return escHtml(r.topic) + " (missed:" + r.missed + ", partial:" + r.partial + ")";
              }).join(" · ")
            : "No weak topics logged yet. Reveal an answer and score yourself!";
          var scoreLine = sessionAnswered ? " | <strong>Session Score:</strong> " + sessionPts + "/" + (sessionAnswered * 2) : "";
          mockBox.querySelector("#mi-summary").innerHTML =
            "<div>" + weakHtml + scoreLine + "</div>" +
            (Object.keys(weak).length ? "<div style='margin-top:0.5rem'><button type='button' id='mi-reset-weak' class='atlas-complete' style='margin-top:0;font-size:0.78rem'>Reset Weak Topics</button></div>" : "");
          var rst = mockBox.querySelector("#mi-reset-weak");
          if (rst) {
            rst.addEventListener("click", function () {
              try { localStorage.removeItem(WEAK_KEY); } catch (e) {}
              renderSummary();
            });
          }
        };

        var setRateVisible = function (show) {
          ["#mi-nailed", "#mi-partial", "#mi-missed"].forEach(function (sel) {
            mockBox.querySelector(sel).style.display = show ? "inline-block" : "none";
          });
        };

        var drawQ = function () {
          var partVal = mockBox.querySelector("#mi-part").value;
          var modeVal = mockBox.querySelector("#mi-mode").value;
          var candidates = partVal === "__all__" ? pool : pool.filter(function (c) { return (c.part || "general") === partVal; });
          if (!candidates.length) candidates = pool;
          if (modeVal === "weak") {
            var weak = readWeak();
            var weighted = [];
            candidates.forEach(function (c) {
              var key = c.part || c.chapter || "general";
              var wObj = weak[key] || {};
              var weight = 1 + (wObj.missed || 0) * 3 + (wObj.partial || 0);
              for (var i = 0; i < Math.min(weight, 8); i++) weighted.push(c);
            });
            current = weighted[Math.floor(Math.random() * weighted.length)];
          } else {
            current = candidates[Math.floor(Math.random() * candidates.length)];
          }
          revealed = false;
          setRateVisible(false);
          secs = 120;
          if (timer) clearInterval(timer);
          mockBox.querySelector("#mi-timer").textContent = "02:00";
          timer = setInterval(function () {
            secs = Math.max(0, secs - 1);
            var m = String(Math.floor(secs / 60)).padStart(2, "0");
            var s = String(secs % 60).padStart(2, "0");
            mockBox.querySelector("#mi-timer").textContent = m + ":" + s;
            if (secs === 0) clearInterval(timer);
          }, 1000);
          mockBox.querySelector("#mi-card").innerHTML =
            "<p><small>" + escHtml(current.part || "") + " · " + escHtml(current.chapter) + "</small></p><h3>" + escHtml(current.question) + "</h3>";
        };

        var recordScore = function (bucket, pts) {
          if (!current || !revealed) return;
          var weak = readWeak();
          var key = current.part || current.chapter || "general";
          if (!weak[key]) weak[key] = { nailed: 0, partial: 0, missed: 0 };
          weak[key][bucket] = (weak[key][bucket] || 0) + 1;
          writeWeak(weak);
          sessionPts += pts;
          sessionAnswered += 1;
          renderSummary();
          drawQ();
        };

        mockBox.querySelector("#mi-next").addEventListener("click", drawQ);
        mockBox.querySelector("#mi-reveal").addEventListener("click", function () {
          if (!current) return;
          revealed = true;
          if (timer) clearInterval(timer);
          setRateVisible(true);
          mockBox.querySelector("#mi-card").innerHTML =
            "<p><small>" + escHtml(current.part || "") + " · " + escHtml(current.chapter) + "</small></p><h3>" + escHtml(current.question) + "</h3><hr><p>" + escHtml(current.answer) + "</p>";
        });
        mockBox.querySelector("#mi-nailed").addEventListener("click", function () { recordScore("nailed", 2); });
        mockBox.querySelector("#mi-partial").addEventListener("click", function () { recordScore("partial", 1); });
        mockBox.querySelector("#mi-missed").addEventListener("click", function () { recordScore("missed", 0); });
        renderSummary();
      });
    }
  }

  document$.subscribe(initPageWidgets);

  /* ------------------------------------------------------------------
     9. Theme Preset Selector + Snowfall + Random Chapter + Shortcuts (?)
  ------------------------------------------------------------------ */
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
    setTimeout(function () { renderMermaid(true); }, 100);
  }

  function openRandomChapter() {
    loadGraphData().then(function (data) {
      if (!data || !data.nodes) return;
      var nonIndex = data.nodes.filter(function (n) { return n.path.indexOf("index.md") === -1; });
      if (!nonIndex.length) return;
      var pick = nonIndex[Math.floor(Math.random() * nonIndex.length)];
      window.location.href = relSiteUrlFromCurrent(pick.url);
    });
  }

  function initThemeAndGlobalUI() {
    var topProg = document.querySelector(".md-progress");
    if (topProg && !topProg.getAttribute("aria-label")) {
      topProg.setAttribute("aria-label", "Page loading progress");
    }
    if (document.querySelector(".atlas-theme-bar")) return;

    var currentScheme = document.body.getAttribute("data-md-color-scheme") || "slate";
    var savedTheme = storageGet(THEME_KEY, currentScheme === "default" ? "light" : "black");
    applyThemePreset(savedTheme);

    var bar = document.createElement("div");
    bar.className = "atlas-theme-bar";
    bar.setAttribute("aria-label", "Theme, snowfall, and shortcuts");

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
    select.addEventListener("change", function () { applyThemePreset(select.value); });

    var motionQuery = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;
    var reduceMotion = !!(motionQuery && motionQuery.matches);
    var snowEnabled = storageGet(SNOW_KEY, true);
    var snowBtn = document.createElement("button");
    snowBtn.type = "button";
    var paintSnowBtn = function () {
      if (reduceMotion) {
        snowBtn.textContent = "❄️ Motion Off";
        snowBtn.title = "Disabled automatically by system reduced-motion setting";
        snowBtn.setAttribute("aria-label", "Snowfall disabled by reduced-motion preference");
        snowBtn.setAttribute("aria-pressed", "false");
        return;
      }
      snowBtn.textContent = snowEnabled ? "❄️ Snow: On" : "❄️ Snow: Off";
      snowBtn.title = "Toggle background snowfall";
      snowBtn.setAttribute("aria-label", snowEnabled ? "Turn off background snowfall" : "Turn on background snowfall");
      snowBtn.setAttribute("aria-pressed", snowEnabled ? "true" : "false");
    };
    paintSnowBtn();

    var randBtn = document.createElement("button");
    randBtn.type = "button";
    randBtn.title = "Random chapter (R)";
    randBtn.textContent = "🎲";
    randBtn.addEventListener("click", openRandomChapter);

    var helpBtn = document.createElement("button");
    helpBtn.type = "button";
    helpBtn.title = "Keyboard shortcuts (?)";
    helpBtn.textContent = "?";

    bar.appendChild(select);
    bar.appendChild(snowBtn);
    bar.appendChild(randBtn);
    bar.appendChild(helpBtn);
    document.body.appendChild(bar);

    /* Shortcuts Modal */
    var modal = document.createElement("div");
    modal.className = "atlas-shortcut-modal";
    modal.innerHTML =
      "<div class='atlas-shortcut-modal__panel'>" +
      "<h3>⌨️ Keyboard Shortcuts</h3>" +
      "<ul>" +
      "<li><code>/</code> or <code>s</code> — Search entire book</li>" +
      "<li><code>r</code> — Kuch Naya Padho (Random chapter)</li>" +
      "<li><code>?</code> — Open / close shortcuts</li>" +
      "<li><code>Esc</code> — Close dialogs</li>" +
      "</ul>" +
      "<button type='button' id='atlas-sc-close' class='atlas-complete' style='margin-top:0.4rem'>Close</button>" +
      "</div>";
    document.body.appendChild(modal);
    helpBtn.addEventListener("click", function () { modal.classList.toggle("is-open"); });
    modal.querySelector("#atlas-sc-close").addEventListener("click", function () { modal.classList.remove("is-open"); });
    modal.addEventListener("click", function (ev) { if (ev.target === modal) modal.classList.remove("is-open"); });

    document.addEventListener("keydown", function (ev) {
      var tag = (ev.target && ev.target.tagName) ? ev.target.tagName.toLowerCase() : "";
      if (tag === "input" || tag === "textarea" || tag === "select") return;
      if (ev.key === "?") {
        ev.preventDefault();
        modal.classList.toggle("is-open");
      } else if (ev.key === "Escape") {
        modal.classList.remove("is-open");
      } else if (ev.key === "r" && !ev.ctrlKey && !ev.metaKey) {
        openRandomChapter();
      }
    });

    /* Subtle Snowfall Canvas */
    var canvas = document.createElement("canvas");
    canvas.id = "atlas-snow";
    canvas.setAttribute("aria-hidden", "true");
    document.body.appendChild(canvas);
    var ctx = canvas.getContext("2d");
    var flakes = [];
    var rafId = null;

    function resize() { canvas.width = window.innerWidth; canvas.height = window.innerHeight; }
    function seedFlakes() {
      flakes = [];
      var count = Math.min(48, Math.max(22, Math.floor(window.innerWidth / 32)));
      for (var i = 0; i < count; i++) {
        flakes.push({
          x: Math.random() * canvas.width, y: Math.random() * canvas.height,
          r: 0.9 + Math.random() * 1.6, vy: 0.35 + Math.random() * 0.65,
          vx: (Math.random() - 0.5) * 0.35, alpha: 0.25 + Math.random() * 0.4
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
        f.y += f.vy; f.x += f.vx + Math.sin(f.y * 0.015) * 0.2;
        if (f.y > canvas.height + 4) { f.y = -4; f.x = Math.random() * canvas.width; }
        if (f.x > canvas.width + 4) f.x = -4;
        if (f.x < -4) f.x = canvas.width + 4;
        ctx.beginPath();
        ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
        ctx.fillStyle = dark ? "rgba(226, 232, 240, " + f.alpha + ")" : "rgba(3, 105, 161, " + (f.alpha * 0.55) + ")";
        ctx.fill();
      }
      rafId = window.requestAnimationFrame(drawSnow);
    }
    function syncSnow() {
      paintSnowBtn();
      canvas.style.display = (snowEnabled && !reduceMotion) ? "block" : "none";
      if (snowEnabled && !reduceMotion && !rafId) {
        resize();
        if (!flakes.length) seedFlakes();
        drawSnow();
      } else if ((!snowEnabled || reduceMotion) && rafId) {
        window.cancelAnimationFrame(rafId);
        rafId = null;
        if (ctx) ctx.clearRect(0, 0, canvas.width, canvas.height);
      }
    }

    snowBtn.addEventListener("click", function () {
      if (reduceMotion) return;
      snowEnabled = !snowEnabled;
      storageSet(SNOW_KEY, snowEnabled);
      syncSnow();
    });
    if (motionQuery && motionQuery.addEventListener) {
      motionQuery.addEventListener("change", function (ev) {
        reduceMotion = !!ev.matches;
        syncSnow();
      });
    }
    window.addEventListener("resize", function () { resize(); seedFlakes(); });
    syncSnow();
  }

  /* ------------------------------------------------------------------
     10. Site-Wide Glossary Hover Tooltips (First Occurrence Per Page)
  ------------------------------------------------------------------ */
  var _glossaryCache = null;
  var _glossaryPromise = null;
  function loadGlossaryData() {
    if (_glossaryCache) return Promise.resolve(_glossaryCache);
    if (_glossaryPromise) return _glossaryPromise;
    _glossaryPromise = fetch(assetUrl("assets/data/glossary.json"))
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) { _glossaryCache = d; return d; })
      .catch(function () { return null; });
    return _glossaryPromise;
  }

  var _activePopover = null;
  function hideGlossaryPopover() {
    if (_activePopover && _activePopover.parentNode) {
      _activePopover.parentNode.removeChild(_activePopover);
    }
    _activePopover = null;
  }

  function showGlossaryPopover(target) {
    hideGlossaryPopover();
    var pop = document.createElement("div");
    pop.className = "atlas-tooltip-popover";
    pop.setAttribute("role", "tooltip");
    var term = target.getAttribute("data-term") || "";
    var def = target.getAttribute("data-def") || "";
    var ex = target.getAttribute("data-ex") || "";
    var url = target.getAttribute("data-url") || "";
    var titleEl = document.createElement("strong");
    titleEl.textContent = term;
    var defEl = document.createElement("p");
    defEl.textContent = def;
    pop.appendChild(titleEl);
    pop.appendChild(defEl);
    if (ex) {
      var exEl = document.createElement("p");
      var em = document.createElement("em");
      em.textContent = "Example: ";
      exEl.appendChild(em);
      exEl.appendChild(document.createTextNode(ex));
      pop.appendChild(exEl);
    }
    if (url) {
      var linkEl = document.createElement("a");
      linkEl.href = relSiteUrlFromCurrent(url);
      linkEl.textContent = "Read chapter ->";
      pop.appendChild(linkEl);
    }
    document.body.appendChild(pop);
    var rect = target.getBoundingClientRect();
    var popW = pop.offsetWidth || 320;
    var popH = pop.offsetHeight || 120;
    var left = Math.min(Math.max(8, rect.left), window.innerWidth - popW - 12);
    var top = (rect.bottom + 8 + popH > window.innerHeight && rect.top - popH - 8 > 8)
      ? (rect.top - popH - 8)
      : (rect.bottom + 8);
    pop.style.left = left + "px";
    pop.style.top = top + "px";
    _activePopover = pop;
  }

  function initGlossaryTooltips() {
    hideGlossaryPopover();
    var path = window.location.pathname || "";
    if (path.indexOf("/glossary") !== -1) return;
    var root = document.querySelector(".md-content__inner");
    if (!root || root.dataset.glossaryDone) return;
    root.dataset.glossaryDone = "1";

    loadGlossaryData().then(function (data) {
      if (!data || !Array.isArray(data.terms)) return;
      var entries = [];
      data.terms.forEach(function (t) {
        var candidates = [t.term].concat(Array.isArray(t.aliases) ? t.aliases : []);
        candidates.forEach(function (rawPhrase) {
          var clean = String(rawPhrase || "").replace(/`/g, "").replace(/\s*\([^)]*\)\s*/g, " ").trim();
          if (clean.length < 3 || clean.indexOf("/") !== -1) return;
          if (!/^[A-Za-z0-9][A-Za-z0-9 ._-]*$/.test(clean)) return;
          entries.push({ phrase: clean, entry: t });
        });
      });
      entries.sort(function (a, b) { return b.phrase.length - a.phrase.length; });

      var skipSelector = "pre, code, kbd, samp, script, style, textarea, input, select, " +
        "h1, h2, h3, h4, h5, h6, a, button, th, .mermaid, .arithmatex, .MathJax, mjx-container, " +
        ".atlas-quiz, .atlas-flashcard, .atlas-meta-strip, .atlas-stats-bar, #atlas-glossary-list, .atlas-glossary-term";

      var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
        acceptNode: function (node) {
          if (!node.nodeValue || !node.nodeValue.trim()) return NodeFilter.FILTER_REJECT;
          var el = node.parentElement;
          if (!el || el.closest(skipSelector)) return NodeFilter.FILTER_REJECT;
          return NodeFilter.FILTER_ACCEPT;
        }
      });

      var textNodes = [];
      while (walker.nextNode()) textNodes.push(walker.currentNode);

      var seenCanonical = {};
      var totalWrapped = 0;
      textNodes.forEach(function (node) {
        if (totalWrapped >= 35) return;
        var text = node.nodeValue;
        var bestMatch = null;
        for (var i = 0; i < entries.length; i++) {
          var item = entries[i];
          var canon = item.entry.term;
          if (seenCanonical[canon]) continue;
          var esc = item.phrase.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
          var flags = item.phrase.length <= 3 ? "" : "i";
          var re = new RegExp("\\b" + esc + "\\b", flags);
          var m = re.exec(text);
          if (m && (!bestMatch || m.index < bestMatch.index)) {
            bestMatch = { index: m.index, length: m[0].length, matched: m[0], entry: item.entry };
            if (m.index === 0) break;
          }
        }
        if (!bestMatch) return;
        seenCanonical[bestMatch.entry.term] = true;
        totalWrapped++;
        var before = document.createTextNode(text.slice(0, bestMatch.index));
        var abbr = document.createElement("abbr");
        abbr.className = "atlas-glossary-term";
        abbr.tabIndex = 0;
        abbr.textContent = bestMatch.matched;
        abbr.setAttribute("data-term", bestMatch.entry.term);
        abbr.setAttribute("data-def", bestMatch.entry.definition);
        abbr.setAttribute("data-ex", bestMatch.entry.example || "");
        abbr.setAttribute("data-url", bestMatch.entry.url || "");
        abbr.setAttribute("aria-label", bestMatch.entry.term + ": " + bestMatch.entry.definition);
        var after = document.createTextNode(text.slice(bestMatch.index + bestMatch.length));
        var frag = document.createDocumentFragment();
        frag.appendChild(before);
        frag.appendChild(abbr);
        frag.appendChild(after);
        node.parentNode.replaceChild(frag, node);
      });
    });
  }

  document.addEventListener("mouseenter", function (ev) {
    var abbr = ev.target && ev.target.closest ? ev.target.closest("abbr.atlas-glossary-term") : null;
    if (abbr) showGlossaryPopover(abbr);
  }, true);
  document.addEventListener("focusin", function (ev) {
    var abbr = ev.target && ev.target.closest ? ev.target.closest("abbr.atlas-glossary-term") : null;
    if (abbr) showGlossaryPopover(abbr);
  });
  document.addEventListener("click", function (ev) {
    var abbr = ev.target && ev.target.closest ? ev.target.closest("abbr.atlas-glossary-term") : null;
    if (abbr) {
      ev.preventDefault();
      showGlossaryPopover(abbr);
    } else if (_activePopover && !_activePopover.contains(ev.target)) {
      hideGlossaryPopover();
    }
  });
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") hideGlossaryPopover();
  });

  document$.subscribe(initThemeAndGlobalUI);
  document$.subscribe(initGlossaryTooltips);
})();
