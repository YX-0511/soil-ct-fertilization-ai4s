(() => {
  "use strict";

  const D = window.AI4S_DATA;
  if (!D) {
    document.body.insertAdjacentHTML("afterbegin", "<p style='padding:1rem;background:#fee'>site-data.js 未加载，交互图表不可用。</p>");
    return;
  }

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  const NS = "http://www.w3.org/2000/svg";
  const treatmentOrder = ["Control", "NPK", "NPKM"];
  const colors = { Control: "#f6f3e7", NPK: "#e4b64a", NPKM: "#16834a" };
  const labels = { Control: "对照", NPK: "单施化肥", NPKM: "化肥 + 有机肥" };
  const siteOrder = ["GZL", "LC", "YL", "JX", "MC"];
  const nf = (v, digits = 2) => Number(v).toLocaleString("zh-CN", { minimumFractionDigits: digits, maximumFractionDigits: digits });
  const pct = (v, digits = 1) => `${v >= 0 ? "+" : ""}${nf(v, digits)}%`;
  const fmtValue = (v, unit) => `${nf(v, Math.abs(v) < 1 ? 3 : (Math.abs(v) >= 100 ? 1 : 2))}${unit ? ` ${unit}` : ""}`;
  const sharedLetter = (a, b) => [...new Set(String(a))].some((ch) => String(b).includes(ch));

  function svgEl(tag, attrs = {}, text = null) {
    const el = document.createElementNS(NS, tag);
    Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, v));
    if (text !== null) el.textContent = text;
    return el;
  }

  function toast(message) {
    const el = $("#toast");
    el.textContent = message;
    el.classList.add("show");
    window.setTimeout(() => el.classList.remove("show"), 2200);
  }

  function initKpis() {
    const cards = [
      { label: "表面积密度", value: "+121.5%", text: "NPKM 相对 Control 的五站平均增幅；五个站点均达显著水平。", cls: "green" },
      { label: "距孔隙距离", value: "−30.5%", text: "LC 站 NPKM 相对 Control 缩短；JX 站同步缩短 28.1%。", cls: "" },
      { label: "<30 µm 孔隙", value: "5 / 5", text: "NPKM 在五个长期试验点均显著提高小孔隙比例。", cls: "amber" },
      { label: "连接概率", value: "3 / 5", text: "按原文显著性字母，NPKM 在 GZL、YL、MC 显著；JX 存在处理间细微差别。", cls: "" },
    ];
    $("#kpiGrid").innerHTML = cards.map((c) => `
      <article class="kpi-card ${c.cls}">
        <div class="kpi-label">${c.label}</div>
        <div class="kpi-value">${c.value}</div>
        <div class="kpi-text">${c.text}</div>
      </article>`).join("");
  }

  function initExplorer() {
    const metrics = {
      porosity: {
        label: "图像孔隙度", sub: "表面连通孔隙与孤立孔隙之和", unit: "%",
        get: (site, tr) => {
          const r = D.panel_a.find((x) => x.site === site && x.treatment === tr);
          return { value: r.image_based_porosity_pct, se: r.se_total_pct, letter: r.published_letter_total, source: "Figure 1a" };
        },
      },
      distance: {
        label: "距孔隙距离", sub: "团聚体土体到最近孔隙的距离", unit: "µm",
        get: (site, tr) => {
          const r = D.panel_c.find((x) => x.site === site && x.treatment === tr);
          return { value: r.distance_to_pores_um, se: r.se_um, letter: r.published_letter, source: "Figure 1c" };
        },
      },
      surface_area: {
        label: "表面积密度", sub: "单位体积的孔隙界面面积", unit: "mm⁻¹",
        get: (site, tr) => {
          const r = D.table1.find((x) => x.site === site && x.treatment === tr);
          return { value: r.surface_area_density_per_mm, se: null, letter: r.surface_area_density_letter, source: "Table 1 exact" };
        },
      },
      connection: {
        label: "连接概率", sub: "ΣVᵢ² / (ΣVᵢ)²，越接近 1 越集中连通", unit: "",
        get: (site, tr) => {
          const r = D.table1.find((x) => x.site === site && x.treatment === tr);
          return { value: r.connection_probability, se: null, letter: r.connection_probability_letter, source: "Table 1 exact" };
        },
      },
      diameter: {
        label: "平均孔径", sub: "团聚体孔隙的平均直径指标", unit: "µm",
        get: (site, tr) => {
          const r = D.table1.find((x) => x.site === site && x.treatment === tr);
          return { value: r.mean_pore_diameter_um, se: null, letter: r.mean_pore_diameter_letter, source: "Table 1 exact" };
        },
      },
    };

    let state = { site: "GZL", metric: "porosity" };
    $("#siteButtons").innerHTML = siteOrder.map((s) => `<button type="button" data-site="${s}">${s}</button>`).join("");
    $("#metricButtons").innerHTML = Object.entries(metrics).map(([k, m]) => `<button type="button" data-metric="${k}">${m.label}</button>`).join("");
    $("#treatmentLegend").innerHTML = treatmentOrder.map((t) => `<button type="button" tabindex="-1" style="cursor:default;color:var(--ink)"><span style="display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;background:${colors[t]};border:1px solid rgba(20,37,31,.35)"></span>${labels[t]}</button>`).join("");

    function niceMax(v) {
      if (v <= 0) return 1;
      const exp = 10 ** Math.floor(Math.log10(v));
      const f = v / exp;
      const nice = f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10;
      return nice * exp;
    }

    function insight(site, metricKey) {
      const config = metrics[metricKey];
      const ck = config.get(site, "Control");
      const npk = config.get(site, "NPK");
      const npkm = config.get(site, "NPKM");
      const change = (npkm.value - ck.value) / ck.value * 100;
      const sig = !sharedLetter(npkm.letter, ck.letter);
      let nuance = "";
      if (metricKey === "connection" && site === "JX") nuance = " 注意：NPKM 0.24 ab 与 Control 0.07 b 共享 b，按原文字母不显著；显著的是 NPK 0.44 a。";
      if (metricKey === "distance") nuance = " 数值越小，表示土体到孔隙的平均距离越短。";
      return `<strong>${site} · ${config.label}：</strong> NPKM 相对 Control ${pct(change)}；原论文分组字母为 Control ${ck.letter} / NPK ${npk.letter} / NPKM ${npkm.letter}，NPKM 与 Control ${sig ? "显著不同" : "未达显著差异"}。${nuance}`;
    }

    function renderChart() {
      const svg = $("#metricChart");
      svg.innerHTML = "";
      const config = metrics[state.metric];
      $("#metricTitle").textContent = config.label;
      const source = config.get(state.site, "Control").source;
      $("#metricSub").textContent = `${config.sub} · ${D.site_names[state.site]} · ${source}`;
      $$("button", $("#siteButtons")).forEach((b) => b.classList.toggle("active", b.dataset.site === state.site));
      $$("button", $("#metricButtons")).forEach((b) => b.classList.toggle("active", b.dataset.metric === state.metric));

      const W = 860, H = 420, m = { l: 76, r: 34, t: 42, b: 72 };
      const data = treatmentOrder.map((t) => ({ tr: t, ...config.get(state.site, t) }));
      const maxValue = Math.max(...data.map((d) => d.value + (d.se || 0)), 0.0001);
      const yMax = niceMax(maxValue * 1.18);
      const plotW = W - m.l - m.r;
      const plotH = H - m.t - m.b;
      const y = (v) => m.t + plotH - (v / yMax) * plotH;

      svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
      svg.setAttribute("aria-label", `${state.site} 站点 ${config.label} 施肥处理柱状图`);
      for (let i = 0; i <= 5; i++) {
        const val = yMax * i / 5;
        const yy = y(val);
        svg.append(svgEl("line", { class: "chart-grid-line", x1: m.l, x2: W - m.r, y1: yy, y2: yy }));
        svg.append(svgEl("text", { class: "chart-axis-label", x: m.l - 12, y: yy + 4, "text-anchor": "end" }, Math.abs(val) >= 100 ? nf(val, 0) : nf(val, val < 1 ? 2 : 1)));
      }
      svg.append(svgEl("line", { x1: m.l, x2: m.l, y1: m.t, y2: m.t + plotH, stroke: "#14251f", "stroke-width": 1.4 }));
      svg.append(svgEl("line", { x1: m.l, x2: W - m.r, y1: m.t + plotH, y2: m.t + plotH, stroke: "#14251f", "stroke-width": 1.4 }));
      svg.append(svgEl("text", { class: "chart-axis-label", x: 18, y: m.t + plotH / 2, transform: `rotate(-90 18 ${m.t + plotH / 2})`, "text-anchor": "middle" }, config.unit ? `数值（${config.unit}）` : "数值"));

      const band = plotW / 3;
      const barW = 104;
      data.forEach((item, index) => {
        const cx = m.l + band * (index + 0.5);
        const yy = y(item.value);
        const bh = m.t + plotH - yy;
        const group = svgEl("g", { class: "chart-bar-group", tabindex: "0", role: "listitem", "aria-label": `${labels[item.tr]} ${config.label} ${item.value} ${config.unit} 显著性字母 ${item.letter}` });
        const title = svgEl("title", {}, `${labels[item.tr]}：${fmtValue(item.value, config.unit)} · 分组字母 ${item.letter}`);
        group.append(title);
        group.append(svgEl("rect", { class: "chart-bar", x: cx - barW / 2, y: yy, width: barW, height: Math.max(bh, 1), rx: 7, fill: colors[item.tr], stroke: "#14251f", "stroke-width": 1.3 }));
        if (item.se) {
          group.append(svgEl("line", { x1: cx, x2: cx, y1: y(item.value - item.se), y2: y(item.value + item.se), stroke: "#14251f", "stroke-width": 1.4 }));
          group.append(svgEl("line", { x1: cx - 8, x2: cx + 8, y1: y(item.value + item.se), y2: y(item.value + item.se), stroke: "#14251f", "stroke-width": 1.4 }));
          group.append(svgEl("line", { x1: cx - 8, x2: cx + 8, y1: y(item.value - item.se), y2: y(item.value - item.se), stroke: "#14251f", "stroke-width": 1.4 }));
        }
        const labelY = Math.max(m.t + 15, yy - (item.se ? Math.abs(y(item.value - item.se) - yy) + 18 : 16));
        group.append(svgEl("text", { class: "chart-value-label", x: cx, y: labelY, "text-anchor": "middle" }, fmtValue(item.value, config.unit)));
        group.append(svgEl("text", { class: "chart-sig-label", x: cx, y: Math.max(m.t + 28, labelY - 18), "text-anchor": "middle" }, `字母 ${item.letter}`));
        group.append(svgEl("text", { class: "chart-axis-label", x: cx, y: m.t + plotH + 28, "text-anchor": "middle" }, labels[item.tr]));
        group.append(svgEl("text", { x: cx, y: m.t + plotH + 48, "text-anchor": "middle", fill: item.tr === "NPKM" ? "#0f5934" : "#5f6d65", "font-size": 12, "font-weight": 750 }, item.tr));
        svg.append(group);
      });
      $("#explorerInsight").innerHTML = insight(state.site, state.metric);
    }

    $("#siteButtons").addEventListener("click", (event) => {
      const button = event.target.closest("button[data-site]");
      if (!button) return;
      state.site = button.dataset.site;
      renderChart();
    });
    $("#metricButtons").addEventListener("click", (event) => {
      const button = event.target.closest("button[data-metric]");
      if (!button) return;
      state.metric = button.dataset.metric;
      renderChart();
    });
    renderChart();
  }

  function initFigures() {
    const items = [
      {
        id: "1a", label: "孔隙划分", image: "assets/figures/fig1a_reproduction.png", tag: "VECTOR DIGITISED", tagClass: "green",
        title: "Figure 1a · 孔隙度拆分",
        text: "五个试验点的图像孔隙度由表面连通孔隙（绿色）与孤立孔隙（黄色）构成，误差条和柱高均从出版社 PDF 的矢量对象数字化。",
        extra: "可核查结论：NPKM 的表面积密度与连通孔隙响应更突出；字母来自原图，共享字母表示差异不显著。",
      },
      {
        id: "1b", label: "孔径分布", image: "assets/figures/fig1b_reproduction.png", tag: "VECTOR DIGITISED", tagClass: "green",
        title: "Figure 1b · 孔径分布",
        text: "按 <30、30–100、>100 µm 三档重绘 NPK 与 NPKM 的孔隙度响应，并保留原图的误差条与显著性字母。",
        extra: "自动核查：NPKM 在五个站点均显著提高 <30 µm 孔隙度；30–100 µm 除 LC 外显著；>100 µm 在 JX、MC 显著。",
      },
      {
        id: "1c", label: "距孔隙距离", image: "assets/figures/fig1c_reproduction.png", tag: "VECTOR DIGITISED", tagClass: "green",
        title: "Figure 1c · 距孔隙距离",
        text: "保持论文面板顺序 GZL、LC、JX、MC、YL，复现任一土体体素到最近孔隙的距离。",
        extra: "从数字化均值复算：LC 缩短 30.5%，JX 缩短 28.1%，与论文正文报告值一致。",
      },
      {
        id: "table", label: "Table 1", image: "assets/figures/table1_heatmaps.png", tag: "EXACT TRANSCRIPTION", tagClass: "amber",
        title: "Table 1 · 精确数值矩阵",
        text: "平均孔径、表面积密度和连接概率均为出版社表 1 的精确转录；颜色只在同一指标内按最小值–最大值缩放。",
        extra: "质控提示：JX 站的 NPKM 连接概率为 0.24 ab，与 Control 0.07 b 共享 b，不能写成相对 Control 显著提升。",
      },
      {
        id: "effect", label: "效应量", image: "assets/figures/npkm_effect_sizes.png", tag: "DERIVED SUMMARY", tagClass: "blue",
        title: "NPKM 相对 Control 的描述性效应量",
        text: "把 Figure 1 与 Table 1 合并成四个可核查的百分比变化，帮助跨站点比较方向与量级。",
        extra: "这些百分比是描述性效应量，不是重新计算的 ANOVA 或置信区间。",
      },
    ];
    const tabs = $("#figureTabs");
    tabs.innerHTML = items.map((item, i) => `<button class="figure-tab${i === 0 ? " active" : ""}" type="button" data-fig="${item.id}" role="tab">${item.label}</button>`).join("");
    function select(id) {
      const item = items.find((x) => x.id === id) || items[0];
      $$(".figure-tab", tabs).forEach((b) => b.classList.toggle("active", b.dataset.fig === item.id));
      const img = $("#figureImage");
      img.src = item.image;
      img.alt = item.title;
      $("#figureTag").textContent = item.tag;
      $("#figureTag").className = `tag ${item.tagClass}`;
      $("#figureTitle").textContent = item.title;
      $("#figureText").textContent = item.text;
      $("#figureExtra").textContent = item.extra;
    }
    tabs.addEventListener("click", (e) => {
      const b = e.target.closest("[data-fig]");
      if (b) select(b.dataset.fig);
    });
    select("1a");
  }

  function initTable() {
    const metrics = {
      surface_area_density_per_mm: { label: "表面积密度", short: "表面积密度", unit: "mm⁻¹", letter: "surface_area_density_letter" },
      connection_probability: { label: "连接概率", short: "连接概率", unit: "", letter: "connection_probability_letter" },
      mean_pore_diameter_um: { label: "平均孔径", short: "平均孔径", unit: "µm", letter: "mean_pore_diameter_letter" },
    };
    let state = { metric: "surface_area_density_per_mm", site: "all" };
    $("#tableMetricButtons").innerHTML = Object.entries(metrics).map(([k, m]) => `<button type="button" data-table-metric="${k}">${m.label}</button>`).join("");
    const siteSelect = $("#tableSite");
    siteOrder.forEach((s) => siteSelect.insertAdjacentHTML("beforeend", `<option value="${s}">${s} · ${D.site_names[s]}</option>`));

    function render() {
      const cfg = metrics[state.metric];
      $$("button", $("#tableMetricButtons")).forEach((b) => b.classList.toggle("active", b.dataset.tableMetric === state.metric));
      $("#tableMetricHead").textContent = `${cfg.label}${cfg.unit ? ` (${cfg.unit})` : ""}`;
      const allValues = D.table1.map((r) => Number(r[state.metric]));
      const min = Math.min(...allValues), max = Math.max(...allValues);
      const rows = D.table1.filter((r) => state.site === "all" || r.site === state.site);
      $("#tableBody").innerHTML = rows.map((r) => {
        const value = Number(r[state.metric]);
        const norm = (value - min) / (max - min || 1);
        const alpha = 0.08 + norm * 0.34;
        const digits = state.metric === "connection_probability" ? 2 : 2;
        return `<tr>
          <td>${r.site}</td>
          <td>${labels[r.treatment]}<br><span style="color:var(--muted);font-size:.72rem">${r.treatment}</span></td>
          <td><span class="value-chip" style="background:rgba(22,131,74,${alpha.toFixed(2)})">${nf(value, digits)}${cfg.unit ? ` ${cfg.unit}` : ""}<span class="letter">${r[cfg.letter]}</span></span></td>
          <td><span class="tag blue">TABLE 1</span></td>
        </tr>`;
      }).join("");
    }
    $("#tableMetricButtons").addEventListener("click", (e) => {
      const b = e.target.closest("[data-table-metric]");
      if (!b) return;
      state.metric = b.dataset.tableMetric;
      render();
    });
    siteSelect.addEventListener("change", () => { state.site = siteSelect.value; render(); });
    render();
  }

  function initPnLab() {
    let treatment = "CK";
    let view = "xy";
    const config = {
      connected_to_isolated_ratio: { label: "C/I 连通孤立比", digits: 2 },
      connection_probability: { label: "连接概率 CP", digits: 2 },
      surface_connected_porosity: { label: "表面连通孔隙度", digits: 2, percent: true },
      isolated_porosity: { label: "孤立孔隙度", digits: 2, percent: true },
      junction_nodes: { label: "交汇节点", digits: 0 },
      throats: { label: "喉道数", digits: 0 },
      cycle_rank: { label: "独立环路", digits: 0 },
      mean_node_degree: { label: "平均节点度", digits: 2 },
    };
    const metricKeys = ["connected_to_isolated_ratio", "connection_probability", "surface_connected_porosity", "isolated_porosity", "junction_nodes", "throats", "cycle_rank", "mean_node_degree"];
    $("#pnTreatmentButtons").innerHTML = ["CK", "NPK", "NPKM"].map((t) => `<button type="button" data-pn-treatment="${t}"${t === treatment ? " class=\"active\"" : ""}>${t}</button>`).join("");

    function row(t) { return D.pn.metrics.find((r) => r.treatment === t); }

    function updateMetrics() {
      const r = row(treatment);
      $("#pnMetricGrid").innerHTML = metricKeys.map((key) => {
        const cfg = config[key];
        let value = Number(r[key]);
        if (cfg.percent) value *= 100;
        const text = cfg.digits === 0 ? String(Math.round(value)) : nf(value, cfg.digits) + (cfg.percent ? "%" : "");
        return `<div class="pn-stat"><strong>${text}</strong><span>${cfg.label}</span></div>`;
      }).join("");
      $("#networkSummary").textContent = `${treatment} · ${Math.round(r.junction_nodes)} 个交汇 · ${Math.round(r.throats)} 条喉道 · ${Math.round(r.cycle_rank)} 个独立环路`;
    }

    function updateProjection() {
      $("#pnProjection").src = `assets/figures/pn_projections/pn_${treatment}_${view}.png`;
      $("#pnProjection").alt = `${treatment} 处理 ${view.toUpperCase()} 方向最大强度投影`;
      $("#pnSliceCaption").textContent = `${treatment} · ${view.toUpperCase()} 投影 · 绿色连通 / 琥珀色孤立`;
      $$("[data-pn-treatment]", $("#pnTreatmentButtons")).forEach((b) => b.classList.toggle("active", b.dataset.pnTreatment === treatment));
      $$("[data-view]", $("#pnViewButtons")).forEach((b) => b.classList.toggle("active", b.dataset.view === view));
    }

    $("#pnTreatmentButtons").addEventListener("click", (e) => {
      const b = e.target.closest("[data-pn-treatment]");
      if (!b) return;
      treatment = b.dataset.pnTreatment;
      updateProjection(); updateMetrics();
    });
    $("#pnViewButtons").addEventListener("click", (e) => {
      const b = e.target.closest("[data-view]");
      if (!b) return;
      view = b.dataset.view;
      updateProjection();
    });
    $("#pnZoom").addEventListener("input", (e) => {
      const value = Number(e.target.value);
      $("#pnProjection").style.transform = `scale(${value / 100})`;
      $("#pnZoomValue").textContent = `${value}%`;
    });

    updateProjection();
    updateMetrics();
    initNetwork(state => { state.treatment = treatment; });
  }

  const networkState = { treatment: "CK", rotX: -0.28, rotY: 0.62, auto: true, dragging: false, lastX: 0, lastY: 0, previous: 0 };

  function initNetwork(onStateRequested = null) {
    const svg = $("#networkSvg");
    const autoInput = $("#networkAuto");
    if (!svg) return;
    const W = 800, H = 520;

    function rotatePoint(p, rx, ry) {
      const [x0, y0, z0] = p;
      const cy = Math.cos(ry), sy = Math.sin(ry);
      const x1 = x0 * cy + z0 * sy;
      const z1 = -x0 * sy + z0 * cy;
      const cx = Math.cos(rx), sx = Math.sin(rx);
      const y1 = y0 * cx - z1 * sx;
      const z2 = y0 * sx + z1 * cx;
      return [x1, y1, z2];
    }

    function renderNetwork() {
      const graph = D.pn.graphs[networkState.treatment];
      if (!graph) return;
      const rotated = graph.nodes.map((node) => ({ ...node, rp: rotatePoint(node.pos, networkState.rotX, networkState.rotY) }));
      const xs = rotated.map((n) => n.rp[0]), ys = rotated.map((n) => n.rp[1]);
      const minX = Math.min(...xs), maxX = Math.max(...xs), minY = Math.min(...ys), maxY = Math.max(...ys);
      const scale = Math.min((W - 150) / Math.max(maxX - minX, 1), (H - 130) / Math.max(maxY - minY, 1));
      const cx = (minX + maxX) / 2, cy = (minY + maxY) / 2;
      rotated.forEach((n) => {
        n.px = W / 2 + (n.rp[0] - cx) * scale;
        n.py = H / 2 + (n.rp[1] - cy) * scale;
      });
      const zs = rotated.map((n) => n.rp[2]);
      const zMin = Math.min(...zs), zMax = Math.max(...zs);
      const depth = (z) => (z - zMin) / (zMax - zMin || 1);
      const pieces = [];
      const sortedEdges = [...graph.edges].sort((a, b) => {
        const za = (rotated[a.source].rp[2] + rotated[a.target].rp[2]) / 2;
        const zb = (rotated[b.source].rp[2] + rotated[b.target].rp[2]) / 2;
        return za - zb;
      });
      sortedEdges.forEach((edge) => {
        const a = rotated[edge.source], b = rotated[edge.target];
        const d = (depth(a.rp[2]) + depth(b.rp[2])) / 2;
        const width = 1.0 + d * 2.2;
        const opacity = 0.24 + d * 0.62;
        pieces.push(`<line class="network-edge" x1="${a.px.toFixed(1)}" y1="${a.py.toFixed(1)}" x2="${b.px.toFixed(1)}" y2="${b.py.toFixed(1)}" stroke-width="${width.toFixed(2)}" opacity="${opacity.toFixed(2)}"><title>喉道长度 ${nf(edge.length_um, 0)} µm</title></line>`);
      });
      [...rotated].sort((a, b) => a.rp[2] - b.rp[2]).forEach((node) => {
        const d = depth(node.rp[2]);
        const radius = (3.5 + Math.min(node.degree * 1.6, 9)) * (0.75 + d * 0.55);
        pieces.push(`<circle class="network-node ${node.kind}" cx="${node.px.toFixed(1)}" cy="${node.py.toFixed(1)}" r="${radius.toFixed(2)}" opacity="${(0.55 + d * 0.45).toFixed(2)}"><title>${node.kind} · 度数 ${node.degree}</title></circle>`);
      });
      svg.innerHTML = pieces.join("");
      svg.dataset.treatment = networkState.treatment;
    }

    function tick(timestamp) {
      const dt = Math.min(40, timestamp - (networkState.previous || timestamp));
      networkState.previous = timestamp;
      if (networkState.auto && !networkState.dragging) {
        networkState.rotY += dt * 0.00022;
        renderNetwork();
      }
      requestAnimationFrame(tick);
    }

    autoInput.checked = networkState.auto;
    autoInput.addEventListener("change", () => { networkState.auto = autoInput.checked; });
    $("#networkReset").addEventListener("click", () => {
      networkState.rotX = -0.28; networkState.rotY = 0.62; renderNetwork();
    });
    svg.addEventListener("pointerdown", (e) => {
      networkState.dragging = true;
      networkState.lastX = e.clientX; networkState.lastY = e.clientY;
      svg.setPointerCapture(e.pointerId);
    });
    svg.addEventListener("pointermove", (e) => {
      if (!networkState.dragging) return;
      const dx = e.clientX - networkState.lastX, dy = e.clientY - networkState.lastY;
      networkState.lastX = e.clientX; networkState.lastY = e.clientY;
      networkState.rotY += dx * 0.009;
      networkState.rotX = Math.max(-1.35, Math.min(1.35, networkState.rotX + dy * 0.009));
      renderNetwork();
    });
    const endDrag = (e) => {
      if (!networkState.dragging) return;
      networkState.dragging = false;
      try { svg.releasePointerCapture(e.pointerId); } catch (_) {}
    };
    svg.addEventListener("pointerup", endDrag);
    svg.addEventListener("pointercancel", endDrag);

    window.addEventListener("ai4s:pn-treatment", (e) => {
      networkState.treatment = e.detail;
      renderNetwork();
    });
    renderNetwork();
    requestAnimationFrame(tick);
  }

  // Keep the renderer's treatment in sync with the visible treatment selector.
  document.addEventListener("click", (event) => {
    const button = event.target.closest("[data-pn-treatment]");
    if (button) {
      networkState.treatment = button.dataset.pnTreatment;
      window.dispatchEvent(new CustomEvent("ai4s:pn-treatment", { detail: networkState.treatment }));
    }
  });

  initKpis();
  initExplorer();
  initFigures();
  initTable();
  initPnLab();
})();
