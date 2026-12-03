/* Simulasi Algoritma Dijkstra — Logika Visualisasi & Interaksi */

const appState = {
  initialized: false,
  presetKey: "dasar_5_titik",
  presets: {},
  graph: { name: "", unit: "", nodes: [], edges: [] },
  selectedItem: null, // { type: 'node', id } | { type: 'edge', source, target, relation }
  simulation: null,
  stepIndex: -1,
  playing: false,
  playTimer: null,
  viewBox: { x: 35, y: 25, w: 840, h: 465 },
  dragNode: null,
  panState: null,
};

// ------------------------------------------------------------------
// Utilitas API, Format Angka & Keamanan Teks
// ------------------------------------------------------------------

async function apiRequest(url, method = "GET", payload = null) {
  const options = {
    method,
    headers: { "Content-Type": "application/json" },
  };
  if (payload !== null) {
    const body =
      method === "POST" &&
      url !== "/api/preset" &&
      appState.initialized
        ? { preset_key: appState.presetKey, graph: appState.graph, ...payload }
        : payload;
    options.body = JSON.stringify(body);
  }
  const resp = await fetch(url, options);
  const data = await resp.json();
  if (!resp.ok) {
    throw new Error(data.error || "Terjadi kesalahan pada sistem.");
  }
  return data;
}

function showToast(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => toast.classList.add("hidden"), 3000);
}

function escapeHtml(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function nodeDisplayName(nodeId) {
  const node = appState.graph.nodes.find((n) => n.id === nodeId);
  if (!node) return nodeId;
  return node.properties?.nama || node.id;
}

function shortNodeCode(node) {
  if (node.id.length <= 3) return node.id.toUpperCase();
  const raw = node.id.replace(/[^a-zA-Z0-9]/g, "").toUpperCase();
  return raw.slice(0, 4) || "TTK";
}

function formatWeight(value, includeUnit = true) {
  if (value === null || value === undefined) return "∞";
  const rounded = Number.isInteger(value) ? value : Number(value.toFixed(2));
  const unit = appState.graph.unit || "";
  return includeUnit && unit ? `${rounded} ${unit}` : `${rounded}`;
}

// ------------------------------------------------------------------
// Sinkronisasi Pilihan Titik
// ------------------------------------------------------------------

function syncPresetState(snapshot, resetDefaults = false) {
  appState.initialized = true;
  appState.presetKey = snapshot.preset_key;
  appState.presets = snapshot.presets;
  appState.graph = snapshot.graph;

  document.querySelectorAll(".preset-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.preset === appState.presetKey);
  });

  document.getElementById("presetBadge").textContent =
    `${appState.graph.nodes.length} Titik`;

  populateSelectOptions(resetDefaults);
  renderSelectionInspector();
  renderGraph();
}

function populateSelectOptions(usePresetDefaults = false) {
  const nodes = appState.graph.nodes;
  const nodeOpts = nodes
    .map(
      (n) =>
        `<option value="${escapeHtml(n.id)}">${escapeHtml(nodeDisplayName(n.id))}</option>`
    )
    .join("");

  const simStart = document.getElementById("simStart");
  const simTarget = document.getElementById("simTarget");
  const prevStart = simStart.value;
  const prevTarget = simTarget.value;

  simStart.innerHTML = nodeOpts;
  simTarget.innerHTML = `${nodeOpts}<option value="">(Semua Titik di Peta)</option>`;

  const presetMeta = appState.presets[appState.presetKey];
  if (usePresetDefaults && presetMeta) {
    simStart.value = presetMeta.default_start;
    simTarget.value = presetMeta.default_target;
  } else {
    if (nodes.some((n) => n.id === prevStart)) simStart.value = prevStart;
    if (prevTarget === "" || nodes.some((n) => n.id === prevTarget)) {
      simTarget.value = prevTarget;
    }
  }

  document.getElementById("newEdgeSrc").innerHTML = nodeOpts;
  document.getElementById("newEdgeDst").innerHTML = nodeOpts;
  if (nodes.length > 1) {
    document.getElementById("newEdgeDst").value = nodes[1].id;
  }
}

// ------------------------------------------------------------------
// Pengelompokan Jalur Bersih (Gabung Jalur Dua Arah Seimbang)
// ------------------------------------------------------------------

function buildVisualEdges(edges) {
  const items = [];
  const consumed = new Set();

  edges.forEach((edge, idx) => {
    if (consumed.has(idx)) return;

    const reverseIdx = edges.findIndex(
      (other, j) =>
        j > idx &&
        !consumed.has(j) &&
        other.source === edge.target &&
        other.target === edge.source &&
        other.weight === edge.weight
    );

    if (reverseIdx !== -1) {
      consumed.add(idx);
      consumed.add(reverseIdx);
      items.push({
        source: edge.source,
        target: edge.target,
        weight: edge.weight,
        relation: edge.relation,
        isTwoWay: true,
        directedOnly: false,
      });
    } else {
      consumed.add(idx);
      const hasOppositeDiff = edges.some(
        (other) => other.source === edge.target && other.target === edge.source
      );
      items.push({
        source: edge.source,
        target: edge.target,
        weight: edge.weight,
        relation: edge.relation,
        isTwoWay: false,
        directedOnly: true,
        hasOppositeDiff,
      });
    }
  });

  return items;
}

function computeLineGeometry(src, dst, curveOffset, directedArrow) {
  const r = 27;
  if (src.id === dst.id) {
    const d = `M ${src.x + 12} ${src.y - r + 2} C ${src.x + 48} ${src.y - 72}, ${src.x - 48} ${src.y - 72}, ${src.x - 12} ${src.y - r + 2}`;
    return { d, lx: src.x, ly: src.y - 62 };
  }

  const dx = dst.x - src.x;
  const dy = dst.y - src.y;
  const dist = Math.hypot(dx, dy) || 1;
  const nx = -dy / dist;
  const ny = dx / dist;

  const mx = (src.x + dst.x) / 2 + nx * curveOffset;
  const my = (src.y + dst.y) / 2 + ny * curveOffset;

  const sDx = mx - src.x;
  const sDy = my - src.y;
  const sLen = Math.hypot(sDx, sDy) || 1;
  const sx = src.x + (sDx / sLen) * r;
  const sy = src.y + (sDy / sLen) * r;

  const endPad = directedArrow ? r + 5 : r;
  const eDx = dst.x - mx;
  const eDy = dst.y - my;
  const eLen = Math.hypot(eDx, eDy) || 1;
  const ex = dst.x - (eDx / eLen) * endPad;
  const ey = dst.y - (eDy / eLen) * endPad;

  const d =
    curveOffset === 0
      ? `M ${sx} ${sy} L ${ex} ${ey}`
      : `M ${sx} ${sy} Q ${mx} ${my} ${ex} ${ey}`;

  const t = curveOffset === 0 ? 0.5 : 0.4;
  const omt = 1 - t;
  const lx =
    curveOffset === 0
      ? (sx + ex) / 2
      : omt * omt * sx + 2 * omt * t * mx + t * t * ex;
  const ly =
    curveOffset === 0
      ? (sy + ey) / 2
      : omt * omt * sy + 2 * omt * t * my + t * t * ey;

  return { d, lx, ly };
}

function getSimulationVisualState() {
  if (!appState.simulation || appState.stepIndex < 0) {
    return null;
  }
  const sim = appState.simulation;
  const step = sim.steps[appState.stepIndex];
  const isFinalStep = appState.stepIndex === sim.steps.length - 1;

  const pathSet = new Set(isFinalStep && sim.found ? sim.path : []);
  const pathPairs = [];
  if (isFinalStep && sim.found && sim.path.length > 1) {
    for (let i = 0; i < sim.path.length - 1; i++) {
      pathPairs.push([sim.path[i], sim.path[i + 1]]);
    }
  }

  return {
    step,
    isFinalStep,
    current: step.current,
    updatedNode: step.updated_node,
    activeEdge: step.active_edge,
    frontierIds: new Set((step.candidates || step.frontier || []).map((f) => f.id)),
    visitedIds: new Set(step.settled || step.visited || []),
    distances: step.distances || {},
    previous: step.parents || step.previous || {},
    pathSet,
    pathPairs,
  };
}

function renderGraph() {
  const edgesLayer = document.getElementById("edgesLayer");
  const nodesLayer = document.getElementById("nodesLayer");
  const svg = document.getElementById("graphSvg");
  const vb = appState.viewBox;
  svg.setAttribute("viewBox", `${vb.x} ${vb.y} ${vb.w} ${vb.h}`);

  const simState = getSimulationVisualState();
  const simStartId = document.getElementById("simStart").value;
  const simTargetId = document.getElementById("simTarget").value;

  const visualEdges = buildVisualEdges(appState.graph.edges);
  let edgesHtml = "";

  for (const vEdge of visualEdges) {
    const srcNode = appState.graph.nodes.find((n) => n.id === vEdge.source);
    const dstNode = appState.graph.nodes.find((n) => n.id === vEdge.target);
    if (!srcNode || !dstNode) continue;

    // Tentukan apakah sisi ini cocok dengan langkah aktif atau rute hasil (termasuk arah panah)
    let drawFrom = srcNode;
    let drawTo = dstNode;
    let statusClass = "";
    let markerAttr = "";
    const curveOffset = vEdge.hasOppositeDiff ? 24 : 0;

    if (simState) {
      const pathMatch = simState.pathPairs.find(
        ([u, v]) =>
          (u === vEdge.source && v === vEdge.target) ||
          (vEdge.isTwoWay && u === vEdge.target && v === vEdge.source)
      );

      const activeMatch =
        simState.activeEdge &&
        ((simState.activeEdge[0] === vEdge.source &&
          simState.activeEdge[1] === vEdge.target) ||
          (vEdge.isTwoWay &&
            simState.activeEdge[0] === vEdge.target &&
            simState.activeEdge[1] === vEdge.source));

      if (pathMatch) {
        drawFrom = pathMatch[0] === srcNode.id ? srcNode : dstNode;
        drawTo = drawFrom === srcNode ? dstNode : srcNode;
        statusClass = "is-path";
        markerAttr = 'marker-end="url(#arrow-path)"';
      } else if (activeMatch) {
        drawFrom = simState.activeEdge[0] === srcNode.id ? srcNode : dstNode;
        drawTo = drawFrom === srcNode ? dstNode : srcNode;
        if (simState.step.action === "relax") {
          statusClass = "is-relax";
          markerAttr = 'marker-end="url(#arrow-relax)"';
        } else {
          statusClass = "is-skip";
          markerAttr = 'marker-end="url(#arrow-skip)"';
        }
      } else if (vEdge.directedOnly) {
        markerAttr = 'marker-end="url(#arrow-default)"';
      }
    } else if (vEdge.directedOnly) {
      markerAttr = 'marker-end="url(#arrow-default)"';
    }

    const isSelected =
      appState.selectedItem?.type === "edge" &&
      ((appState.selectedItem.source === vEdge.source &&
        appState.selectedItem.target === vEdge.target) ||
        (vEdge.isTwoWay &&
          appState.selectedItem.source === vEdge.target &&
          appState.selectedItem.target === vEdge.source));

    if (isSelected) statusClass += " is-selected";

    const geom = computeLineGeometry(
      drawFrom,
      drawTo,
      curveOffset,
      Boolean(markerAttr)
    );
    const labelStr = formatWeight(vEdge.weight, false);
    const pillW = Math.max(28, labelStr.length * 8 + 12);

    edgesHtml += `
      <g class="edge-group"
         data-src="${escapeHtml(vEdge.source)}"
         data-dst="${escapeHtml(vEdge.target)}"
         data-rel="${escapeHtml(vEdge.relation)}"
         data-weight="${vEdge.weight}"
         data-twoway="${vEdge.isTwoWay ? "1" : "0"}">
        <path class="edge-hit" d="${geom.d}"></path>
        <path class="edge-path ${statusClass}" d="${geom.d}" ${markerAttr}></path>
        <rect class="edge-label-pill" x="${geom.lx - pillW / 2}" y="${geom.ly - 11}" width="${pillW}" height="22" rx="7"></rect>
        <text class="edge-label-text" x="${geom.lx}" y="${geom.ly}">${escapeHtml(labelStr)}</text>
      </g>`;
  }
  edgesLayer.innerHTML = edgesHtml;

  let nodesHtml = "";
  for (const node of appState.graph.nodes) {
    const displayName = nodeDisplayName(node.id);
    const nameWidth = Math.max(70, displayName.length * 7.1 + 18);

    const classes = ["node-group"];
    if (
      appState.selectedItem?.type === "node" &&
      appState.selectedItem.id === node.id
    ) {
      classes.push("is-selected");
    }

    if (simState) {
      if (simState.pathSet.has(node.id)) classes.push("is-path");
      if (simState.current === node.id) classes.push("is-active");
      if (simState.frontierIds.has(node.id)) classes.push("is-frontier");
      if (simState.visitedIds.has(node.id)) classes.push("is-visited");
    }

    let roleBadge = "";
    if (node.id === simStartId) {
      roleBadge = `
        <rect x="-22" y="-49" width="44" height="16" rx="8" fill="#059669"></rect>
        <text class="node-role-badge" x="0" y="-41">ASAL</text>`;
    } else if (node.id === simTargetId) {
      roleBadge = `
        <rect x="-27" y="-49" width="54" height="16" rx="8" fill="#e11d48"></rect>
        <text class="node-role-badge" x="0" y="-41">TUJUAN</text>`;
    }

    // Badge jarak sementara langsung di sudut kanan atas titik saat simulasi aktif
    let distBadge = "";
    if (simState) {
      const distVal = simState.distances[node.id];
      const distStr = distVal === null || distVal === undefined ? "∞" : formatWeight(distVal, false);
      const pillW = Math.max(26, distStr.length * 7.6 + 10);
      const isJustUpdated =
        simState.step.action === "relax" && simState.updatedNode === node.id;
      const isSettled = simState.visitedIds.has(node.id);

      let bgClass = "dist-pill-bg";
      let txtClass = "dist-pill-text";
      if (isJustUpdated) {
        bgClass += " is-updated";
        txtClass += " on-solid";
      } else if (isSettled) {
        bgClass += " is-settled";
        txtClass += " on-solid";
      }

      distBadge = `
        <rect class="${bgClass}" x="22" y="-25" width="${pillW}" height="19" rx="9"></rect>
        <text class="${txtClass}" x="${22 + pillW / 2}" y="-15.5">${escapeHtml(distStr)}</text>`;
    }

    nodesHtml += `
      <g class="${classes.join(" ")}" data-id="${escapeHtml(node.id)}" transform="translate(${node.x}, ${node.y})">
        <circle class="node-halo" r="34"></circle>
        <circle class="node-circle" r="27"></circle>
        <text class="node-code" y="0">${escapeHtml(shortNodeCode(node))}</text>
        ${roleBadge}
        ${distBadge}
        <rect class="node-name-bg" x="${-nameWidth / 2}" y="33" width="${nameWidth}" height="22" rx="7"></rect>
        <text class="node-name-text" y="44">${escapeHtml(displayName)}</text>
      </g>`;
  }
  nodesLayer.innerHTML = nodesHtml;

  attachCanvasElementListeners();
}

function clientToSvgPoint(clientX, clientY) {
  const svg = document.getElementById("graphSvg");
  const rect = svg.getBoundingClientRect();
  const vb = appState.viewBox;
  return {
    x: vb.x + ((clientX - rect.left) / rect.width) * vb.w,
    y: vb.y + ((clientY - rect.top) / rect.height) * vb.h,
  };
}

function attachCanvasElementListeners() {
  document.querySelectorAll(".node-group").forEach((el) => {
    el.addEventListener("pointerdown", (ev) => {
      ev.stopPropagation();
      const id = el.dataset.id;
      const node = appState.graph.nodes.find((n) => n.id === id);
      if (!node) return;
      const pt = clientToSvgPoint(ev.clientX, ev.clientY);
      appState.dragNode = {
        id,
        offsetX: node.x - pt.x,
        offsetY: node.y - pt.y,
        moved: false,
      };
    });
  });

  document.querySelectorAll(".edge-group").forEach((el) => {
    el.addEventListener("click", (ev) => {
      ev.stopPropagation();
      appState.selectedItem = {
        type: "edge",
        source: el.dataset.src,
        target: el.dataset.dst,
        relation: el.dataset.rel,
        weight: Number(el.dataset.weight),
        isTwoWay: el.dataset.twoway === "1",
      };
      renderSelectionInspector();
      renderGraph();
      const activeTab = document.querySelector(".tab-btn.active")?.dataset.tab;
      if (activeTab !== "edit") {
        showToast("Jalur dipilih. Buka tab 'Ubah Peta' untuk edit jarak atau hapus.");
      }
    });
  });
}

// ------------------------------------------------------------------
// Kontrol Simulasi & Pembaruan Tabel Pedagogis
// ------------------------------------------------------------------

function stopPlayback() {
  appState.playing = false;
  clearInterval(appState.playTimer);
  appState.playTimer = null;
  document.getElementById("btnPlayPause").textContent = "▶ Putar";
}

function updatePlaybackUI() {
  const sim = appState.simulation;
  const hasSim = Boolean(sim && sim.steps.length > 0);

  document.getElementById("btnStepReset").disabled = !hasSim || appState.stepIndex <= 0;
  document.getElementById("btnStepPrev").disabled = !hasSim || appState.stepIndex <= 0;
  document.getElementById("btnPlayPause").disabled = !hasSim;
  document.getElementById("btnStepNext").disabled =
    !hasSim || appState.stepIndex >= sim.steps.length - 1;
  document.getElementById("btnStepEnd").disabled =
    !hasSim || appState.stepIndex >= sim.steps.length - 1;

  const actionPill = document.getElementById("stepActionPill");

  if (!hasSim) {
    document.getElementById("stepCounter").textContent = "Siap";
    actionPill.classList.add("hidden");
    document.getElementById("stepMessage").innerHTML =
      "Pilih titik awal dan tujuan di panel kanan, lalu klik <strong>Mulai Simulasi</strong>.";
    document.getElementById("frontierChips").innerHTML =
      '<span class="muted-text">Belum ada simulasi berjalan.</span>';
    document.querySelector("#dijkstraTable tbody").innerHTML =
      '<tr><td colspan="4" class="muted-cell">Jalankan simulasi untuk melihat perhitungan jarak.</td></tr>';
    document.getElementById("summaryContent").innerHTML =
      '<p class="muted-text">Rute paling hemat dan total jarak akan muncul di sini.</p>';
    renderGraph();
    return;
  }

  const step = sim.steps[appState.stepIndex];
  document.getElementById("stepCounter").textContent =
    `Langkah ${appState.stepIndex + 1} / ${sim.steps.length}`;
  actionPill.textContent = step.action_label;
  actionPill.className = `action-pill kind-${step.action}`;
  document.getElementById("stepMessage").textContent = step.message;

  // Kandidat terdekat berikutnya
  const chipsEl = document.getElementById("frontierChips");
  const candidates = step.candidates || step.frontier || [];
  if (candidates.length === 0) {
    chipsEl.innerHTML = '<span class="muted-text">Tidak ada kandidat tersisa.</span>';
  } else {
    chipsEl.innerHTML = candidates
      .map((item, idx) => {
        const cls = idx === 0 ? "state-chip is-next" : "state-chip";
        const tag = idx === 0 ? " · terdekat" : "";
        return `<span class="${cls}">${escapeHtml(item.name)} (${escapeHtml(formatWeight(item.distance))})${tag}</span>`;
      })
      .join("");
  }

  // Tabel Catatan Jarak (Titik | Jarak | Lewat | Status)
  const settledSet = new Set(step.settled || step.visited || []);
  const prevMap = step.parents || step.previous || {};
  const tbody = document.querySelector("#dijkstraTable tbody");

  tbody.innerHTML = appState.graph.nodes
    .map((node) => {
      const nid = node.id;
      const dist = step.distances ? step.distances[nid] : null;
      const viaId = prevMap[nid];
      const viaText = viaId ? nodeDisplayName(viaId) : "-";
      const isSettled = settledSet.has(nid);
      const isUpdatedNow = step.action === "relax" && step.updated_node === nid;
      const isCheckedNow = step.action === "no_relax" && step.updated_node === nid;

      let rowClass = "";
      let statusBadge = '<span class="status-tag unseen">Belum</span>';

      if (isUpdatedNow) {
        rowClass = "is-updated";
        statusBadge = '<span class="status-tag updated">Diperbarui</span>';
      } else if (isSettled) {
        rowClass = "is-settled";
        statusBadge = '<span class="status-tag final">Selesai</span>';
      } else if (dist !== null && dist !== undefined) {
        if (isCheckedNow) rowClass = "is-checked";
        statusBadge = '<span class="status-tag waiting">Sementara</span>';
      }

      return `
        <tr class="${rowClass}">
          <td>${escapeHtml(nodeDisplayName(nid))}</td>
          <td><code>${escapeHtml(formatWeight(dist))}</code></td>
          <td>${escapeHtml(viaText)}</td>
          <td>${statusBadge}</td>
        </tr>`;
    })
    .join("");

  renderGraph();
}

function renderAlgorithmSummary(sim) {
  const container = document.getElementById("summaryContent");

  if (!sim.target) {
    const reachable = Object.values(sim.distances).filter((d) => d !== null).length;
    container.innerHTML = `
      <div class="path-chain">
        Jarak terpendek dari <strong>${escapeHtml(nodeDisplayName(sim.start))}</strong>
        ke <strong>${reachable} titik</strong> terjangkau berhasil dihitung pada tabel di atas.
      </div>`;
    return;
  }

  if (!sim.found) {
    container.innerHTML = `
      <div class="path-chain">
        Tidak ditemukan jalur yang menghubungkan
        <strong>${escapeHtml(nodeDisplayName(sim.start))}</strong> ke
        <strong>${escapeHtml(nodeDisplayName(sim.target))}</strong>.
      </div>`;
    return;
  }

  const routeText = sim.path.map((id) => escapeHtml(nodeDisplayName(id))).join(" → ");
  container.innerHTML = `
    <div class="summary-metrics">
      <div class="metric-box">
        <span class="metric-val">${escapeHtml(formatWeight(sim.total_weight))}</span>
        <span class="metric-lbl">Total Jarak</span>
      </div>
      <div class="metric-box">
        <span class="metric-val">${sim.hops}</span>
        <span class="metric-lbl">Jalur Dilewati</span>
      </div>
      <div class="metric-box">
        <span class="metric-val">${sim.order.length}</span>
        <span class="metric-lbl">Titik Diperiksa</span>
      </div>
    </div>
    <div class="path-chain">
      <strong>Rute Terbaik:</strong><br/>
      ${routeText}
    </div>
  `;
}

async function runSimulation({ autoPlay = true, jumpToEnd = false } = {}) {
  stopPlayback();

  const payload = {
    start: document.getElementById("simStart").value,
    target: document.getElementById("simTarget").value || null,
  };

  try {
    const sim = await apiRequest("/api/dijkstra", "POST", payload);
    appState.simulation = sim;
    appState.stepIndex = jumpToEnd ? sim.steps.length - 1 : 0;
    renderAlgorithmSummary(sim);
    updatePlaybackUI();
    if (window.innerWidth <= 1080) {
      document.querySelector(".canvas-stage")?.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
    }
    if (autoPlay && !jumpToEnd && sim.steps.length > 1) {
      startPlayback();
    }
  } catch (err) {
    showToast(err.message);
  }
}

function startPlayback() {
  if (!appState.simulation) return;
  if (appState.stepIndex >= appState.simulation.steps.length - 1) {
    appState.stepIndex = 0;
  }
  appState.playing = true;
  document.getElementById("btnPlayPause").textContent = "⏸ Jeda";
  const delay = Number(document.getElementById("speedSelect").value || 900);

  clearInterval(appState.playTimer);
  appState.playTimer = setInterval(() => {
    if (!appState.simulation) {
      stopPlayback();
      return;
    }
    if (appState.stepIndex < appState.simulation.steps.length - 1) {
      appState.stepIndex += 1;
      updatePlaybackUI();
    } else {
      stopPlayback();
    }
  }, delay);
}

// ------------------------------------------------------------------
// Ubah Peta (Inspektor Titik & Jalur Terpilih)
// ------------------------------------------------------------------

function renderSelectionInspector() {
  const container = document.getElementById("selectionContent");
  const sel = appState.selectedItem;
  if (!sel) {
    container.innerHTML =
      '<p class="muted-text">Klik salah satu titik atau garis jalur di peta untuk mengubah jarak atau menghapusnya.</p>';
    return;
  }

  if (sel.type === "node") {
    const node = appState.graph.nodes.find((n) => n.id === sel.id);
    if (!node) {
      appState.selectedItem = null;
      return renderSelectionInspector();
    }
    container.innerHTML = `
      <div class="result-row">
        <strong>${escapeHtml(nodeDisplayName(node.id))}</strong>
      </div>
      <div class="btn-row">
        <button class="btn btn-secondary" id="btnSetAsStart">Jadikan Asal</button>
        <button class="btn btn-secondary" id="btnSetAsTarget">Jadikan Tujuan</button>
      </div>
      <button class="btn btn-danger btn-full" id="btnDeleteSelectedNode">Hapus Titik Ini</button>
    `;

    document.getElementById("btnSetAsStart").onclick = () => {
      document.getElementById("simStart").value = node.id;
      appState.simulation = null;
      appState.stepIndex = -1;
      updatePlaybackUI();
      showToast(`'${nodeDisplayName(node.id)}' dipilih sebagai Titik Awal.`);
    };
    document.getElementById("btnSetAsTarget").onclick = () => {
      document.getElementById("simTarget").value = node.id;
      appState.simulation = null;
      appState.stepIndex = -1;
      updatePlaybackUI();
      showToast(`'${nodeDisplayName(node.id)}' dipilih sebagai Titik Tujuan.`);
    };
    document.getElementById("btnDeleteSelectedNode").onclick = async () => {
      try {
        const snap = await apiRequest("/api/node/delete", "POST", { id: node.id });
        appState.selectedItem = null;
        appState.simulation = null;
        appState.stepIndex = -1;
        syncPresetState(snap);
        updatePlaybackUI();
        showToast(`Titik '${nodeDisplayName(node.id)}' berhasil dihapus.`);
      } catch (err) {
        showToast(err.message);
      }
    };
  } else if (sel.type === "edge") {
    const edge = appState.graph.edges.find(
      (e) => e.source === sel.source && e.target === sel.target
    );
    if (!edge) {
      appState.selectedItem = null;
      return renderSelectionInspector();
    }
    const arrowSym = sel.isTwoWay ? "↔" : "→";
    container.innerHTML = `
      <div class="result-row">
        <strong>${escapeHtml(nodeDisplayName(edge.source))}</strong> ${arrowSym}
        <strong>${escapeHtml(nodeDisplayName(edge.target))}</strong>
      </div>
      <form id="formEditWeight" class="stack-form">
        <label class="field">
          <span>Ubah Jarak Jalur Ini</span>
          <input type="number" id="editEdgeWeight" value="${edge.weight}" min="0" step="0.5" required />
        </label>
        <button type="submit" class="btn btn-primary btn-full">Simpan Jarak Baru</button>
      </form>
      <button class="btn btn-danger btn-full" id="btnDeleteSelectedEdge">Hapus Jalur Ini</button>
    `;

    document.getElementById("formEditWeight").onsubmit = async (ev) => {
      ev.preventDefault();
      try {
        const newW = Number(document.getElementById("editEdgeWeight").value);
        const snap = await apiRequest("/api/edge/update", "POST", {
          source: edge.source,
          target: edge.target,
          weight: newW,
          bidirectional: sel.isTwoWay,
        });
        appState.selectedItem.weight = newW;
        appState.simulation = null;
        appState.stepIndex = -1;
        syncPresetState(snap);
        updatePlaybackUI();
        showToast("Jarak jalur diperbarui. Jalankan simulasi untuk melihat rute terbaru.");
      } catch (err) {
        showToast(err.message);
      }
    };

    document.getElementById("btnDeleteSelectedEdge").onclick = async () => {
      try {
        const snap = await apiRequest("/api/edge/delete", "POST", {
          source: edge.source,
          target: edge.target,
          relation: edge.relation,
          bidirectional: sel.isTwoWay,
        });
        appState.selectedItem = null;
        appState.simulation = null;
        appState.stepIndex = -1;
        syncPresetState(snap);
        updatePlaybackUI();
        showToast("Jalur berhasil dihapus.");
      } catch (err) {
        showToast(err.message);
      }
    };
  }
}

// ------------------------------------------------------------------
// Event Binding & Inisialisasi
// ------------------------------------------------------------------

function initEventListeners() {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-pane").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
    });
  });

  document.querySelectorAll(".preset-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      stopPlayback();
      appState.simulation = null;
      appState.stepIndex = -1;
      appState.selectedItem = null;
      const snap = await apiRequest("/api/preset", "POST", {
        preset_key: btn.dataset.preset,
      });
      syncPresetState(snap, true);
      updatePlaybackUI();
      showToast(`Beralih ke '${snap.presets[snap.preset_key].title}'.`);
    });
  });

  document.getElementById("btnResetPreset").addEventListener("click", async () => {
    stopPlayback();
    appState.simulation = null;
    appState.stepIndex = -1;
    appState.selectedItem = null;
    const snap = await apiRequest("/api/preset", "POST", {
      preset_key: appState.presetKey,
    });
    syncPresetState(snap, true);
    updatePlaybackUI();
    showToast("Peta dikembalikan ke posisi awal.");
  });

  document.getElementById("btnTheme").addEventListener("click", () => {
    const html = document.documentElement;
    const next = html.dataset.theme === "dark" ? "light" : "dark";
    html.dataset.theme = next;
    document.getElementById("themeLabel").textContent =
      next === "dark" ? "Mode Terang" : "Mode Gelap";
  });

  document.getElementById("simStart").addEventListener("change", () => {
    stopPlayback();
    appState.simulation = null;
    appState.stepIndex = -1;
    updatePlaybackUI();
  });

  document.getElementById("simTarget").addEventListener("change", () => {
    stopPlayback();
    appState.simulation = null;
    appState.stepIndex = -1;
    updatePlaybackUI();
  });

  document.getElementById("btnRunAlgo").addEventListener("click", () =>
    runSimulation({ autoPlay: true, jumpToEnd: false })
  );
  document.getElementById("btnShowResultNow").addEventListener("click", () =>
    runSimulation({ autoPlay: false, jumpToEnd: true })
  );

  document.getElementById("btnClearSim").addEventListener("click", () => {
    stopPlayback();
    appState.simulation = null;
    appState.stepIndex = -1;
    updatePlaybackUI();
  });

  // Tombol kontrol langkah
  document.getElementById("btnStepReset").addEventListener("click", () => {
    stopPlayback();
    appState.stepIndex = 0;
    updatePlaybackUI();
  });
  document.getElementById("btnStepPrev").addEventListener("click", () => {
    stopPlayback();
    if (appState.stepIndex > 0) appState.stepIndex -= 1;
    updatePlaybackUI();
  });
  document.getElementById("btnStepNext").addEventListener("click", () => {
    stopPlayback();
    if (appState.simulation && appState.stepIndex < appState.simulation.steps.length - 1) {
      appState.stepIndex += 1;
    }
    updatePlaybackUI();
  });
  document.getElementById("btnStepEnd").addEventListener("click", () => {
    stopPlayback();
    if (appState.simulation) {
      appState.stepIndex = appState.simulation.steps.length - 1;
    }
    updatePlaybackUI();
  });
  document.getElementById("btnPlayPause").addEventListener("click", () => {
    if (appState.playing) stopPlayback();
    else startPlayback();
  });
  document.getElementById("speedSelect").addEventListener("change", () => {
    if (appState.playing) startPlayback();
  });

  // Form tambah titik & jalur
  document.getElementById("formAddNode").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    try {
      const snap = await apiRequest("/api/node", "POST", {
        nama: document.getElementById("newNodeName").value,
        x: 430 + (Math.random() * 80 - 40),
        y: 235 + (Math.random() * 80 - 40),
      });
      ev.target.reset();
      appState.simulation = null;
      appState.stepIndex = -1;
      syncPresetState(snap);
      updatePlaybackUI();
      showToast("Titik baru ditambahkan ke peta.");
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById("formAddEdge").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    try {
      const snap = await apiRequest("/api/edge", "POST", {
        source: document.getElementById("newEdgeSrc").value,
        target: document.getElementById("newEdgeDst").value,
        weight: Number(document.getElementById("newEdgeWeight").value),
        bidirectional: document.getElementById("newEdgeBidir").checked,
      });
      appState.simulation = null;
      appState.stepIndex = -1;
      syncPresetState(snap);
      updatePlaybackUI();
      showToast("Jalur baru berhasil ditambahkan.");
    } catch (err) {
      showToast(err.message);
    }
  });

  // Pan, Zoom, dan Geser Titik
  const svg = document.getElementById("graphSvg");

  svg.addEventListener("pointerdown", (ev) => {
    if (ev.target.id === "canvasBg" || ev.target.id === "graphSvg") {
      appState.panState = {
        startX: ev.clientX,
        startY: ev.clientY,
        origVx: appState.viewBox.x,
        origVy: appState.viewBox.y,
      };
    }
  });

  window.addEventListener("pointermove", (ev) => {
    if (appState.dragNode) {
      const pt = clientToSvgPoint(ev.clientX, ev.clientY);
      const node = appState.graph.nodes.find((n) => n.id === appState.dragNode.id);
      if (node) {
        node.x = Math.round(pt.x + appState.dragNode.offsetX);
        node.y = Math.round(pt.y + appState.dragNode.offsetY);
        appState.dragNode.moved = true;
        renderGraph();
      }
      return;
    }

    if (appState.panState) {
      const rect = svg.getBoundingClientRect();
      const dx = ((ev.clientX - appState.panState.startX) / rect.width) * appState.viewBox.w;
      const dy = ((ev.clientY - appState.panState.startY) / rect.height) * appState.viewBox.h;
      appState.viewBox.x = appState.panState.origVx - dx;
      appState.viewBox.y = appState.panState.origVy - dy;
      renderGraph();
    }
  });

  window.addEventListener("pointerup", async () => {
    if (appState.dragNode) {
      const { id, moved } = appState.dragNode;
      appState.dragNode = null;
      if (moved) {
        const node = appState.graph.nodes.find((n) => n.id === id);
        if (node) {
          await apiRequest("/api/node/position", "POST", {
            id: node.id,
            x: node.x,
            y: node.y,
          }).catch(() => {});
        }
      } else {
        appState.selectedItem = { type: "node", id };
        renderSelectionInspector();
        renderGraph();
      }
    }
    appState.panState = null;
  });

  svg.addEventListener(
    "wheel",
    (ev) => {
      ev.preventDefault();
      const factor = ev.deltaY > 0 ? 1.09 : 0.91;
      zoomCanvas(factor);
    },
    { passive: false }
  );

  document.getElementById("btnZoomIn").addEventListener("click", () => zoomCanvas(0.86));
  document.getElementById("btnZoomOut").addEventListener("click", () => zoomCanvas(1.16));
  document.getElementById("btnFitView").addEventListener("click", () => {
    appState.viewBox = { x: 35, y: 25, w: 840, h: 465 };
    renderGraph();
  });
}

function zoomCanvas(factor) {
  const vb = appState.viewBox;
  const newW = Math.min(2000, Math.max(420, vb.w * factor));
  const newH = Math.min(1300, Math.max(260, vb.h * factor));
  vb.x += (vb.w - newW) / 2;
  vb.y += (vb.h - newH) / 2;
  vb.w = newW;
  vb.h = newH;
  renderGraph();
}

async function bootstrap() {
  initEventListeners();
  try {
    const snap = await apiRequest("/api/state");
    syncPresetState(snap, true);
    updatePlaybackUI();
  } catch (err) {
    showToast("Gagal memuat data peta awal.");
  }
}

bootstrap();
