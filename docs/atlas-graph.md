---
title: Interactive Knowledge Graph
description: Visual interactive graph of all chapters and cross-links across AI Engineering Atlas.
tags:
  - garden
---

# 🕸️ Interactive Knowledge Graph

Pure AI Engineering Atlas ke chapters aur unke internal connections ka live interactive map. Kisi bhi node par hover karke title/reading time dekho, aur **click** karke seedha us chapter par jump karo!

<div class="atlas-graph-wrap">
  <div class="atlas-graph-toolbar">
    <input id="atlas-graph-search" type="search" placeholder="Filter node (e.g. rag, langgraph, sql)..." aria-label="Filter graph nodes" />
    <button id="atlas-graph-reset" type="button" class="atlas-complete" style="margin-top:0">Reset View</button>
    <span id="atlas-graph-stats" class="atlas-graph-stats">Loading graph...</span>
  </div>
  <canvas id="atlas-graph-canvas" height="540"></canvas>
  <div id="atlas-graph-tooltip" class="atlas-graph-tooltip" hidden></div>
</div>
