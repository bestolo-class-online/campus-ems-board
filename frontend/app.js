(() => {
  const SVG_NS = "http://www.w3.org/2000/svg";

  const SESSION_PW_KEY = "ems-view-password";

  const state = {
    activeSeries: "totalKwh",
    refreshSeconds: 30,
    countdown: 30,
    latestData: null,
    dataMode: "auto", // auto | api | encrypted | plain | demo
    encryptedPayload: null,
  };

  const SERIES_META = {
    totalKwh: { label: "總用電", color: "#f58220" },
    acKwh: { label: "冷氣總用電", color: "#0b7dda" },
    pvKwh: { label: "總發電", color: "#129c5a" },
  };

  const GROUP_COLORS = ["#6db33f", "#34d35e", "#e8549b", "#94a3b8", "#3b82f6"];

  function el(id) {
    return document.getElementById(id);
  }

  function fmtNum(val, decimals = 2) {
    const n = Number(val);
    if (!Number.isFinite(n)) return "--";
    return n.toLocaleString("zh-TW", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    });
  }

  function fmtInt(val) {
    const n = Number(val);
    if (!Number.isFinite(n)) return "--";
    return Math.round(n).toLocaleString("zh-TW");
  }

  function updateClock() {
    const now = new Date();
    const y = now.getFullYear();
    const m = String(now.getMonth() + 1).padStart(2, "0");
    const d = String(now.getDate()).padStart(2, "0");
    const hh = String(now.getHours()).padStart(2, "0");
    const mm = String(now.getMinutes()).padStart(2, "0");
    const ss = String(now.getSeconds()).padStart(2, "0");
    el("clockDate").textContent = `${y}年${m}月${d}日`;
    el("clockTime").textContent = `${hh}:${mm}:${ss}`;
  }

  function buildStandaloneDemo() {
    const now = new Date();
    const hNow = now.getHours();
    const total = [13.2, 14.5, 12.8, 14.1, 15.0, 15.8, 16.9, 34.8, 64.5, 71.2, 76.4, 78.0, 79.1, 56.8, 62.9, 48.2, 29.4, 19.6, 16.5, 15.2, 14.8, 14.0, 13.6, 13.1]
      .map((v, i) => (i <= hNow ? v : null));
    const ac = [0, 0, 0, 0, 0, 0, 0, 0.3, 0.5, 0.8, 0.7, 0.4, 0.3, 0.2, 0.3, 0.2, 0, 0, 0, 0, 0, 0, 0, 0]
      .map((v, i) => (i <= hNow ? v : null));
    const pv = [0, 0, 0, 0, 0, 0, 1.8, 12.5, 28.4, 44.2, 56.0, 62.8, 60.5, 48.2, 29.6, 14.0, 2.0, 0, 0, 0, 0, 0, 0, 0]
      .map((v, i) => (i <= hNow ? v : null));

    return {
      mode: "mock",
      status: "mock",
      message: "離線模擬預覽（未偵測到後端 /api/dashboard，可直接啟動 FastAPI 取得即時代理資料）",
      updatedAt: now.toISOString(),
      school: {
        area: "示範區",
        name: "示範國小",
        title: "校園能源資訊看板",
        subtitle: "班班有冷氣，校校會發電",
      },
      weather: { condition: "多雲時晴", temperatureC: 21, humidityPct: 78, windKmh: 3 },
      energy: {
        total: { todayKwh: 632.5, monthKwh: 20485.875, yearKwh: 192450.2 },
        ac: { todayKwh: 3.672, monthKwh: 434.563, yearKwh: 5820.4 },
        pv: { todayKwh: 360.0, monthKwh: 18418.375, yearKwh: 168420.0 },
        carbon: { co2SavedKg: 79831.1, treesEquivalent: 6653 },
      },
      demand: { contractKw: 0, currentKw: 0, loadRatioPct: 0, adrResponse: "不同意", adrPlan: "無執行中方案" },
      devices: {
        mainMeter: { online: 1, total: 1 },
        acMainMeter: { online: 1, total: 1 },
        pvMeter: { online: 1, total: 1 },
        commAc: { online: 39, total: 124, running: 0 },
        irAc: { online: 0, total: 0 },
        subMeter: { online: 60, total: 61, running: 20 },
        computeUnit: { online: 1, total: 1 },
        gatewayUnit: { online: 60, total: 61 },
        signage: { online: 1, total: 1 },
      },
      hourly: {
        labels: Array.from({ length: 24 }, (_, i) => String(i).padStart(2, "0")),
        totalKwh: total,
        acKwh: ac,
        pvKwh: pv,
      },
      buildingGroups: [
        { name: "A棟", kw: 0.51 },
        { name: "B棟", kw: 0.93 },
        { name: "C棟", kw: 0.76 },
        { name: "D棟", kw: 0.0 },
      ],
      topRooms: [
        { rank: 1, code: "B48", alias: "B48", kwh: 0.16 },
        { rank: 2, code: "A42", alias: "A42", kwh: 0.11 },
        { rank: 3, code: "C43", alias: "C43", kwh: 0.11 },
        { rank: 4, code: "C45", alias: "C45", kwh: 0.11 },
        { rank: 5, code: "B24", alias: "B24", kwh: 0.11 },
        { rank: 6, code: "B25", alias: "B25", kwh: 0.11 },
        { rank: 7, code: "B34", alias: "B34", kwh: 0.11 },
        { rank: 8, code: "B36", alias: "B36", kwh: 0.11 },
        { rank: 9, code: "C12", alias: "C12", kwh: 0.11 },
        { rank: 10, code: "B21", alias: "B21", kwh: 0.11 },
      ],
      notice: "節約用電，愛護地球｜離開教室請隨手關燈與關閉冷氣電源。",
    };
  }

  function renderStatus(data) {
    const pill = el("statusPill");
    const statusText = el("statusText");
    const banner = el("banner");

    pill.className = "status-pill";
    banner.className = "banner";

    if (data.mode === "live" && data.status === "ok") {
      pill.classList.add("live");
      statusText.textContent = "LIVE 即時連線";
      banner.hidden = true;
    } else if (data.status === "partial" || data.status === "stale" || data.status === "warning") {
      pill.classList.add(data.status);
      statusText.textContent = data.status === "stale" ? "快取備援" : "部分連線";
      banner.classList.add(data.status);
      banner.textContent = data.message || "部分資料讀取中。";
      banner.hidden = false;
    } else if (data.status === "error") {
      pill.classList.add("error");
      statusText.textContent = "連線異常";
      banner.classList.add("error");
      banner.textContent = data.message || "無法連線至 EMS 主機。";
      banner.hidden = false;
    } else {
      pill.classList.add("mock");
      statusText.textContent = "DEMO 模擬資料";
      banner.textContent = data.message || "目前顯示模擬資料。";
      banner.hidden = false;
    }
  }

  function renderHourlyChart(hourly) {
    const container = el("hourlyChart");
    container.textContent = "";

    const values = hourly?.[state.activeSeries] || [];
    const labels = hourly?.labels || Array.from({ length: 24 }, (_, i) => String(i).padStart(2, "0"));
    const meta = SERIES_META[state.activeSeries] || SERIES_META.totalKwh;

    const width = 760;
    const height = 240;
    const padL = 46;
    const padR = 14;
    const padT = 18;
    const padB = 28;
    const plotW = width - padL - padR;
    const plotH = height - padT - padB;

    const validNums = values.filter((v) => typeof v === "number" && Number.isFinite(v));
    const maxVal = Math.max(1, ...(validNums.length ? validNums : [1]));
    const yMax = maxVal * 1.15;

    const svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);

    // Y 軸網格線
    const ticks = 4;
    for (let i = 0; i <= ticks; i++) {
      const ratio = i / ticks;
      const y = padT + plotH - ratio * plotH;
      const val = yMax * ratio;

      const line = document.createElementNS(SVG_NS, "line");
      line.setAttribute("x1", String(padL));
      line.setAttribute("x2", String(width - padR));
      line.setAttribute("y1", String(y));
      line.setAttribute("y2", String(y));
      line.setAttribute("class", "chart-grid-line");
      svg.appendChild(line);

      const txt = document.createElementNS(SVG_NS, "text");
      txt.setAttribute("x", String(padL - 8));
      txt.setAttribute("y", String(y + 4));
      txt.setAttribute("text-anchor", "end");
      txt.setAttribute("class", "chart-axis-text");
      txt.textContent = val >= 10 ? val.toFixed(0) : val.toFixed(1);
      svg.appendChild(txt);
    }

    // 24 小時長條
    const slotW = plotW / Math.max(1, labels.length);
    const barW = Math.max(6, slotW * 0.62);

    labels.forEach((lbl, idx) => {
      const val = values[idx];
      const cx = padL + idx * slotW + slotW / 2;

      const xTxt = document.createElementNS(SVG_NS, "text");
      xTxt.setAttribute("x", String(cx));
      xTxt.setAttribute("y", String(height - 8));
      xTxt.setAttribute("text-anchor", "middle");
      xTxt.setAttribute("class", "chart-axis-text");
      xTxt.textContent = lbl;
      svg.appendChild(xTxt);

      if (typeof val === "number" && Number.isFinite(val) && val >= 0) {
        const barH = Math.max(val > 0 ? 2 : 0, (val / yMax) * plotH);
        const rect = document.createElementNS(SVG_NS, "rect");
        rect.setAttribute("x", String(cx - barW / 2));
        rect.setAttribute("y", String(padT + plotH - barH));
        rect.setAttribute("width", String(barW));
        rect.setAttribute("height", String(barH));
        rect.setAttribute("rx", "4");
        rect.setAttribute("fill", meta.color);
        rect.setAttribute("class", "chart-bar");

        const title = document.createElementNS(SVG_NS, "title");
        title.textContent = `${lbl}:00 ${meta.label} ${fmtNum(val, 2)} kWh`;
        rect.appendChild(title);
        svg.appendChild(rect);
      }
    });

    container.appendChild(svg);
  }

  function renderGroups(groups) {
    const container = el("groupChart");
    container.textContent = "";

    const list = Array.isArray(groups) ? groups : [];
    const maxKw = Math.max(0.1, ...list.map((g) => Number(g.kw) || 0));

    list.forEach((g, idx) => {
      const kw = Number(g.kw) || 0;
      const pct = Math.min(100, (kw / maxKw) * 100);

      const row = document.createElement("div");
      row.className = "group-row";

      const name = document.createElement("span");
      name.className = "group-name";
      name.textContent = g.name || "-";

      const track = document.createElement("div");
      track.className = "group-track";

      const fill = document.createElement("div");
      fill.className = "group-fill";
      fill.style.width = `${pct.toFixed(1)}%`;
      fill.style.background = GROUP_COLORS[idx % GROUP_COLORS.length];
      track.appendChild(fill);

      const val = document.createElement("span");
      val.className = "group-val";
      val.textContent = `${fmtNum(kw, 2)} kW`;

      row.append(name, track, val);
      container.appendChild(row);
    });
  }

  function renderTopRooms(rooms) {
    const body = el("topRoomsBody");
    body.textContent = "";

    (Array.isArray(rooms) ? rooms : []).forEach((r) => {
      const tr = document.createElement("tr");

      const tdRank = document.createElement("td");
      const badge = document.createElement("span");
      badge.className = "rank-badge";
      if (r.rank === 1) badge.classList.add("top1");
      else if (r.rank === 2) badge.classList.add("top2");
      else if (r.rank === 3) badge.classList.add("top3");
      badge.textContent = String(r.rank ?? "-");
      tdRank.appendChild(badge);

      const tdCode = document.createElement("td");
      tdCode.textContent = r.code || "-";

      const tdAlias = document.createElement("td");
      tdAlias.textContent = r.alias || "-";

      const tdKwh = document.createElement("td");
      tdKwh.className = "num";
      tdKwh.textContent = `${fmtNum(r.kwh, 3)} kWh`;

      tr.append(tdRank, tdCode, tdAlias, tdKwh);
      body.appendChild(tr);
    });
  }

  function renderDevices(devices) {
    const grid = el("deviceGrid");
    grid.textContent = "";

    const items = [
      { key: "mainMeter", label: "總電表" },
      { key: "acMainMeter", label: "冷氣總電表" },
      { key: "pvMeter", label: "PV 電表" },
      { key: "commAc", label: "通訊冷氣", showRunning: true },
      { key: "irAc", label: "IR 冷氣" },
      { key: "subMeter", label: "分電表", showRunning: true },
      { key: "computeUnit", label: "運算裝置" },
      { key: "gatewayUnit", label: "介接裝置" },
      { key: "signage", label: "電子看板" },
    ];

    items.forEach(({ key, label, showRunning }) => {
      const info = devices?.[key] || { online: 0, total: 0 };
      const online = Number(info.online) || 0;
      const total = Number(info.total) || 0;

      const card = document.createElement("div");
      card.className = "device-item";
      if (total === 0) card.classList.add("off");
      else if (online === total) card.classList.add("healthy");
      else card.classList.add("warn");

      const lbl = document.createElement("span");
      lbl.className = "device-label";
      lbl.textContent = label;

      const cnt = document.createElement("span");
      cnt.className = "device-count";
      cnt.textContent = `${online} / ${total}`;
      card.append(lbl, cnt);

      if (showRunning && info.running !== undefined) {
        const sub = document.createElement("span");
        sub.className = "device-sub";
        sub.textContent = `運轉數：${info.running} / ${online}`;
        card.appendChild(sub);
      }

      grid.appendChild(card);
    });
  }

  function renderDashboard(data) {
    state.latestData = data;
    renderStatus(data);

    // 標題與學校資訊
    el("dashboardTitle").textContent = data.school?.title || "校園能源資訊看板";
    el("dashboardSubtitle").textContent = data.school?.subtitle || "班班有冷氣，校校會發電";
    el("schoolLabel").textContent = `${data.school?.area || ""} ・ ${data.school?.name || ""}`;

    // KPI
    el("totalToday").textContent = fmtNum(data.energy?.total?.todayKwh, 2);
    el("totalMonth").textContent = fmtNum(data.energy?.total?.monthKwh, 1);
    el("totalYear").textContent = fmtNum(data.energy?.total?.yearKwh, 0);

    el("pvToday").textContent = fmtNum(data.energy?.pv?.todayKwh, 2);
    el("pvMonth").textContent = fmtNum(data.energy?.pv?.monthKwh, 1);
    el("pvYear").textContent = fmtNum(data.energy?.pv?.yearKwh, 0);

    el("acToday").textContent = fmtNum(data.energy?.ac?.todayKwh, 2);
    el("acMonth").textContent = fmtNum(data.energy?.ac?.monthKwh, 1);
    el("acYear").textContent = fmtNum(data.energy?.ac?.yearKwh, 0);

    el("co2Saved").textContent = fmtNum(data.energy?.carbon?.co2SavedKg, 0);
    el("treesEquiv").textContent = fmtInt(data.energy?.carbon?.treesEquivalent);

    // 天氣
    el("weatherCondition").textContent = data.weather?.condition || "--";
    el("weatherTemp").textContent = fmtInt(data.weather?.temperatureC);
    el("weatherHumidity").textContent = fmtInt(data.weather?.humidityPct);
    el("weatherWind").textContent = fmtInt(data.weather?.windKmh);

    // 需量與 ADR
    const loadPct = Math.max(0, Math.min(100, Number(data.demand?.loadRatioPct) || 0));
    el("contractKw").textContent = fmtNum(data.demand?.contractKw, 0);
    el("currentKw").textContent = fmtNum(data.demand?.currentKw, 0);
    el("loadRatioText").textContent = `${fmtNum(loadPct, 0)}%`;
    el("loadRatioBar").style.width = `${loadPct}%`;
    el("adrBadge").textContent = `ADR：${data.demand?.adrResponse || "--"}`;
    el("adrPlan").textContent = data.demand?.adrPlan || "無";

    // 圖表與清單
    renderHourlyChart(data.hourly);
    renderGroups(data.buildingGroups);
    renderTopRooms(data.topRooms);
    renderDevices(data.devices);

    // 公告與時間
    el("noticeText").textContent = data.notice || "歡迎蒞臨校園能源資訊看板";
    const updatedDate = data.updatedAt ? new Date(data.updatedAt) : new Date();
    el("lastUpdated").textContent = updatedDate.toLocaleTimeString("zh-TW", { hour12: false });
  }

  function b64ToBytes(b64) {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return bytes;
  }

  async function decryptPayload(encObj, password) {
    if (!window.crypto || !window.crypto.subtle) {
      throw new Error("目前瀏覽器不支援 Web Crypto 解密（請使用 HTTPS 或現代瀏覽器）");
    }
    const enc = new TextEncoder();
    const salt = b64ToBytes(encObj.salt);
    const iv = b64ToBytes(encObj.iv);
    const ct = b64ToBytes(encObj.ct);
    const iterations = Number(encObj.iter) || 200000;

    const baseKey = await window.crypto.subtle.importKey(
      "raw",
      enc.encode(password),
      "PBKDF2",
      false,
      ["deriveKey"]
    );
    const aesKey = await window.crypto.subtle.deriveKey(
      { name: "PBKDF2", salt, iterations, hash: "SHA-256" },
      baseKey,
      { name: "AES-GCM", length: 256 },
      false,
      ["decrypt"]
    );
    const plainBuf = await window.crypto.subtle.decrypt(
      { name: "AES-GCM", iv },
      aesKey,
      ct
    );
    return JSON.parse(new TextDecoder("utf-8").decode(plainBuf));
  }

  function showLockOverlay(showError = "") {
    const overlay = el("lockOverlay");
    const err = el("lockError");
    overlay.hidden = false;
    el("lockBtn").hidden = true;
    if (showError) {
      err.textContent = showError;
      err.hidden = false;
    } else {
      err.hidden = true;
    }
    setTimeout(() => el("passwordInput")?.focus(), 50);
  }

  function hideLockOverlay() {
    el("lockOverlay").hidden = true;
    el("lockError").hidden = true;
    el("lockBtn").hidden = state.dataMode !== "encrypted";
  }

  async function loadConfig() {
    try {
      const res = await fetch("/api/config", { cache: "no-store" });
      if (!res.ok) return;
      const cfg = await res.json();
      if (Number(cfg.refreshSeconds) >= 10) {
        state.refreshSeconds = Number(cfg.refreshSeconds);
        state.countdown = state.refreshSeconds;
      }
    } catch {
      // GitHub Pages 靜態模式無 /api/config
    }
  }

  async function fetchDashboard(force = false) {
    try {
      // 1) 若尚未鎖定模式，先偵測 FastAPI /api/dashboard
      if (state.dataMode === "auto" || state.dataMode === "api") {
        const apiUrl = force ? "/api/dashboard?refresh=true" : "/api/dashboard";
        try {
          const res = await fetch(apiUrl, { cache: "no-store" });
          const contentType = res.headers.get("content-type") || "";
          if (res.ok && contentType.includes("application/json")) {
            const data = await res.json();
            state.dataMode = "api";
            renderDashboard(data);
            return;
          }
        } catch {
          // 繼續檢查靜態 JSON（GitHub Pages 模式）
        }
      }

      // 2) 檢查加密靜態檔 ./data.enc.json
      if (state.dataMode === "auto" || state.dataMode === "encrypted") {
        try {
          const res = await fetch(`./data.enc.json?t=${Date.now()}`, { cache: "no-store" });
          if (res.ok) {
            const encObj = await res.json();
            if (encObj && encObj.ct && encObj.salt && encObj.iv) {
              state.dataMode = "encrypted";
              state.encryptedPayload = encObj;
              const savedPw = sessionStorage.getItem(SESSION_PW_KEY);
              if (savedPw) {
                try {
                  const data = await decryptPayload(encObj, savedPw);
                  hideLockOverlay();
                  renderDashboard(data);
                  return;
                } catch {
                  sessionStorage.removeItem(SESSION_PW_KEY);
                  showLockOverlay("密碼已變更或無效，請重新輸入。");
                  return;
                }
              }
              showLockOverlay("");
              return;
            }
          }
        } catch {
          // 繼續檢查明文 data.json
        }
      }

      // 3) 檢查明文靜態檔 ./data.json
      if (state.dataMode === "auto" || state.dataMode === "plain") {
        try {
          const res = await fetch(`./data.json?t=${Date.now()}`, { cache: "no-store" });
          if (res.ok) {
            const data = await res.json();
            state.dataMode = "plain";
            renderDashboard(data);
            return;
          }
        } catch {
          // 進入離線示範預覽
        }
      }

      // 4) 離線／示範模式
      state.dataMode = "demo";
      renderDashboard(buildStandaloneDemo());
    } finally {
      state.countdown = state.refreshSeconds;
      el("countdown").textContent = String(state.countdown);
    }
  }

  function setupInteractions() {
    // 頁籤切換
    document.querySelectorAll(".tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".tab").forEach((t) => {
          t.classList.remove("active");
          t.setAttribute("aria-selected", "false");
        });
        btn.classList.add("active");
        btn.setAttribute("aria-selected", "true");
        state.activeSeries = btn.dataset.series || "totalKwh";
        if (state.latestData) renderHourlyChart(state.latestData.hourly);
      });
    });

    // 手動更新
    el("refreshBtn").addEventListener("click", () => fetchDashboard(true));

    // 主題切換
    const savedTheme = localStorage.getItem("ems-theme") || "light";
    document.documentElement.setAttribute("data-theme", savedTheme);
    el("themeBtn").textContent = savedTheme === "dark" ? "☀️ 明亮" : "🌙 深色";

    el("themeBtn").addEventListener("click", () => {
      const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      localStorage.setItem("ems-theme", next);
      el("themeBtn").textContent = next === "dark" ? "☀️ 明亮" : "🌙 深色";
    });

    // 全螢幕電視模式
    el("fullscreenBtn").addEventListener("click", async () => {
      try {
        if (!document.fullscreenElement) {
          await document.documentElement.requestFullscreen();
        } else {
          await document.exitFullscreen();
        }
      } catch {
        // 瀏覽器若禁止則略過
      }
    });

    // 密碼解鎖表單（AES-256-GCM 靜態加密模式）
    el("unlockForm")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const input = el("passwordInput");
      const btn = el("unlockBtn");
      const pw = input.value;
      if (!pw || !state.encryptedPayload) return;
      btn.disabled = true;
      btn.textContent = "解密中…";
      try {
        const data = await decryptPayload(state.encryptedPayload, pw);
        sessionStorage.setItem(SESSION_PW_KEY, pw);
        input.value = "";
        hideLockOverlay();
        renderDashboard(data);
      } catch {
        showLockOverlay("密碼錯誤，請再試一次。");
      } finally {
        btn.disabled = false;
        btn.textContent = "解鎖看板";
      }
    });

    // 一鍵鎖定（清除目前分頁暫存密碼）
    el("lockBtn")?.addEventListener("click", () => {
      sessionStorage.removeItem(SESSION_PW_KEY);
      state.latestData = null;
      showLockOverlay("");
    });
  }

  async function init() {
    setupInteractions();
    updateClock();
    setInterval(updateClock, 1000);

    await loadConfig();
    await fetchDashboard(false);

    setInterval(() => {
      state.countdown -= 1;
      if (state.countdown <= 0) {
        fetchDashboard(false);
      } else {
        el("countdown").textContent = String(state.countdown);
      }
    }, 1000);
  }

  init();
})();
