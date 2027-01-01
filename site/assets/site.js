// PURPOSE: Connect the Base Liquidator pages to the tour, the definition popups, the copy boxes, the live status area, and the block chart.
(function () {
  "use strict";

  var tour = window.BaseLiquidatorTour;
  var live = window.BaseLiquidatorLive;
  var config = window.BaseLiquidatorConfig || {};

  function safeStorage() {
    try {
      var probe = "__base_liquidator_probe__";
      window.localStorage.setItem(probe, "1");
      window.localStorage.removeItem(probe);
      return window.localStorage;
    } catch (err) {
      return null;
    }
  }

  var storage = safeStorage();

  /* Definition popups */
  function initDefinitions() {
    var dialog = document.getElementById("term-dialog");
    if (!dialog || !tour) {
      return;
    }
    var title = document.getElementById("term-dialog-title");
    var body = document.getElementById("term-dialog-body");
    var close = document.getElementById("term-dialog-close");
    var lastTrigger = null;

    function openTerm(term, trigger) {
      var entry = tour.glossaryFor(term);
      if (!entry) {
        return;
      }
      lastTrigger = trigger || null;
      title.textContent = entry.label;
      body.textContent = entry.text;
      if (typeof dialog.showModal === "function") {
        dialog.showModal();
      } else {
        dialog.setAttribute("open", "open");
      }
      if (close) {
        close.focus();
      }
    }

    function closeDialog() {
      if (typeof dialog.close === "function") {
        dialog.close();
      } else {
        dialog.removeAttribute("open");
      }
    }

    document.querySelectorAll("[data-term]").forEach(function (button) {
      button.addEventListener("click", function () {
        openTerm(button.getAttribute("data-term"), button);
      });
    });

    if (close) {
      close.addEventListener("click", closeDialog);
    }

    dialog.addEventListener("close", function () {
      if (lastTrigger && typeof lastTrigger.focus === "function") {
        lastTrigger.focus();
      }
    });

    dialog.addEventListener("click", function (event) {
      if (event.target === dialog) {
        closeDialog();
      }
    });
  }

  /* Copy boxes */
  function initCopyBoxes() {
    document.querySelectorAll("[data-copy]").forEach(function (button) {
      button.addEventListener("click", function () {
        var box = button.closest(".copy-box");
        var code = box ? box.querySelector("code") : null;
        if (!code) {
          return;
        }
        var text = code.textContent || "";
        var label = button.textContent;
        function mark(ok) {
          button.textContent = ok ? "Copied" : "Copy failed: select the text";
          if (ok) {
            window.setTimeout(function () {
              button.textContent = label;
            }, 2000);
          }
        }
        if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
          navigator.clipboard.writeText(text).then(function () {
            mark(true);
          }).catch(function () {
            mark(false);
          });
        } else {
          mark(false);
        }
      });
    });
  }

  /* Guided tour */
  function initTour() {
    var card = document.getElementById("tour-card");
    if (!card || !tour) {
      return;
    }
    var total = tour.STEPS.length;
    var state = tour.loadProgress(storage, total);
    var title = document.getElementById("tour-step-title");
    var number = document.getElementById("tour-step-number");
    var body = document.getElementById("tour-step-body");
    var fill = document.getElementById("tour-progress-fill");
    var label = document.getElementById("tour-progress-label");
    var track = document.getElementById("tour-progress-track");
    var back = document.getElementById("tour-back");
    var next = document.getElementById("tour-next");
    var skip = document.getElementById("tour-skip");
    var statusLine = document.getElementById("tour-status");
    var resume = document.getElementById("tour-resume");
    var resumeButton = document.getElementById("tour-resume-button");

    function render() {
      var step = tour.STEPS[state.step];
      number.textContent = "Step " + (state.step + 1) + " of " + total;
      title.textContent = step.title;
      body.textContent = "";
      step.body.forEach(function (paragraph) {
        var p = document.createElement("p");
        p.textContent = paragraph;
        body.appendChild(p);
      });
      if (step.terms && step.terms.length > 0) {
        var list = document.createElement("p");
        list.className = "note";
        list.appendChild(document.createTextNode("Plain-words definitions for this step: "));
        step.terms.forEach(function (term, index) {
          var entry = tour.glossaryFor(term);
          if (!entry) {
            return;
          }
          if (index > 0) {
            list.appendChild(document.createTextNode(", "));
          }
          var btn = document.createElement("button");
          btn.type = "button";
          btn.className = "term-btn";
          btn.setAttribute("data-term", entry.id);
          btn.textContent = entry.label;
          btn.addEventListener("click", function () {
            var dialog = document.getElementById("term-dialog");
            if (!dialog) {
              return;
            }
            var dTitle = document.getElementById("term-dialog-title");
            var dBody = document.getElementById("term-dialog-body");
            var dClose = document.getElementById("term-dialog-close");
            dTitle.textContent = entry.label;
            dBody.textContent = entry.text;
            if (typeof dialog.showModal === "function") {
              dialog.showModal();
            } else {
              dialog.setAttribute("open", "open");
            }
            if (dClose) {
              dClose.focus();
            }
          });
          list.appendChild(btn);
        });
        body.appendChild(list);
      }
      var percent = tour.progressPercent(state.step, total);
      fill.style.width = percent + "%";
      label.textContent = "Step " + (state.step + 1) + " of " + total + " · " + percent + "% complete";
      if (track) {
        track.setAttribute("aria-valuenow", String(percent));
        track.setAttribute("aria-valuetext", "Step " + (state.step + 1) + " of " + total);
      }
      back.disabled = state.step === 0;
      next.textContent = state.step === total - 1 ? "Finish the tour" : "Next step";
      if (skip) {
        skip.hidden = state.step === total - 1;
      }
    }

    function remember() {
      tour.saveProgress(storage, state, total);
    }

    back.addEventListener("click", function () {
      state.step = tour.prevStep(state.step, total);
      state.finished = false;
      remember();
      render();
      if (statusLine) {
        statusLine.textContent = "Went back to step " + (state.step + 1) + " of " + total + ". Your place is saved on this device.";
      }
    });

    next.addEventListener("click", function () {
      if (state.step === total - 1) {
        state.finished = true;
        remember();
        if (statusLine) {
          statusLine.textContent = "Tour finished. Your place is saved on this device.";
        }
        if (resume) {
          resume.hidden = false;
        }
        return;
      }
      state.step = tour.nextStep(state.step, total);
      remember();
      render();
      if (statusLine) {
        statusLine.textContent = "Moved to step " + (state.step + 1) + " of " + total + ". Your place is saved on this device.";
      }
    });

    if (skip) {
      skip.addEventListener("click", function () {
        state.skipped = true;
        remember();
        card.hidden = true;
        if (statusLine) {
          statusLine.textContent = "Tour skipped. You can come back to step " + (state.step + 1) + " at any time.";
        }
        if (resume) {
          resume.hidden = false;
        }
      });
    }

    if (resumeButton) {
      resumeButton.addEventListener("click", function () {
        state.skipped = false;
        card.hidden = false;
        remember();
        render();
        if (resume) {
          resume.hidden = true;
        }
      });
    }

    if (state.step > 0 || state.skipped || state.finished) {
      if (!state.skipped) {
        if (statusLine) {
          statusLine.textContent = "Welcome back. The tour resumes at step " + (state.step + 1) + " of " + total + ", where you stopped on this device.";
        }
      }
      if (state.finished && resume) {
        resume.hidden = false;
      }
      if (state.step === total - 1 && resume) {
        resume.hidden = false;
      }
    }

    if (state.step > 0 && state.finished && !state.skipped) {
      state.step = 0;
      render();
    } else {
      render();
    }
  }

  /* Block chart */
  function drawChart(readings) {
    var svg = document.getElementById("block-chart");
    var tableBody = document.getElementById("block-table-body");
    if (!svg || !tableBody) {
      return;
    }
    var ns = "http://www.w3.org/2000/svg";
    var width = 720;
    var height = 360;
    var left = 130;
    var right = 24;
    var top = 96;
    var bottom = 84;
    var plotW = width - left - right;
    var plotH = height - top - bottom;
    svg.textContent = "";
    svg.setAttribute("viewBox", "0 0 " + width + " " + height);

    function add(tag, attrs, text) {
      var node = document.createElementNS(ns, tag);
      Object.keys(attrs).forEach(function (key) {
        node.setAttribute(key, attrs[key]);
      });
      if (text) {
        node.textContent = text;
      }
      svg.appendChild(node);
      return node;
    }

    add("text", { x: width / 2, y: 30, "text-anchor": "middle", class: "chart-title" }, "Base network block number for each successful reading in this visit");
    add("text", { x: 130, y: 62, class: "chart-legend" }, "Each blue bar shows one successful Base block reading");
    add("rect", { x: width - 168, y: 50, width: 14, height: 14, class: "chart-bar" });
    add("text", { x: width - 148, y: 62, class: "chart-legend" }, "Bar height is the Base block number");
    add("text", { x: left + plotW / 2, y: height - 22, "text-anchor": "middle", class: "chart-axis" }, "Reading number from first to latest during this visit");
    add("text", { x: 16, y: top + plotH / 2, "text-anchor": "middle", class: "chart-axis", transform: "rotate(-90 16 " + (top + plotH / 2) + ")" }, "Block number reported by the public Base network");
    add("line", { x1: left, y1: top, x2: left, y2: top + plotH, stroke: "#46586b", "stroke-width": 1 });
    add("line", { x1: left, y1: top + plotH, x2: left + plotW, y2: top + plotH, stroke: "#46586b", "stroke-width": 1 });

    tableBody.textContent = "";
    if (readings.length === 0) {
      add("text", { x: left + plotW / 2, y: top + plotH / 2, "text-anchor": "middle", class: "chart-axis" }, "No successful reading has arrived yet during this visit");

      var emptyRow = document.createElement("tr");
      var emptyCell = document.createElement("td");
      emptyCell.colSpan = 2;
      emptyCell.textContent = "No successful reading yet during this visit.";
      emptyRow.appendChild(emptyCell);
      tableBody.appendChild(emptyRow);
      return;
    }

    var values = readings.map(function (r) { return r.value; });
    var min = Math.min.apply(null, values);
    var max = Math.max.apply(null, values);
    var span = max - min || 1;
    var slot = plotW / readings.length;
    var barW = Math.min(64, slot * 0.62);

    readings.forEach(function (reading, index) {
      var h = Math.max(6, ((reading.value - min) / span) * (plotH - 30) + 10);
      var x = left + slot * index + (slot - barW) / 2;
      var y = top + plotH - h;
      add("rect", { x: x, y: y, width: barW, height: h, class: "chart-bar", rx: 4 });
      add("text", { x: x + barW / 2, y: y - 8, "text-anchor": "middle", class: "chart-data" }, "Reading " + (index + 1) + " shows block " + reading.value.toLocaleString("en-US"));
      add("text", { x: x + barW / 2, y: top + plotH + 22, "text-anchor": "middle", class: "chart-axis" }, "Reading " + (index + 1) + " in this visit");

      var row = document.createElement("tr");
      var c1 = document.createElement("td");
      c1.textContent = "Reading " + (index + 1) + " in this visit";
      var c2 = document.createElement("td");
      c2.textContent = "Base network block " + reading.value.toLocaleString("en-US");
      row.appendChild(c1);
      row.appendChild(c2);
      tableBody.appendChild(row);
    });
  }

  /* Live status */
  function initLive() {
    if (!live) {
      return;
    }
    var hasStatus = !!document.getElementById("status-block-value");
    if (!hasStatus) {
      return;
    }
    var readings = [];
    var lastBlock = null;

    live.readBlock(config.RPC_URLS).then(function (block) {
      var balancePromise = live.readBalance(config.RPC_URLS, config.OPERATOR_ADDRESS);
      var keeperPromise = live.readKeeper(config.KEEPER_STATUS_URL);
      var blockView = live.formatBlock(block);
      if (blockView.status === "ok" && blockView.value !== lastBlock) {
        lastBlock = blockView.value;
        readings.push({ value: blockView.value });
        if (readings.length > 8) {
          readings.shift();
        }
        drawChart(readings);
      }
      return Promise.all([balancePromise, keeperPromise]).then(function (rest) {
        live.applyToDocument(document, {
          block: blockView,
          balance: live.formatBalance(rest[0]),
          keeper: live.formatKeeper(rest[1])
        });
      });
    });
    drawChart(readings);
  }

  function start() {
    initDefinitions();
    initCopyBoxes();
    initTour();
    initLive();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
