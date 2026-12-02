/* PyGraphDB Studio — Logika Visualisasi & Interaksi UI */

const LABEL_COLORS = {
  Stasiun: "#4f46e5",
  Mahasiswa: "#4f46e5",
  Terminal: "#d97706",
  Komunitas: "#d97706",
  Kampus: "#059669",
  Bandara: "#0891b2",
  PusatBelanja: "#7c3aed",
};

const ALGO_META = {
  bfs: {
    tag: "Queue (FIFO)",
    desc: "Menelusuri graf melebar per tingkat. Menjamin jumlah lompatan (transit) paling sedikit.",
    frontierTitle: "Isi Antrean (Queue FIFO)",
  },
  dfs: {
    tag: "Stack / Rekursi",
    desc: "Menelusuri satu cabang sampai ke ujung terdalam sebelum mundur (backtrack).",
    frontierTitle: "Tumpukan Aktif (Call Stack)",
  },
  dijkstra: {
    tag: "Priority Queue",
    desc: "Mencari rute dengan total bobot (jarak/biaya) paling kecil secara matematis optimal.",
    frontierTitle: "Antrean Prioritas (Min-Heap)",
  },
};

const appState = {
  initialized: false,
  presetKey: "kota_transportasi",
  presets: {},
  graph: { name: "", nodes: [], edges: [] },
  labels: [],
  relations: [],
  selectedAlgo: "bfs",
  queryMode: "find_nodes",
  showRelationLabels: false,
  selectedItem: null, // { type: 'node', id } | { type: 'edge', source, target, relation }
  simulation: null, // result from /api/algorithm
  stepIndex: -1,
  playing: false,
  playTimer: null,
  queryHighlight: null, // { matched_nodes: Set, matched_edges: Set }
  viewBox: { x: 0, y: 0, w: 920, h: 550 },
  dragNode: null,
  panState: null,
};

// ------------------------------------------------------------------
// Utilitas API & Notifikasi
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
      url !== "/api/import" &&
      appState.initialized
        ? { preset_key: appState.presetKey, graph: appState.graph, ...payload }
        : payload;
    options.body = JSON.stringify(body);
  }
  const resp = await fetch(url, options);
  const data = await resp.json();
  if (!resp.ok) {
    throw new Error(data.error || "Terjadi kesalahan pada server.");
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

function colorForLabel(label) {
  if (LABEL_COLORS[label]) return LABEL_COLORS[label];
  let hash = 0;
  for (let i = 0; i < label.length; i++) {
    hash = label.charCodeAt(i) + ((hash << 5) - hash);
  }
  const fallback = ["#2563eb", "#0d9488", "#c026d3", "#ea580c", "#4338ca"];
  return fallback[Math.abs(hash) % fallback.length];
}

function nodeDisplayName(nodeId) {
  const node = appState.graph.nodes.find((n) => n.id === nodeId);
  if (!node) return nodeId;
  return node.properties?.nama || node.id;
}

function shortNodeCode(node) {
  const raw = node.id.replace(/[^a-zA-Z0-9]/g, "").toUpperCase();
  return raw.slice(0, 4) || "ND";
}

// ------------------------------------------------------------------
// Sinkronisasi Dropdown & Kontrol UI
// ------------------------------------------------------------------

function syncPresetState(snapshot, resetDefaults = false) {
  appState.initialized = true;
  appState.presetKey = snapshot.preset_key;
  appState.presets = snapshot.presets;
  appState.graph = snapshot.graph;
  appState.labels = snapshot.labels || [];
  appState.relations = snapshot.relations || [];

  document.querySelectorAll(".preset-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.preset === appState.presetKey);
  });

  document.getElementById("graphStats").textContent =
    `${appState.graph.nodes.length} Node · ${appState.graph.edges.length} Edge`;

  populateSelectOptions(resetDefaults);
  renderSelectionInspector();
  renderGraph();
}

function populateSelectOptions(usePresetDefaults = false) {
  const nodes = appState.graph.nodes;
  const nodeOpts = nodes
    .map(
      (n) =>
        `<option value="${escapeHtml(n.id)}">${escapeHtml(nodeDisplayName(n.id))} (${escapeHtml(n.id)})</option>`
    )
    .join("");

  const simStart = document.getElementById("simStart");
  const simTarget = document.getElementById("simTarget");
  const prevStart = simStart.value;
  const prevTarget = simTarget.value;

  simStart.innerHTML = nodeOpts;
  simTarget.innerHTML = `<option value="">(Semua Simpul / Traversal Penuh)</option>${nodeOpts}`;

  const presetMeta = appState.presets[appState.presetKey];
  if (usePresetDefaults && presetMeta) {
    simStart.value = presetMeta.default_start;
    simTarget.value = presetMeta.default_target;
    document.getElementById("simRelation").value = "";
  } else {
    if (nodes.some((n) => n.id === prevStart)) simStart.value = prevStart;
    if (prevTarget === "" || nodes.some((n) => n.id === prevTarget)) {
      simTarget.value = prevTarget;
    }
  }

  // Dropdown Tambah Edge & Rekomendasi
  document.getElementById("newEdgeSrc").innerHTML = nodeOpts;
  document.getElementById("newEdgeDst").innerHTML = nodeOpts;
  if (nodes.length > 1) {
    document.getElementById("newEdgeDst").value = nodes[1].id;
  }

  const qRecNode = document.getElementById("qRecNode");
  const prevRec = qRecNode.value;
  qRecNode.innerHTML = nodeOpts;
  if (nodes.some((n) => n.id === prevRec)) qRecNode.value = prevRec;

  // Labels & Relations
  const labelOpts = `<option value="">Semua Label</option>${appState.labels
    .map((l) => `<option value="${escapeHtml(l)}">${escapeHtml(l)}</option>`)
    .join("")}`;
  document.getElementById("qNodeLabel").innerHTML = labelOpts;
  document.getElementById("qSrcLabel").innerHTML = labelOpts;
  document.getElementById("qDstLabel").innerHTML = labelOpts;

  const relOpts = `<option value="">Semua Relasi</option>${appState.relations
    .map((r) => `<option value="${escapeHtml(r)}">${escapeHtml(r)}</option>`)
    .join("")}`;
  document.getElementById("simRelation").innerHTML = relOpts;
  document.getElementById("qRelType").innerHTML = relOpts;
  document.getElementById("qRecRel").innerHTML = relOpts;
}

// ------------------------------------------------------------------
// Render Graf SVG (Bidirectional Curved Edges + Node Dragging)
// ------------------------------------------------------------------

function buildPairGroups(edges) {
  const groups = new Map();
  edges.forEach((edge, idx) => {
    const key = [edge.source, edge.target].sort().join("::");
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push({ edge, idx });
  });
  return groups;
}

function edgeCurveGeometry(edge, pairList) {
  const src = appState.graph.nodes.find((n) => n.id === edge.source);
  const dst = appState.graph.nodes.find((n) => n.id === edge.target);
  if (!src || !dst) return null;

  const r = 27;
  if (src.id === dst.id) {
    // Self loop
    const d = `M ${src.x + 12} ${src.y - r + 2} C ${src.x + 48} ${src.y - 72}, ${src.x - 48} ${src.y - 72}, ${src.x - 12} ${src.y - r + 2}`;
    return { d, lx: src.x, ly: src.y - 62 };
  }

  const dx = dst.x - src.x;
  const dy = dst.y - src.y;
  const dist = Math.hypot(dx, dy) || 1;
  const ux = dx / dist;
  const uy = dy / dist;

  // Normal vektor tegak lurus ke kanan arah perjalanan
  const nx = -uy;
  const ny = ux;

  const sameDir = pairList.filter((item) => item.edge.source === edge.source);
  const hasReverse = pairList.some((item) => item.edge.source === edge.target);
  const sameDirIdx = sameDir.findIndex((item) => item.edge === edge);
  let curveOffset = 0;

  if (pairList.length === 1) {
    curveOffset = 0;
  } else if (hasReverse && sameDir.length === 1 && pairList.length === 2) {
    // Dua arah berlawanan: geser ke kanan masing-masing arah
    curveOffset = 28;
  } else {
    // Paralel searah atau banyak sisi: pisahkan setiap sisi dengan jarak merata
    const base = hasReverse ? 28 : 0;
    const step = 26;
    if (hasReverse) {
      curveOffset = base + sameDirIdx * step;
    } else {
      curveOffset = (sameDirIdx - (sameDir.length - 1) / 2) * step;
    }
  }

  const mx = (src.x + dst.x) / 2 + nx * curveOffset;
  const my = (src.y + dst.y) / 2 + ny * curveOffset;

  // Titik awal & akhir di tepi lingkaran node sepanjang garis singgung kurva
  const sDx = mx - src.x;
  const sDy = my - src.y;
  const sLen = Math.hypot(sDx, sDy) || 1;
  const sx = src.x + (sDx / sLen) * r;
  const sy = src.y + (sDy / sLen) * r;

  const eDx = dst.x - mx;
  const eDy = dst.y - my;
  const eLen = Math.hypot(eDx, eDy) || 1;
  const ex = dst.x - (eDx / eLen) * (r + 5);
  const ey = dst.y - (eDy / eLen) * (r + 5);

  const d =
    curveOffset === 0
      ? `M ${sx} ${sy} L ${ex} ${ey}`
      : `M ${sx} ${sy} Q ${mx} ${my} ${ex} ${ey}`;

  // Untuk sisi dua arah, posisikan label sedikit ke depan (t = 0.35) sepanjang kurva
  // agar label A->B dan B->A terpisah baik secara tegak lurus maupun searah garis.
  const t = hasReverse ? 0.35 : 0.5;
  const omt = 1 - t;
  const lx =
    curveOffset === 0
      ? sx + (ex - sx) * t
      : omt * omt * sx + 2 * omt * t * mx + t * t * ex;
  const ly =
    curveOffset === 0
      ? sy + (ey - sy) * t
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
  const pathEdgeSet = new Set();
  if (isFinalStep && sim.found && sim.path.length > 1) {
    for (let i = 0; i < sim.path.length - 1; i++) {
      pathEdgeSet.add(`${sim.path[i]}->${sim.path[i + 1]}`);
    }
  }

  // Untuk Dijkstra frontier format "Nama (bobot)" -> ambil node id dari langkah atau parse
  const frontierIds = new Set();
  if (sim.algorithm === "Dijkstra") {
    for (const entry of step.frontier || []) {
      const matchNode = appState.graph.nodes.find((n) =>
        entry.startsWith(nodeDisplayName(n.id) + " (")
      );
      if (matchNode) frontierIds.add(matchNode.id);
    }
  } else {
    (step.frontier || []).forEach((id) => frontierIds.add(id));
  }

  return {
    current: step.current,
    activeEdge: step.active_edge,
    frontierIds,
    visitedIds: new Set(step.visited || []),
    pathSet,
    pathEdgeSet,
    step,
    isFinalStep,
  };
}

function renderGraph() {
  const edgesLayer = document.getElementById("edgesLayer");
  const nodesLayer = document.getElementById("nodesLayer");
  const svg = document.getElementById("graphSvg");
  const vb = appState.viewBox;
  svg.setAttribute("viewBox", `${vb.x} ${vb.y} ${vb.w} ${vb.h}`);

  const simState = getSimulationVisualState();
  const qHighlight = appState.queryHighlight;
  const simStartId = document.getElementById("simStart").value;
  const simTargetId = document.getElementById("simTarget").value;

  const pairGroups = buildPairGroups(appState.graph.edges);
  let edgesHtml = "";

  for (const edge of appState.graph.edges) {
    const key = [edge.source, edge.target].sort().join("::");
    const geom = edgeCurveGeometry(edge, pairGroups.get(key));
    if (!geom) continue;

    const edgeKey = `${edge.source}|${edge.target}|${edge.relation}`;
    const isSelected =
      appState.selectedItem?.type === "edge" &&
      appState.selectedItem.source === edge.source &&
      appState.selectedItem.target === edge.target &&
      appState.selectedItem.relation === edge.relation;

    let statusClass = "";
    let marker = "url(#arrow-default)";
    let dimmed = false;

    if (simState) {
      const onFinalPath = simState.pathEdgeSet.has(`${edge.source}->${edge.target}`);
      const isStepActive =
        simState.activeEdge &&
        simState.activeEdge[0] === edge.source &&
        simState.activeEdge[1] === edge.target &&
        simState.activeEdge[2] === edge.relation;

      if (onFinalPath) {
        statusClass = "is-path";
        marker = "url(#arrow-path)";
      } else if (isStepActive) {
        statusClass = "is-active";
        marker = "url(#arrow-active)";
      }
    } else if (qHighlight) {
      if (qHighlight.matchedEdges.has(edgeKey)) {
        statusClass = "is-query";
        marker = "url(#arrow-query)";
      } else if (qHighlight.matchedEdges.size > 0) {
        dimmed = true;
      } else if (
        !(
          qHighlight.matchedNodes.has(edge.source) &&
          qHighlight.matchedNodes.has(edge.target)
        )
      ) {
        dimmed = true;
      }
    }

    if (isSelected) statusClass += " is-selected";

    const wText = Number.isInteger(edge.weight) ? `${edge.weight}` : `${edge.weight}`;
    const relLine = appState.showRelationLabels
      ? `<text class="edge-rel-text" x="${geom.lx}" y="${geom.ly - 15}">${escapeHtml(edge.relation)}</text>`
      : "";

    edgesHtml += `
      <g class="edge-group ${dimmed ? "is-dimmed" : ""}"
         data-src="${escapeHtml(edge.source)}" data-dst="${escapeHtml(edge.target)}" data-rel="${escapeHtml(edge.relation)}">
        <path class="edge-hit" d="${geom.d}"></path>
        <path class="edge-path ${statusClass}" d="${geom.d}" marker-end="${marker}"></path>
        ${relLine}
        <rect class="edge-label-pill" x="${geom.lx - 16}" y="${geom.ly - 10}" width="32" height="20" rx="6"></rect>
        <text class="edge-label-text" x="${geom.lx}" y="${geom.ly}">${escapeHtml(wText)}</text>
      </g>`;
  }
  edgesLayer.innerHTML = edgesHtml;

  let nodesHtml = "";
  for (const node of appState.graph.nodes) {
    const strokeColor = colorForLabel(node.label);
    const displayName = nodeDisplayName(node.id);
    const nameWidth = Math.max(76, displayName.length * 7.2 + 18);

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
    } else if (qHighlight) {
      if (qHighlight.matchedNodes.has(node.id)) {
        classes.push("is-query");
      } else {
        classes.push("is-dimmed");
      }
    }

    let roleBadge = "";
    if (node.id === simStartId) {
      roleBadge = `
        <rect x="-24" y="-44" width="48" height="16" rx="8" fill="#059669"></rect>
        <text class="node-role-badge" x="0" y="-36">ASAL</text>`;
    } else if (node.id === simTargetId) {
      roleBadge = `
        <rect x="-27" y="-44" width="54" height="16" rx="8" fill="#e11d48"></rect>
        <text class="node-role-badge" x="0" y="-36">TUJUAN</text>`;
    }

    nodesHtml += `
      <g class="${classes.join(" ")}" data-id="${escapeHtml(node.id)}" transform="translate(${node.x}, ${node.y})">
        <circle class="node-halo" r="34"></circle>
        <circle class="node-circle" r="27" stroke="${strokeColor}"></circle>
        <text class="node-code" y="0">${escapeHtml(shortNodeCode(node))}</text>
        ${roleBadge}
        <rect class="node-name-bg" x="${-nameWidth / 2}" y="33" width="${nameWidth}" height="30" rx="8"></rect>
        <text class="node-name-text" y="45">${escapeHtml(displayName)}</text>
        <text class="node-type-text" y="58">${escapeHtml(node.label)}</text>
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
      };
      renderSelectionInspector();
      renderGraph();
    });
  });
}

// ------------------------------------------------------------------
// Kontrol Simulasi Algoritma & Pemutar Langkah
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

  if (!hasSim) {
    document.getElementById("stepCounter").textContent = "Siap";
    document.getElementById("stepMessage").innerHTML =
      "Pilih algoritma, simpul asal, dan tujuan di panel kanan lalu klik <strong>Jalankan Simulasi</strong>.";
    document.getElementById("frontierChips").innerHTML =
      '<span class="muted-text">Belum ada simulasi aktif.</span>';
    document.getElementById("dijkstraTableWrap").classList.add("hidden");
    renderGraph();
    return;
  }

  const step = sim.steps[appState.stepIndex];
  document.getElementById("stepCounter").textContent =
    `${sim.algorithm} · Langkah ${appState.stepIndex + 1}/${sim.steps.length}`;
  document.getElementById("stepMessage").textContent = step.message;

  const chipsEl = document.getElementById("frontierChips");
  if (!step.frontier || step.frontier.length === 0) {
    chipsEl.innerHTML = '<span class="muted-text">(Kosong)</span>';
  } else {
    chipsEl.innerHTML = step.frontier
      .map((item) => {
        const label = sim.algorithm === "Dijkstra" ? item : nodeDisplayName(item);
        return `<span class="state-chip">${escapeHtml(label)}</span>`;
      })
      .join("");
  }

  const dijWrap = document.getElementById("dijkstraTableWrap");
  if (sim.algorithm === "Dijkstra" && step.distances) {
    dijWrap.classList.remove("hidden");
    const settledSet = new Set(step.visited || []);
    const tbody = document.querySelector("#dijkstraTable tbody");
    tbody.innerHTML = Object.entries(step.distances)
      .map(([nid, dist]) => {
        const isSettled = settledSet.has(nid);
        const distText = dist === null ? "∞" : dist;
        const statusText = isSettled ? "Terkunci" : "Belum";
        return `<tr class="${isSettled ? "is-settled" : ""}">
          <td>${escapeHtml(nodeDisplayName(nid))}</td>
          <td><code>${escapeHtml(distText)}</code></td>
          <td>${statusText}</td>
        </tr>`;
      })
      .join("");
  } else {
    dijWrap.classList.add("hidden");
  }

  renderGraph();
}

function renderAlgorithmSummary(sim) {
  document.getElementById("summaryTitle").textContent = `Ringkasan ${sim.algorithm}`;
  const container = document.getElementById("summaryContent");

  const pathHtml = sim.target
    ? sim.found
      ? sim.path.map((id) => escapeHtml(nodeDisplayName(id))).join(" → ")
      : "(Tidak ada jalur ke tujuan)"
    : sim.order.map((id) => escapeHtml(nodeDisplayName(id))).join(" → ");

  const hopsText = sim.hops !== null && sim.hops !== undefined ? sim.hops : "-";
  const weightText =
    sim.total_weight !== null && sim.total_weight !== undefined
      ? sim.total_weight
      : "-";

  container.innerHTML = `
    <div class="summary-metrics">
      <div class="metric-box">
        <span class="metric-val">${sim.order.length}</span>
        <span class="metric-lbl">Node Dikunjungi</span>
      </div>
      <div class="metric-box">
        <span class="metric-val">${hopsText}</span>
        <span class="metric-lbl">Langkah (Hop)</span>
      </div>
      <div class="metric-box">
        <span class="metric-val">${weightText}</span>
        <span class="metric-lbl">Total Bobot</span>
      </div>
    </div>
    <div class="path-chain">
      <strong>${sim.target ? "Jalur Terpilih:" : "Urutan Kunjungan:"}</strong><br/>
      ${pathHtml}
    </div>
  `;
}

async function runSingleSimulation(autoPlay = true) {
  stopPlayback();
  appState.queryHighlight = null;

  const payload = {
    algorithm: appState.selectedAlgo,
    start: document.getElementById("simStart").value,
    target: document.getElementById("simTarget").value || null,
    relation: document.getElementById("simRelation").value || null,
  };

  try {
    const sim = await apiRequest("/api/algorithm", "POST", payload);
    appState.simulation = sim;
    appState.stepIndex = 0;
    renderAlgorithmSummary(sim);
    updatePlaybackUI();
    if (autoPlay && sim.steps.length > 1) {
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
  const delay = Number(document.getElementById("speedSelect").value || 750);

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

async function compareAllAlgorithms() {
  const start = document.getElementById("simStart").value;
  const target = document.getElementById("simTarget").value;
  const relation = document.getElementById("simRelation").value || null;
  if (!target) {
    showToast("Pilih Simpul Tujuan terlebih dahulu untuk membandingkan 3 algoritma.");
    return;
  }

  try {
    const data = await apiRequest("/api/compare", "POST", { start, target, relation });
    document.getElementById("summaryTitle").textContent = "Perbandingan BFS vs DFS vs Dijkstra";
    const container = document.getElementById("summaryContent");

    const minHops = Math.min(
      ...data.comparisons.filter((c) => c.found).map((c) => c.hops)
    );
    const minWeight = Math.min(
      ...data.comparisons.filter((c) => c.found).map((c) => c.total_weight)
    );

    container.innerHTML = data.comparisons
      .map((item) => {
        let tag = "";
        if (item.found && item.algorithm === "BFS" && item.hops === minHops) {
          tag = '<span class="winner-tag">Transit Terdikit</span>';
        } else if (
          item.found &&
          item.algorithm === "Dijkstra" &&
          item.total_weight === minWeight
        ) {
          tag = '<span class="winner-tag">Bobot Optimal</span>';
        }
        const route = item.found
          ? item.path.map((id) => escapeHtml(nodeDisplayName(id))).join(" → ")
          : "Tidak ditemukan";

        return `
          <div class="compare-card" data-run-algo="${item.algorithm.toLowerCase()}">
            <div class="compare-top">
              <span>${item.algorithm}</span>
              ${tag}
            </div>
            <div style="font-size:11.5px;color:var(--text-muted)">
              Langkah: <strong>${item.hops ?? "-"}</strong> · Bobot: <strong>${item.total_weight ?? "-"}</strong> · Dikunjungi: ${item.visited_count}
            </div>
            <div style="font-size:11.5px">${route}</div>
          </div>`;
      })
      .join("");

    container.querySelectorAll(".compare-card").forEach((card) => {
      card.addEventListener("click", () => {
        selectAlgorithmPill(card.dataset.runAlgo);
        runSingleSimulation(true);
      });
    });

    showToast("Klik kartu perbandingan untuk memutar simulasinya.");
  } catch (err) {
    showToast(err.message);
  }
}

function selectAlgorithmPill(algo) {
  appState.selectedAlgo = algo;
  document.querySelectorAll("#algoSelector .algo-pill").forEach((p) => {
    p.classList.toggle("active", p.dataset.algo === algo);
  });
  const meta = ALGO_META[algo];
  document.getElementById("algoTagInfo").textContent = meta.tag;
  document.getElementById("algoDesc").textContent = meta.desc;
  document.getElementById("frontierTitle").textContent = meta.frontierTitle;
}

// ------------------------------------------------------------------
// Query Graph DB
// ------------------------------------------------------------------

async function executeGraphQuery() {
  stopPlayback();
  appState.simulation = null;
  appState.stepIndex = -1;
  updatePlaybackUI();

  const mode = appState.queryMode;
  const payload = { mode };
  if (mode === "find_nodes") {
    payload.label = document.getElementById("qNodeLabel").value;
    payload.prop_key = document.getElementById("qPropKey").value;
    payload.prop_val = document.getElementById("qPropVal").value;
  } else if (mode === "match_pattern") {
    payload.source_label = document.getElementById("qSrcLabel").value;
    payload.relation = document.getElementById("qRelType").value;
    payload.target_label = document.getElementById("qDstLabel").value;
  } else if (mode === "recommend") {
    payload.node_id = document.getElementById("qRecNode").value;
    payload.relation = document.getElementById("qRecRel").value;
  }

  try {
    const res = await apiRequest("/api/query", "POST", payload);
    document.getElementById("cypherPreview").textContent = res.cypher;
    appState.queryHighlight = {
      matchedNodes: new Set(res.matched_nodes || []),
      matchedEdges: new Set(
        (res.matched_edges || []).map((e) => `${e[0]}|${e[1]}|${e[2]}`)
      ),
    };

    const box = document.getElementById("queryResults");
    if (!res.rows || res.rows.length === 0) {
      box.innerHTML = '<p class="muted-text">Tidak ada hasil yang cocok.</p>';
    } else if (mode === "find_nodes") {
      box.innerHTML = res.rows
        .map((n) => {
          const props = Object.entries(n.properties || {})
            .map(([k, v]) => `${escapeHtml(k)}: ${escapeHtml(v)}`)
            .join(", ");
          return `<div class="result-row"><strong>${escapeHtml(n.properties?.nama || n.id)}</strong> <code>:${escapeHtml(n.label)}</code><br/><span style="color:var(--text-muted)">${props}</span></div>`;
        })
        .join("");
    } else if (mode === "match_pattern") {
      box.innerHTML = res.rows
        .map(
          (r) =>
            `<div class="result-row"><strong>${escapeHtml(r.source.properties?.nama || r.source.id)}</strong> —[<code>${escapeHtml(r.edge.relation)}</code>, ${escapeHtml(r.edge.weight)}]→ <strong>${escapeHtml(r.target.properties?.nama || r.target.id)}</strong></div>`
        )
        .join("");
    } else {
      box.innerHTML = res.rows
        .map(
          (r) =>
            `<div class="result-row"><strong>${escapeHtml(r.node.properties?.nama || r.node.id)}</strong> (Mutual: ${escapeHtml(r.mutual_count)})<br/><span style="color:var(--text-muted)">Melalui: ${r.via.map((id) => escapeHtml(nodeDisplayName(id))).join(", ")}</span></div>`
        )
        .join("");
    }

    renderGraph();
  } catch (err) {
    showToast(err.message);
  }
}

// ------------------------------------------------------------------
// Inspektur & CRUD Data
// ------------------------------------------------------------------

function renderSelectionInspector() {
  const container = document.getElementById("selectionContent");
  const sel = appState.selectedItem;
  if (!sel) {
    container.innerHTML =
      '<p class="muted-text">Klik simpul atau panah relasi di kanvas untuk melihat detail atau menghapusnya.</p>';
    return;
  }

  if (sel.type === "node") {
    const node = appState.graph.nodes.find((n) => n.id === sel.id);
    if (!node) {
      appState.selectedItem = null;
      return renderSelectionInspector();
    }
    const propsHtml = Object.entries(node.properties || {})
      .map(([k, v]) => `<div><code>${escapeHtml(k)}</code>: ${escapeHtml(v)}</div>`)
      .join("");
    container.innerHTML = `
      <div class="result-row">
        <strong>${escapeHtml(nodeDisplayName(node.id))}</strong> (<code>${escapeHtml(node.id)}</code>)<br/>
        <span style="color:var(--text-muted)">Label: ${escapeHtml(node.label)}</span>
        <div style="margin-top:6px;font-size:11.5px">${propsHtml || "Tanpa properti tambahan"}</div>
      </div>
      <div class="btn-row">
        <button class="btn btn-secondary" id="btnSetAsStart">Set Asal</button>
        <button class="btn btn-secondary" id="btnSetAsTarget">Set Tujuan</button>
      </div>
      <button class="btn btn-danger btn-full" id="btnDeleteSelectedNode">Hapus Simpul Ini</button>
    `;

    document.getElementById("btnSetAsStart").onclick = () => {
      document.getElementById("simStart").value = node.id;
      renderGraph();
      showToast(`'${nodeDisplayName(node.id)}' dijadikan simpul asal.`);
    };
    document.getElementById("btnSetAsTarget").onclick = () => {
      document.getElementById("simTarget").value = node.id;
      renderGraph();
      showToast(`'${nodeDisplayName(node.id)}' dijadikan simpul tujuan.`);
    };
    document.getElementById("btnDeleteSelectedNode").onclick = async () => {
      try {
        const snap = await apiRequest("/api/node/delete", "POST", { id: node.id });
        appState.selectedItem = null;
        appState.simulation = null;
        appState.stepIndex = -1;
        syncPresetState(snap);
        updatePlaybackUI();
        showToast(`Simpul '${node.id}' dihapus.`);
      } catch (err) {
        showToast(err.message);
      }
    };
  } else if (sel.type === "edge") {
    const edge = appState.graph.edges.find(
      (e) =>
        e.source === sel.source &&
        e.target === sel.target &&
        e.relation === sel.relation
    );
    if (!edge) {
      appState.selectedItem = null;
      return renderSelectionInspector();
    }
    container.innerHTML = `
      <div class="result-row">
        <strong>${escapeHtml(nodeDisplayName(edge.source))}</strong> → <strong>${escapeHtml(nodeDisplayName(edge.target))}</strong><br/>
        <span style="color:var(--text-muted)">Relasi: <code>${escapeHtml(edge.relation)}</code> · Bobot: <strong>${escapeHtml(edge.weight)}</strong></span>
      </div>
      <button class="btn btn-danger btn-full" id="btnDeleteSelectedEdge">Hapus Relasi Ini</button>
    `;
    document.getElementById("btnDeleteSelectedEdge").onclick = async () => {
      try {
        const snap = await apiRequest("/api/edge/delete", "POST", {
          source: edge.source,
          target: edge.target,
          relation: edge.relation,
          bidirectional: false,
        });
        appState.selectedItem = null;
        appState.simulation = null;
        appState.stepIndex = -1;
        syncPresetState(snap);
        updatePlaybackUI();
        showToast("Relasi berhasil dihapus.");
      } catch (err) {
        showToast(err.message);
      }
    };
  }
}

// ------------------------------------------------------------------
// Event Binding & Inisialisasi Awal
// ------------------------------------------------------------------

function initEventListeners() {
  // Tabs
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-pane").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
    });
  });

  // Preset switchers
  document.querySelectorAll(".preset-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      stopPlayback();
      appState.simulation = null;
      appState.stepIndex = -1;
      appState.queryHighlight = null;
      appState.selectedItem = null;
      const snap = await apiRequest("/api/preset", "POST", {
        preset_key: btn.dataset.preset,
      });
      syncPresetState(snap, true);
      updatePlaybackUI();
      showToast(`Dataset beralih ke '${snap.presets[snap.preset_key].title}'.`);
    });
  });

  document.getElementById("btnResetPreset").addEventListener("click", async () => {
    stopPlayback();
    appState.simulation = null;
    appState.stepIndex = -1;
    appState.queryHighlight = null;
    appState.selectedItem = null;
    const snap = await apiRequest("/api/preset", "POST", {
      preset_key: appState.presetKey,
    });
    syncPresetState(snap, true);
    updatePlaybackUI();
    showToast("Dataset direset ke posisi awal.");
  });

  document.getElementById("btnToggleRelations").addEventListener("click", (ev) => {
    appState.showRelationLabels = !appState.showRelationLabels;
    ev.currentTarget.classList.toggle("active-toggle", appState.showRelationLabels);
    renderGraph();
  });

  document.getElementById("btnExportJson").addEventListener("click", () => {
    const blob = new Blob([JSON.stringify(appState.graph, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${appState.presetKey}.json`;
    a.click();
    URL.revokeObjectURL(url);
    showToast("File JSON graph berhasil diunduh.");
  });

  document.getElementById("btnTheme").addEventListener("click", () => {
    const html = document.documentElement;
    const next = html.dataset.theme === "dark" ? "light" : "dark";
    html.dataset.theme = next;
    document.getElementById("themeLabel").textContent =
      next === "dark" ? "Mode Terang" : "Mode Gelap";
  });

  // Algo controls
  document.querySelectorAll("#algoSelector .algo-pill").forEach((pill) => {
    pill.addEventListener("click", () => selectAlgorithmPill(pill.dataset.algo));
  });
  document.getElementById("simStart").addEventListener("change", renderGraph);
  document.getElementById("simTarget").addEventListener("change", renderGraph);
  document.getElementById("btnRunAlgo").addEventListener("click", () => runSingleSimulation(true));
  document.getElementById("btnCompareAll").addEventListener("click", compareAllAlgorithms);

  document.getElementById("btnClearSim").addEventListener("click", () => {
    stopPlayback();
    appState.simulation = null;
    appState.stepIndex = -1;
    updatePlaybackUI();
  });

  // Playback buttons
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

  // Query controls
  document.querySelectorAll("#queryModeSelector .algo-pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      appState.queryMode = pill.dataset.qmode;
      document.querySelectorAll("#queryModeSelector .algo-pill").forEach((p) => {
        p.classList.toggle("active", p.dataset.qmode === appState.queryMode);
      });
      document.querySelectorAll(".qmode-panel").forEach((panel) => {
        panel.classList.toggle("hidden", panel.id !== `qpanel-${appState.queryMode}`);
      });
    });
  });
  document.getElementById("btnRunQuery").addEventListener("click", executeGraphQuery);
  document.getElementById("btnClearQuery").addEventListener("click", () => {
    appState.queryHighlight = null;
    renderGraph();
  });

  // CRUD Forms
  document.getElementById("formAddNode").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    try {
      const snap = await apiRequest("/api/node", "POST", {
        id: document.getElementById("newNodeId").value,
        label: document.getElementById("newNodeLabel").value,
        nama: document.getElementById("newNodeName").value,
        kota: document.getElementById("newNodeKota").value,
        x: 430 + (Math.random() * 80 - 40),
        y: 260 + (Math.random() * 80 - 40),
      });
      ev.target.reset();
      syncPresetState(snap);
      showToast("Simpul baru berhasil ditambahkan.");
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
        relation: document.getElementById("newEdgeRel").value,
        weight: Number(document.getElementById("newEdgeWeight").value),
        bidirectional: document.getElementById("newEdgeBidir").checked,
      });
      syncPresetState(snap);
      showToast("Relasi baru berhasil ditambahkan.");
    } catch (err) {
      showToast(err.message);
    }
  });

  // Canvas Pan, Zoom, and Node Dragging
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
    appState.viewBox = { x: 0, y: 0, w: 920, h: 550 };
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
    showToast("Gagal memuat data awal dari server Python.");
  }
}

bootstrap();
