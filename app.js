"use strict";
(() => {
  const data = window.GA4_DATA;
  const header = document.getElementById("header");
  const main = document.getElementById("main");
  const footer = document.getElementById("footer");
  if (!data || typeof auditMetrics === "undefined") {
    main.innerHTML = "<h1>Analysis unavailable · 未能读取汇总</h1>" +
      "<p>Open index.html inside the complete preview folder. 请保留完整的 preview 目录。</p>";
    return;
  }
  const { sum, fraction, sessionRow, pathCounts, windows, weekSeries } = auditMetrics;
  const root = "https://github.com/yingluokongcheng/ga4-event-quality-sql";
  const source = root + "/blob/main/";
  const pages = ["overview", "paths", "devices"];
  const scopes = ["all", "touch", "not_touch"];
  const devices = ["desktop", "mobile", "tablet"];
  const charts = ["view_events", "cart_events", "checkout_events", "purchase_events"];
  const groups = windows(data.daily);
  const flagged = data.daily.filter(r => r.flagged);
  const overall = sessionRow(data.sessions, "all", "ALL_DEVICES");
  const initial = () => ({
    page: "overview", zh: false, period: 0, scope: "all", device: "ALL_DEVICES",
    compatible: false, trend: "recorded", focusDevice: "desktop"
  });
  let state = initial();
  const t = (en, zh) => state.zh ? zh : en;
  const n = x => x == null ? "—" : x.toLocaleString("en-US");
  const pct = x => x == null ? "—" : (100 * x).toFixed(2) + "%";
  const pp = (x, y) => pct(fraction(x, y));
  const when = iso => new Date(iso + "T00:00:00Z").toLocaleDateString(
    t("en-US", "zh-CN"), {month: "short", day: "numeric", timeZone: "UTC"});
  const dev = key => ({
    desktop: t("Desktop", "桌面端"), mobile: t("Mobile", "移动端"),
    tablet: t("Tablet", "平板端"), ALL_DEVICES: t("All devices", "全部设备")
  })[key];
  const cohort = key => ({
    all: t("All sessions", "全部会话"), touch: t("Touches flagged days", "涉及异常日期"),
    not_touch: t("Outside flagged days", "未涉及异常日期")
  })[key];
  const title = key => ({
    overview: t("Overview", "概览"), paths: t("Purchase paths", "购买路径"), devices: t("Devices", "设备对比")
  })[key];
  const stageNames = () => [t("Item views", "商品浏览"), t("Add to cart", "加入购物车"),
    t("Checkout starts", "开始结算"), t("Purchases", "购买")];
  const spanName = i => [t("All 92 days", "全部 92 天"), t("Nov 2–15", "11 月 2–15 日"), t("Nov 21–24", "11 月 21–24 日")][i];

  const symbols = {
    arrow: '<path d="M4 12h15m-6-6 6 6-6 6"/>',
    out: '<path d="M6 18 18 6M7 6h11v11"/>',
    code: '<path d="m7 7-5 5 5 5m10-10 5 5-5 5M14 4l-4 16"/>',
    calendar: '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4M3 10h18"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7v1"/>',
    plus: '<path d="M6 12h12M12 6v12"/>',
    chart: '<path d="M5 19v-6m7 6V5m7 14V9"/>',
    stack: '<path d="m3 7 9-4 9 4-9 4-9-4zm0 5 9 4 9-4M3 17l9 4 9-4"/>',
    desktop: '<rect x="2" y="4" width="20" height="13" rx="2"/><path d="M8 21h8m-4-4v4"/>',
    mobile: '<rect x="6" y="2" width="12" height="20" rx="2"/><path d="M11 18h2"/>',
    tablet: '<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M11 18h2"/>',
    check: '<path d="m5 12 4 4L19 6"/>'
  };
  const icon = name => `<svg aria-hidden="true" class="icon" viewBox="0 0 24 24" fill="none"
    stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.85">${symbols[name]}</svg>`;
  function link(url, label, symbol = "out") {
    return `<a class="external" href="${url}" target="_blank" rel="noreferrer noopener">${label} ${icon(symbol)}</a>`;
  }
  function choice(field, values, label, name) {
    return `<div class="choice" role="group" aria-label="${name}">${values.map(value =>
      `<button type="button" data-field="${field}" data-value="${value}" aria-pressed="${state[field] === value}">${label(value)}</button>`
    ).join("")}</div>`;
  }
  function select(field, values, label, name) {
    return `<label class="select"><span>${name}</span><select data-field="${field}">${values.map(value =>
      `<option value="${value}"${state[field] === value ? " selected" : ""}>${label(value)}</option>`
    ).join("")}</select></label>`;
  }
  function nav(page, label, style = "next") {
    return `<a class="${style}" href="${url(page)}">${label} ${icon("arrow")}</a>`;
  }
  function note(body) {
    return `<div class="note">${icon("info")}<div>${body}</div></div>`;
  }
  function details(label, content, key) {
    return `<details id="${key}"><summary>${label} ${icon("plus")}</summary><div class="detail">${content}</div></details>`;
  }
  function table(headers, rows, caption = "") {
    return `<div class="table-wrap" tabindex="0"><table>${caption ? `<caption>${caption}</caption>` : ""}
      <thead><tr>${headers.map(h => `<th scope="col">${h}</th>`).join("")}</tr></thead>
      <tbody>${rows.map(row => `<tr><th scope="row">${row[0]}</th>${row.slice(1).map(c => `<td>${c}</td>`).join("")}</tr>`).join("")}</tbody>
    </table></div>`;
  }
  function sheet(number, heading, body, controls = "") {
    return `<div class="section-head"><div><div class="kicker">${number}</div><h2>${heading}</h2></div>${controls}</div>${body}`;
  }
  function headline(kicker, heading, copy) {
    return `<div class="headline"><div class="kicker">${kicker}</div><h1>${heading}</h1><p>${copy}</p></div>`;
  }

  function chrome() {
    document.documentElement.lang = t("en", "zh-CN");
    document.title = "GA4 · " + title(state.page) + t(" | Purchase journey audit", " | 购买路径诊断");
    document.getElementById("skip").textContent = t("Skip to findings", "跳到分析内容");
    header.innerHTML = `<div class="bar">
      <a class="brand" href="${url("overview")}"><span class="mark"><svg aria-hidden="true" viewBox="0 0 32 32">
        <path d="M6 23v-6m9 6V7m9 16V12" fill="none" stroke="currentColor" stroke-width="5" stroke-linecap="round"/>
        <circle cx="6" cy="8" r="2.75" fill="#fcbb6a"/></svg></span>GA4 <span class="slash">/</span> ${t("Journey audit", "购买路径诊断")}</a>
      <nav aria-label="${t("Case study", "案例导航")}">${pages.map(page =>
        `<a href="${url(page)}"${page === state.page ? ' aria-current="page"' : ""}>${title(page)}</a>`).join("")}</nav>
      <div class="tools">${link(root, t("GitHub", "GitHub"), "code")}
        <button id="language" lang="${t("zh-CN", "en")}" type="button">${t("中文", "English")}</button>
      </div></div>`;
    footer.innerHTML = `<div class="foot">
      <div><strong>${t("About this analysis", "关于本分析")}</strong>
      <p>${t("This case uses saved aggregates from a third-party GA4 extract. Its completeness has not been independently checked against Google’s source tables. Missing purchase records cannot establish churn.",
        "本案例使用第三方 GA4 扁平化副本的固定汇总，未与 Google 原始表独立核对完整性。未观察到购买不能证明客户流失。")}</p></div>
      <div class="references">${link(source + "docs/BUSINESS_CASE.md", t("Business case", "业务案例"))}
        ${link(source + "docs/METRICS.md", t("Metric definitions", "指标口径"))}
        ${link(source + "docs/SQL_WALKTHROUGH.md", t("SQL walkthrough", "SQL 导读"))}
        ${link(root + "/tree/main/reports/analysis", t("Source tables", "汇总数据"))}</div></div>`;
  }

  function hero() {
    const share = fraction(overall.purchase_outside_strict, overall.purchase_sessions);
    return `<section class="hero">
      <div class="story">
        <div class="eyebrow"><span class="accent"></span>${t("Product analytics", "产品分析")} <i></i> ${t("Nov 2020 – Jan 2021", "2020 年 11 月至 2021 年 1 月")}</div>
        <h1>${t("Can we trust the<br>purchase funnel?", "这条购买漏斗<br>值得信任吗？")}</h1>
        <p>${t("Before changing checkout, check whether the data captured the steps leading up to a purchase.",
          "在调整结算流程前，先检查数据是否记录了购买前的关键步骤。")}</p>
        ${nav("paths", t("Explore purchase paths", "查看购买路径"), "hero-link")}
      </div>
      <div class="finding">
        <div class="big">${pct(share)}</div>
        <p>${t(`<strong>${n(overall.purchase_outside_strict)} of ${n(overall.purchase_sessions)}</strong> purchase sessions lacked a complete, strictly ordered path.`,
          `在 ${n(overall.purchase_sessions)} 个有购买记录的会话中，<strong>${n(overall.purchase_outside_strict)} 个</strong>缺少严格有序的完整路径。`)}</p>
        <div class="rail" aria-hidden="true"><span style="width:${share * 100}%"></span></div>
        <div class="key"><span><b class="dot gold"></b>${t("Incomplete", "路径不完整")}</span>
          <span><b class="dot mint"></b>${t("Strictly complete", "严格完整")} ${pct(1 - share)}</span></div>
      </div></section>
      <dl class="totals">${[
        [t("Event rows", "事件记录"), n(sum(data.daily, "event_rows"))],
        [t("Identifiable sessions", "可识别会话"), n(overall.sessions)],
        [t("Purchase sessions", "有购买记录的会话"), n(overall.purchase_sessions)],
        [t("Flagged days", "异常日期"), `${flagged.length} <small>/ ${data.daily.length}</small>`]
      ].map(([label, count]) => `<div><dt>${label}</dt><dd>${count}</dd></div>`).join("")}</dl>`;
  }

  // Shared, keyboard-accessible date cursor. A record gap gets a gray band, never a zero bar.
  function smallChart(rows, field, index) {
    const top = auditMetrics.peak(rows, field);
    const width = 920 / rows.length;
    const bars = rows.map((r, i) => {
      const x = width * i;
      const height = top > 0 ? 62 * r[field] / top : 0;
      const band = !r.has_records ? "gap" : r.flagged ? "flag" : null;
      const bg = band ? `<rect x="${x}" y="0" width="${width + 0.1}" height="66" class="${band}"/>` : "";
      const bar = r.has_records && height > 0 ?
        `<rect x="${x + width * 0.14}" y="${65 - height}" width="${width * 0.72}" height="${height}" rx="1.2" class="bar-fill"/>` : "";
      return bg + bar;
    }).join("");
    return `<div class="mini serie-${index}">
      <div class="series-name">${stageNames()[index]}<span>${t("Peak", "单日最高")} ${n(top)}</span></div>
      <div class="plot" data-plot>
        <svg aria-hidden="true" viewBox="0 0 920 66" preserveAspectRatio="none">${bars}</svg>
        <i class="cursor"></i>
      </div><strong data-reading="${field}"></strong></div>`;
  }
  function updateCursor(index) {
    const rows = groups[state.period];
    const row = rows[index];
    if (!row) return;
    const date = document.getElementById("cursor-date");
    date.textContent = when(row.observed_date) + (row.flagged ? t(" · Flagged", " · 异常日期") : "");
    date.classList.toggle("hot", row.flagged);
    const range = document.getElementById("date-cursor");
    range.value = index;
    const stats = charts.map((key, i) => {
      const value = row.has_records ? n(row[key]) : t("No records", "无记录");
      document.querySelector(`[data-reading="${key}"]`).textContent = value;
      return stageNames()[i] + " " + value;
    });
    range.setAttribute("aria-valuetext", [date.textContent, ...stats].join(", "));
    document.querySelectorAll(".cursor").forEach(el => {
      el.style.left = (index + 0.5) / rows.length * 100 + "%";
    });
  }
  function coverage() {
    const rows = groups[state.period];
    const subset = state.period ? rows : flagged;
    const first = rows[0].observed_date;
    const last = rows[rows.length - 1].observed_date;
    const periods = choice("period", [0, 1, 2], spanName, t("Event window", "事件日期范围"));
    const tableRows = rows.map(row => [row.observed_date + (row.flagged ? " *" : ""),
      ...charts.map(key => row.has_records ? n(row[key]) : "—")]);
    return `<section class="panel coverage">${sheet(t("01 / Measurement", "01 / 事件质量"),
      t("Purchases continued without cart events", "没有加购记录的日子，仍然记录到购买"), "", periods)}
      <p class="sub">${t("Daily events across all devices. Selecting a period updates only the charts, totals and table in this section.",
        "按事件日期统计全部设备。时段切换只影响本区图表和明细。")}</p>
      <div class="chart-tools">
        <div class="legend"><span><b class="swatch"></b>${t("Zero-cart days", "零加购日期")}</span>
          <span>${t("Independent scales", "各图独立刻度")}</span></div>
        <output id="cursor-date" for="date-cursor"></output>
      </div>
      <div class="plots">${charts.map((key, i) => smallChart(rows, key, i)).join("")}</div>
      <div class="ruler"><span>${when(first)}</span><input id="date-cursor" type="range" min="0" max="${rows.length - 1}" step="1"
        aria-label="${t("Inspect daily event counts", "逐日查看事件数")}"><span>${when(last)}</span></div>
      <p class="caption">${t("Point at a bar or move the slider to read all four counts for a day. The shaded periods include days with other records but zero cart events.",
        "指向柱形或移动滑块，查看同一天的四类事件数。橙色区域表示当天有其他事件记录，加购记录为零。")}</p>
      <div class="callout">
        <div><strong>${n(sum(subset, "purchase_events"))}</strong><span>${t("purchase events", "次购买事件")}</span></div>
        <p>${t(`Across ${subset.length} flagged days, the extract still contains ${n(sum(subset, "checkout_events"))} checkout starts. Check cart-event collection and export changes against release logs for these dates.`,
          `这 ${subset.length} 个异常日期仍有 ${n(sum(subset, "checkout_events"))} 次开始结算。建议对照版本日志排查这些日期的加购采集与导出过程。`)}</p>
      </div>
      ${details(t("Daily event table", "逐日事件表"), table([t("Date", "日期"), ...stageNames()], tableRows,
        t("* Fixed audit flag · all devices", "* 固定异常日期 · 全部设备")), "daily-table")}
      <div class="references">${link(source + "diagnostics/zero_cart_runs.sql", t("Inspect the window SQL", "查看窗口函数 SQL"))}
      ${link(source + "reports/analysis/daily_coverage.csv", t("Daily counts", "每日汇总"))}</div>
    </section>`;
  }
  function compareCohorts(device, interactive) {
    return `<div class="cohorts">${scopes.map(scope => {
      const r = sessionRow(data.sessions, scope, device);
      const part = pp(r.purchase_outside_strict, r.purchase_sessions);
      const tag = interactive ? "button" : "div";
      const attr = interactive ? `type="button" data-field="scope" data-value="${scope}" aria-pressed="${scope === state.scope}"` : "";
      return `<${tag} class="cohort" ${attr}><span>${cohort(scope)}</span><strong>${part}</strong>
        <span>${n(r.purchase_outside_strict)} / ${n(r.purchase_sessions)}</span>
        <i class="track"><i style="width:${part}"></i></i></${tag}>`;
    }).join("")}</div>`;
  }
  function overview() {
    return hero() + coverage() + `<section class="panel">${sheet(t("02 / Session evidence", "02 / 会话证据"),
      t("Do the 18 days explain the whole gap?", "18 天异常能解释所有缺口吗？"),
      `<p class="sub">${t("Share of purchase sessions missing a strict path · full period · all devices", "严格路径不完整的购买会话占比 · 全时段 · 全部设备")}</p>
      ${compareCohorts("ALL_DEVICES", false)}
      <p>${t("Even outside those dates, 1,255 of 4,033 purchase sessions still lack a complete path. Keep both groups under review before interpreting the gap as drop-off.",
        "即使未涉及这 18 天，4,033 个购买会话中仍有 1,255 个缺少严格完整路径。应继续核查两组的记录质量，再判断用户行为。")}</p>
      ${note(t("1,071 counts purchase events on flagged days. 815 counts purchase sessions with any event on a flagged day. One session can cross midnight or contain several purchases.",
        "1,071 是发生在异常日期的购买事件数。815 是任一事件涉及异常日期且有购买记录的会话数。同一会话可以跨日或多次购买。"))}
      ${nav("paths", t("See how paths were classified", "查看路径分类"))}`)}
      </section>`;
  }
  function filters(includeDevice) {
    return `<div class="filters">
      ${select("scope", scopes, cohort, t("Session group", "会话组"))}
      ${includeDevice ? select("device", ["ALL_DEVICES", ...devices], dev, t("Device", "设备")) : ""}
      <span class="stamp">${icon("calendar")}${t("All 92 days", "全部 92 天")}</span>
    </div><p class="caption">${t("A session touches a flagged day if any event in its full history falls on that day. Other sessions may also have gaps.",
      "先按完整历史构建会话。任一事件落在异常日期，即归入涉及组。未涉及组也可能存在记录缺口。")}</p>`;
  }
  function followup() {
    const rows = data.followup.map(r => [
      r.full_24h ? t("Full 24h", "完整 24 小时") : t("Short window", "观察不足 24 小时"),
      r.near_start ? t("Yes", "是") : t("No", "否"),
      r.ambiguous_anchor ? t("Yes", "是") : t("No", "否"),
      n(r.checkout_users), n(r.recorded_purchase_users), n(r.other_session_purchase_users)
    ]);
    return details(t("Separate check · Purchases within 24 hours", "独立观察 · 24 小时内的购买记录"),
      `<p>${t("All devices and all dates, independent of the session filters. Each pseudo-user enters at the first identifiable checkout. Keep short windows separate. A purchase in another session may overlap with a same-session purchase and cannot establish cart recovery.",
        "全部日期和设备，独立于会话筛选。按每个伪用户首次可识别结算确定起点，观察不足 24 小时的单列。跨会话购买可能与同会话购买重叠，无法据此推断购物车挽回。")}</p>`
      + table([t("Window", "观察期"), t("Near start", "靠近起点"), t("Ambiguous anchor", "锚点不唯一"),
        t("Checkout", "有结算"), t("Purchase", "有购买"), t("Other session", "跨会话购买")],
        rows, t("Unit · pseudo-users", "单位 · 伪用户")), "follow-up");
  }
  function paths() {
    const r = sessionRow(data.sessions, state.scope, state.device);
    const f = pathCounts(r, state.compatible);
    const labels = [t("Strictly ordered", "严格顺序完整"), t("Compatible only with ties", "仅同刻兼容"),
      t("All stages, wrong order", "阶段齐全但顺序不符"), t("Missing a prerequisite", "缺少前置阶段")];
    const counts = [r.strict_purchase, r.tie_only, r.all_present_not_ordered, r.missing_prerequisite];
    const mode = choice("compatible", [false, true], value => value ? t("Allow ties", "允许同刻") : t("Strict order", "严格顺序"),
      t("Timestamp rule", "时间顺序规则"));
    const classification = labels.map((label, i) =>
      `<div class="class-row c${i}"><span>${label}</span><div class="track"><i style="width:${pp(counts[i], r.purchase_sessions)}"></i></div>
        <strong>${n(counts[i])}</strong><small>${pp(counts[i], r.purchase_sessions)}</small></div>`
    ).join("");
    const rows = f.stages.map((count, index) => [stageNames()[index], n(count),
      index ? n(f.stages[index - 1]) : "—", pct(f.continuation[index])]);
    return headline(t("02 / Purchase paths", "02 / 购买路径"),
      t("How much does event order matter?", "事件顺序能解释多少差异？"),
      t("Follow item view → cart → checkout → purchase within a session. Compare strictly increasing timestamps with a rule that also accepts simultaneous events.",
        "按商品浏览 → 加购 → 开始结算 → 购买追踪同一会话。切换严格递增与允许同刻，比较可识别的路径。"))
      + filters(true) + `<section class="panel">${sheet(t("Path reconstruction", "路径重建"), t("Which paths qualify?", "哪些路径符合条件？"), "", mode)}
        <div class="readout" aria-live="polite"><div><div class="kicker">${state.compatible ? t("Compatible paths", "同刻兼容口径完整路径") : t("Strict paths", "严格完整路径")}</div>
          <strong>${n(f.complete)}<small> / ${n(r.purchase_sessions)}</small></strong>
          <span>${t("purchase sessions", "个购买会话")}</span></div>
          <div><div class="kicker">${t("Outside this path", "不符合当前顺序")}</div><strong>${pct(f.incomplete)}</strong>
          <span>${t(`${n(f.outside)} purchase sessions`, `${n(f.outside)} 个购买会话`)}</span></div></div>
        <p>${t(`Allowing ties adds <strong>${n(r.tie_only)}</strong> possible paths in this group. Equal timestamps leave the actual order unknown.`,
          `该组允许同刻后新增 <strong>${n(r.tie_only)}</strong> 条可能路径。时间戳相同，无法确认实际发生顺序。`)}</p>
        <h3>${t("Four mutually exclusive classes", "四类互斥的购买会话")}</h3>
        <p class="caption">${t("Classes remain fixed when you change the timestamp rule. Percentages use purchase sessions only.",
          "切换时间规则时，四类原始计数保持不变。比例以购买会话为分母。")}</p>
        <div class="class-list">${classification}</div>
        ${details(t("Stage counts and denominators", "各步骤计数和分母"),
          `<p>${t(`Among sessions with an item view, ${n(f.complete)} / ${n(r.view_sessions)} (${pct(f.perView)}) qualify. Each next step uses its own preceding count. Rules can change the denominator, so continuation rates do not form interval bounds.`,
          `有浏览记录的会话中，完整路径占 ${n(f.complete)} / ${n(r.view_sessions)}（${pct(f.perView)}）。各阶段以上一步为分母，两套口径的继续率不能组成上下界。`)}</p>` +
          table([t("Stage", "阶段"), t("Sessions", "会话数"), t("Prior count", "上一步会话数"), t("Continuation", "观察继续率")], rows), "stage-counts")}
        <div class="references">${link(source + "sql/02_paths.sql", t("View path SQL", "查看路径 SQL"))}
          ${link(source + "reports/analysis/session_comparisons.csv", t("Session counts", "会话汇总"))}</div></section>
      <section class="panel">${sheet(t("Fixed comparison", "固定对照"), t("Incomplete strict paths", "严格路径不完整占比"), "")}
        <p class="sub">${t("Select a group to change the breakdown above. These comparisons always use strict order and the selected device.", "点击分组可更新上方明细。此处始终按严格顺序和所选设备计算。")}</p>
        ${compareCohorts(state.device, true)}
        ${followup()}
        ${nav("devices", t("Compare devices", "对比设备"))}</section>`;
  }

  function weeklyChart(series) {
    const key = state.trend;
    const top = Math.max(0.01, ...series.map(w => w[key] || 0));
    const cap = Math.ceil(top * 100) / 100;
    const cells = series.map(w => {
      const value = w[key];
      const label = when(w.date) + (w.partial ? "*" : "");
      return `<div class="week ${value == null ? "no-week" : ""}">
        <div class="week-space"><i style="--ratio:${100 * (value || 0) / cap}%"></i></div>
        <strong>${pct(value)}</strong><span>${label}</span></div>`;
    }).join("");
    return `<div class="week-wrap" tabindex="0"><div class="weeks">${cells}</div></div>
      <p class="caption">${t("Weeks start on Monday. * Only November 1 falls inside the first week of the sample. A dash means the group or denominator is unavailable.",
        "周一为每周起点。* 首周只观察到 11 月 1 日。缺少该组或分母时显示横线。")}</p>
      ${details(t("Weekly counts and denominators", "每周计数和分母"), table([
        t("Week of", "周起点"), t("Days", "天数"), t("Sessions", "会话数"), t("With a purchase", "有购买"),
        t("Incomplete strict", "严格路径不完整"), t("Recorded rate", "购买记录比例"), t("Incomplete share", "不完整占比")
      ], series.map(w => [w.date, w.days, n(w.sessions), n(w.purchases), n(w.outside), pct(w.recorded), pct(w.missing)])), "weekly-table")}`;
  }
  function deviceView() {
    const series = weekSeries(data.weekly, state.scope, state.focusDevice);
    const cards = devices.map(device => {
      const r = sessionRow(data.sessions, state.scope, device);
      return `<button type="button" class="dev-card" data-field="focusDevice" data-value="${device}" aria-pressed="${device === state.focusDevice}">
        <span class="device-name">${icon(device)}${dev(device)}${device === state.focusDevice ? icon("check") : ""}</span>
        <strong>${pp(r.purchase_sessions, r.sessions)}</strong>
        <span>${n(r.purchase_sessions)} / ${n(r.sessions)}</span>
        <span class="separate">${t("Incomplete strict paths", "严格路径不完整")}<b>${pp(r.purchase_outside_strict, r.purchase_sessions)}</b></span>
        <span>${n(r.purchase_outside_strict)} / ${n(r.purchase_sessions)}</span></button>`;
    }).join("");
    return headline(t("03 / Device comparison", "03 / 设备对比"), t("Compare the evidence by device", "不同设备记录了什么？"),
      t("Device mix and recording quality can influence the observed rates. Compare the sample sizes before drawing conclusions about the interface.",
        "设备构成与记录质量都可能影响比例。判断界面体验之前，先看不同组的样本规模。")) +
      filters(false) + `<section class="panel">${sheet(t("Descriptive comparison", "描述性对照"),
        t("Sessions with a purchase record", "有购买记录的会话占比"),
        `<p class="sub">${t("Purchase sessions / identifiable sessions. Select a device to explore its weekly figures.",
          "购买会话数 ÷ 可识别会话数。选择下方设备查看每周明细。")}</p>
         <div class="devs">${cards}</div>
         ${note(t("The second measure uses purchase sessions as its denominator. Differences do not demonstrate better UX or a causal effect.",
          "第二个比例以有购买记录的会话为分母。设备差异不能证明界面优劣或因果效果。"))}`)}
        </section>
        <section class="panel">${sheet(t("Weekly detail", "周度详情"), dev(state.focusDevice) + " · " + cohort(state.scope), "",
          choice("trend", ["recorded", "missing"], value => value === "recorded" ? t("Purchase records", "购买记录率") : t("Incomplete paths", "路径不完整率"), t("Metric", "指标")))}
        <p class="sub">${state.trend === "recorded" ?
          t("Purchase sessions / sessions by week first observed", "按会话首次观察周计算，购买会话数 ÷ 会话数") :
          t("Incomplete strict paths / purchase sessions by week first observed", "按会话首次观察周计算，严格路径不完整的购买会话数 ÷ 购买会话数")}</p>
        ${weeklyChart(series)}
        <div class="references">${link(source + "sql/marts/summary.sql", t("View comparison SQL", "查看对比 SQL"))}
          ${link(source + "reports/analysis/weekly_device.csv", t("Weekly counts", "周汇总"))}</div>
        ${nav("overview", t("Return to overview", "返回概览"))}</section>`;
  }
  // The URL is a shareable view, never raw input to the page markup.
  function url(page = state.page) {
    const base = initial();
    const params = new URLSearchParams();
    for (const [key, value] of Object.entries(state)) {
      if (key !== "page" && value !== base[key]) params.set(key, value);
    }
    return "#" + page + (params.size ? "?" + params.toString() : "");
  }
  function readView() {
    const [page, query] = location.hash.slice(1).split("?");
    const params = new URLSearchParams(query);
    const view = initial();
    if (pages.includes(page)) view.page = page;
    for (const [key, values] of Object.entries({
      zh: [true, false], period: [0, 1, 2], scope: scopes, device: ["ALL_DEVICES", ...devices],
      compatible: [true, false], trend: ["recorded", "missing"], focusDevice: devices
    })) {
      const value = values.find(item => String(item) === params.get(key));
      if (value !== undefined) view[key] = value;
    }
    state = view;
  }
  function render({keepDetails = false, keepDate = false} = {}) {
    const saved = keepDetails ? [...main.querySelectorAll("details[open]")].map(d => d.id) : [];
    const current = keepDate ? document.getElementById("date-cursor")?.valueAsNumber : undefined;
    chrome();
    main.innerHTML = state.page === "overview" ? overview() : state.page === "paths" ? paths() : deviceView();
    for (const id of saved) {
      const element = document.getElementById(id);
      if (element) element.open = true;
    }
    if (state.page === "overview") {
      updateCursor(current ?? (state.period === 0 ? 22 : 0));
      for (const plot of main.querySelectorAll("[data-plot]")) {
        const inspect = event => {
          const box = plot.getBoundingClientRect();
          const length = groups[state.period].length;
          updateCursor(Math.max(0, Math.min(length - 1, Math.floor((event.clientX - box.left) * length / box.width))));
        };
        plot.addEventListener("pointermove", inspect);
        plot.addEventListener("click", inspect);
      }
    }
  }
  function change(field, value, target) {
    state[field] = value;
    if (field === "device" && devices.includes(value)) state.focusDevice = value;
    // Local files may disallow History API changes. Internal navigation still works via hashes.
    try { history.replaceState(null, "", url()); } catch { /* No server required. */ }
    render({keepDetails: true, keepDate: field !== "period"});
    document.querySelector(target)?.focus({preventScroll: true});
  }
  document.addEventListener("click", event => {
    const button = event.target.closest("button");
    if (!button) return;
    if (button.id === "language") return change("zh", !state.zh, "#language");
    const {field, value} = button.dataset;
    if (!field) return;
    const next = field === "period" ? Number(value) : field === "compatible" ? value === "true" : value;
    change(field, next, `[data-field="${field}"][data-value="${value}"]`);
  });
  main.addEventListener("change", event => {
    const select = event.target.closest("select");
    if (select) change(select.dataset.field, select.value, `select[data-field="${select.dataset.field}"]`);
  });
  main.addEventListener("input", event => {
    if (event.target.id === "date-cursor") updateCursor(event.target.valueAsNumber);
  });
  document.getElementById("skip").addEventListener("click", event => {
    event.preventDefault();
    main.focus();
  });
  window.addEventListener("hashchange", () => {
    readView();
    render();
    window.scrollTo(0, 0);
    main.focus({preventScroll: true});
  });
  readView();
  render();
})();
