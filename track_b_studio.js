/**
 * BharatBazaro Track B Daily Cashflow & Reels/Shorts/Pinterest Studio
 * 100% static client-side engine (works on GitHub Pages & Express dev server):
 * - Loads live high-commission picks from /data/track_b_pack.json (fallback /data/live_deals.json)
 * - Persists daily 5-post execution checklist in localStorage per calendar date
 * - Renders 9:16 Reels/Shorts (1080x1920), 2:3 Pinterest Pins (1000x1500), and 1:1 Deal Cards (1080x1080)
 * - Exports real 10-second animated 9:16 .webm Reels via HTML5 Canvas + MediaRecorder (zero API cost)
 * - Generates Hinglish & English Reels scripts, Pinterest SEO Pins, ₹1,000+ Telegram/WA broadcasts & Reddit tables
 */
(function () {
  "use strict";

  const PARTNER_TAG = "dammaiprasad-21";
  const HOST = "https://bharatbazaro.com";

  const FALLBACK_COMPARISON_HUBS = [
    { url: "/compare/best-water-heaters-geysers-india-2026.html", short_label: "Water Heaters & Geysers (10L vs 15L)", badge: "Winter Appliances · 6–8%", title: "Best Storage Water Heaters & Geysers in India (Dec 2026)", price: 5499, mrp: 11990, discount_pct: 54, commission_pct: 7.0 },
    { url: "/compare/best-secret-santa-christmas-gifts-under-500-1000-india.html", short_label: "Secret Santa Gifts Under ₹500 & ₹1,000", badge: "Christmas 2026 · 7–9%", title: "Best Secret Santa & Christmas Gifts Under ₹500 & ₹1,000 India", price: 799, mrp: 2499, discount_pct: 68, commission_pct: 8.0 },
    { url: "/compare/best-electric-kettles-cookware-under-1500-india.html", short_label: "Electric Kettles & Cookware Under ₹1,500", badge: "Home & Kitchen · 6–9%", title: "Best Electric Kettles & Non-Stick Cookware Under ₹1,500 India", price: 1435, mrp: 3899, discount_pct: 63, commission_pct: 7.5 },
    { url: "/compare/best-winter-room-heaters-blankets-india-2026.html", short_label: "Electric Blankets & Winter Humidifiers", badge: "Winter Comfort · 6–8%", title: "Best Electric Blankets & Humidifiers in India (2026)", price: 1122, mrp: 5610, discount_pct: 80, commission_pct: 7.0 },
    { url: "/compare/best-running-shoes-sneakers-under-2000-india.html", short_label: "Running Shoes & Sneakers Under ₹2,000", badge: "Fashion & Footwear · 7–9%", title: "Best Running Shoes & Sneakers Under ₹2,000 India", price: 1124, mrp: 4499, discount_pct: 75, commission_pct: 8.5 },
    { url: "/compare/best-mixer-grinders-kitchen-appliances-india.html", short_label: "Mixer Grinders & Kitchen Appliances", badge: "Kitchen Appliances · 6–8%", title: "Best Mixer Grinders & Kitchen Appliances Under ₹2,500 India", price: 1499, mrp: 3500, discount_pct: 57, commission_pct: 7.0 },
    { url: "/compare/best-massage-guns-home-fitness-india.html", short_label: "Massage Guns & Home Fitness Gear", badge: "Health & Wellness · 6–9%", title: "Best Percussion Massage Guns & Home Recovery Under ₹1,500 India", price: 799, mrp: 2999, discount_pct: 73, commission_pct: 7.5 },
    { url: "/compare/best-smart-home-led-bulbs-security-safes-india.html", short_label: "Smart Wi-Fi Bulbs & Home Security Safes", badge: "Smart Home · 5–8%", title: "Best Smart Wi-Fi Bulbs & Digital Home Safes in India", price: 4029, mrp: 9199, discount_pct: 56, commission_pct: 6.0 },
    { url: "/compare/best-lunch-boxes-thermosteel-flasks-india.html", short_label: "Lunch Boxes & Insulated Steel Bottles", badge: "Kitchen Storage · 6–9%", title: "Best Leakproof Lunch Boxes & Steel Bottles Under ₹1,000 India", price: 799, mrp: 1599, discount_pct: 50, commission_pct: 7.5 },
    { url: "/compare/best-dry-irons-home-appliances-under-1500-india.html", short_label: "Dry Irons & Everyday Home Appliances", badge: "Home Appliances · 6–8%", title: "Best Dry Irons & Everyday Home Appliances Under ₹1,500 India", price: 549, mrp: 1299, discount_pct: 58, commission_pct: 7.0 }
  ];

  const SEASONAL_HUBS = [
    {
      id: "hub-christmas-2026",
      kind: "hub",
      title: "Christmas & Secret Santa Gifts India 2026 (Under ₹500 & ₹1,000)",
      category: "Christmas Gifting",
      price: 799,
      mrp: 2499,
      discount_pct: 68,
      savings_inr: 1700,
      commission_pct: 8.0,
      est_commission_inr: 64,
      deal_url: HOST + "/sales/christmas-secret-santa-gifts-india-2026.html",
      amazon_url: HOST + "/sales/christmas-secret-santa-gifts-india-2026.html",
      image_url: ""
    },
    {
      id: "hub-winter-2026",
      kind: "hub",
      title: "Winter Appliances Clearance India 2026 (Geysers, Blankets & Humidifiers)",
      category: "Winter Appliances",
      price: 5184,
      mrp: 11290,
      discount_pct: 54,
      savings_inr: 6106,
      commission_pct: 7.0,
      est_commission_inr: 363,
      deal_url: HOST + "/sales/winter-appliances-clearance-deals-2026.html",
      amazon_url: HOST + "/sales/winter-appliances-clearance-deals-2026.html",
      image_url: ""
    }
  ];

  const DAILY_TASKS = [
    { id: "reel", title: "1. Post 1 YouTube Short & Instagram Reel (9:16 Video)", note: "Download 10s Reel below + paste Hinglish script & pinned Amazon link.", actionFilter: "high", actionChannel: "reel", actionFormat: "reel" },
    { id: "pin", title: "2. Publish 2 Pinterest India Vertical Pins (2:3)", note: "Pin Christmas Secret Santa & Geyser Comparison Guides for evergreen search traffic.", actionFilter: "compare", actionChannel: "pin", actionFormat: "pin" },
    { id: "telegram", title: "3. Send Telegram High-Ticket Broadcast (₹1,000+ Only)", note: "Post 5 verified 6%–9% commission picks — skip low-margin ₹199 clutter.", actionFilter: "high", actionChannel: "broadcast", actionFormat: "card" },
    { id: "whatsapp", title: "4. Share Christmas / Winter Gift Pack on WhatsApp", note: "Send to your WhatsApp Deals group & status with direct Amazon App links.", actionFilter: "seasonal", actionChannel: "broadcast", actionFormat: "card" },
    { id: "community", title: "5. Post 1 Helpful Comparison Answer (Reddit / Quora)", note: "Answer a real 'Best geyser / Secret Santa gift' question using the markdown table.", actionFilter: "compare", actionChannel: "community", actionFormat: "card" }
  ];

  const FORMATS = {
    reel: { w: 1080, h: 1920, label: "9:16 Reel / Short" },
    pin: { w: 1000, h: 1500, label: "2:3 Pinterest Pin" },
    card: { w: 1080, h: 1080, label: "1:1 Deal Card" }
  };

  const state = {
    deals: [],
    highTicket: [],
    compareHubs: [],
    seasonalHubs: SEASONAL_HUBS,
    filter: "high",
    sort: "comm",
    search: "",
    format: "reel",
    channel: "reel",
    lang: "hinglish",
    selected: null,
    loadedImage: null,
    animId: null,
    isRecording: false
  };

  const $ = (id) => document.getElementById(id);
  const inr = (n) => "₹" + Math.round(Number(n) || 0).toLocaleString("en-IN");

  function todayKey() {
    const d = new Date();
    return "bb_trackb_tasks_" + d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }

  function loadTasksDone() {
    try {
      return JSON.parse(localStorage.getItem(todayKey()) || "{}");
    } catch {
      return {};
    }
  }

  function saveTasksDone(map) {
    try {
      localStorage.setItem(todayKey(), JSON.stringify(map));
    } catch {
      // ignore storage quota errors
    }
  }

  function showToast(msg) {
    const el = $("toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(el._t);
    el._t = setTimeout(() => el.classList.remove("show"), 2600);
  }

  function estimateRate(title, category) {
    const text = (String(category || "") + " " + String(title || "")).toLowerCase();
    if (/fashion|shoe|sneaker|sandal|slipper|watch|bag|apparel|luggage/.test(text)) return 8.5;
    if (/beauty|skin|serum|shampoo|lotion|grooming|trimmer|hair/.test(text)) return 8.0;
    if (/home|kitchen|cookware|kettle|kadhai|mixer|lunch|bottle|flask|geyser|water heater|blanket|humidifier|iron|massager|pillow|safe/.test(text)) return 7.0;
    if (/laptop|mobile|phone|camera|earbud|headphone|tv|router|ssd|dash/.test(text)) return 2.5;
    return 5.0;
  }

  function cleanTitle(raw) {
    return String(raw || "Amazon Verified Deal")
      .replace(/^\[[^\]]+\]\s*/, "")
      .replace(/^(?:LOOT\s*DEAL|FLASH\s*DEAL)\s*[:\-–]\s*/i, "")
      .replace(/\s+/g, " ")
      .trim();
  }

  function normalizeDeal(d) {
    const asin = String(d.asin || "").trim().toUpperCase();
    const price = Math.round(Number(d.price || d.effective_price || d.list_price || 0));
    const mrpRaw = Math.round(Number(d.mrp || d.original_price || 0));
    const mrp = mrpRaw > price ? mrpRaw : price;
    const disc = Math.round(Number(d.discount_pct || d.effective_discount_pct || (mrp > price ? ((mrp - price) / mrp) * 100 : 0)));
    const title = cleanTitle(d.title);
    const rate = Number(d.commission_pct || estimateRate(title, d.category));
    const estComm = Math.round(Number(d.est_commission_inr || (price * rate) / 100));
    return {
      id: asin || ("deal-" + Math.random().toString(36).slice(2, 8)),
      kind: "deal",
      asin,
      title,
      category: String(d.category || "Deals"),
      price,
      mrp,
      discount_pct: disc,
      savings_inr: Math.max(0, mrp - price),
      commission_pct: rate,
      est_commission_inr: estComm,
      image_url: String(d.image_url || ""),
      deal_url: d.deal_url || (asin ? `${HOST}/deal/${asin}.html` : HOST),
      amazon_url: d.amazon_url || (asin ? `https://www.amazon.in/dp/${asin}?tag=${PARTNER_TAG}&linkCode=ll1&ascsubtag=bb-trackb` : HOST)
    };
  }

  function normalizeCompareHub(h) {
    const fallback = FALLBACK_COMPARISON_HUBS.find((x) => x.url === h.url) || FALLBACK_COMPARISON_HUBS[0];
    const price = Number(h.price || fallback.price || 1499);
    const mrp = Number(h.mrp || fallback.mrp || 3499);
    const rate = Number(h.commission_pct || fallback.commission_pct || 7.5);
    return {
      id: "cmp-" + h.url,
      kind: "hub",
      asin: "",
      title: h.title || h.short_label,
      category: h.badge || "Buyer Comparison Guide",
      price,
      mrp,
      discount_pct: Number(h.discount_pct || fallback.discount_pct || 58),
      savings_inr: Math.max(0, mrp - price),
      commission_pct: rate,
      est_commission_inr: Math.round((price * rate) / 100),
      image_url: "",
      deal_url: HOST + h.url,
      amazon_url: HOST + h.url
    };
  }

  async function initData() {
    let pack = null;
    try {
      const r = await fetch("/data/track_b_pack.json", { cache: "no-store" });
      if (r.ok) pack = await r.json();
    } catch {
      // fallback below
    }

    if (pack && Array.isArray(pack.all_ranked) && pack.all_ranked.length) {
      state.deals = pack.all_ranked.map(normalizeDeal);
      state.highTicket = (pack.top_high_commission || []).map(normalizeDeal);
      if (state.highTicket.length < 10) {
        const extra = state.deals.filter((d) => d.price >= 1000 && !state.highTicket.some((h) => h.id === d.id));
        state.highTicket = state.highTicket.concat(extra);
      }
      state.compareHubs = (pack.comparison_hubs && pack.comparison_hubs.length ? pack.comparison_hubs : FALLBACK_COMPARISON_HUBS).map(normalizeCompareHub);
      $("packMetaLine").textContent = `Updated ${pack.generated_at || "today"} · ${state.highTicket.length} high-ticket ₹1,000+ deals · ${state.compareHubs.length} comparison hubs · Tag: ${PARTNER_TAG}`;
    } else {
      try {
        const r2 = await fetch("/data/live_deals.json", { cache: "no-store" });
        const raw = r2.ok ? await r2.json() : [];
        state.deals = raw.filter((d) => !d.is_expired && (d.effective_price || d.list_price) > 0).map(normalizeDeal);
      } catch {
        state.deals = [];
      }
      state.highTicket = state.deals.filter((d) => d.price >= 1000).sort((a, b) => b.est_commission_inr - a.est_commission_inr);
      state.compareHubs = FALLBACK_COMPARISON_HUBS.map(normalizeCompareHub);
      $("packMetaLine").textContent = `Live feed loaded · ${state.highTicket.length} high-ticket ₹1,000+ deals · ${state.compareHubs.length} comparison hubs · Tag: ${PARTNER_TAG}`;
    }

    $("kpiHighTicketCount").textContent = String(state.highTicket.length);
    renderRoutine();
    renderQueue();
    const initial = state.highTicket[0] || state.deals[0] || state.compareHubs[0];
    if (initial) selectItem(initial);
    updateCalculator();
  }

  function renderRoutine() {
    const done = loadTasksDone();
    const tbody = $("routineList");
    tbody.innerHTML = "";
    let count = 0;

    DAILY_TASKS.forEach((task) => {
      const checked = Boolean(done[task.id]);
      if (checked) count++;
      const tr = document.createElement("tr");
      if (checked) tr.className = "task-done";
      tr.innerHTML = `
        <td style="width:34px;">
          <input type="checkbox" class="check-toggle" data-task="${task.id}" ${checked ? "checked" : ""} aria-label="${task.title}">
        </td>
        <td>
          <div class="task-title">${task.title}</div>
          <div class="task-note">${task.note}</div>
        </td>
        <td style="text-align:right;width:110px;">
          <button type="button" class="btn-ghost" data-jump="${task.id}">Prepare</button>
        </td>
      `;
      tbody.appendChild(tr);
    });

    $("kpiPostsDone").textContent = `${count} / ${DAILY_TASKS.length}`;
    $("kpiDateLabel").textContent = new Date().toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });

    tbody.querySelectorAll(".check-toggle").forEach((cb) => {
      cb.addEventListener("change", () => {
        const cur = loadTasksDone();
        cur[cb.dataset.task] = cb.checked;
        saveTasksDone(cur);
        renderRoutine();
        if (cb.checked) showToast("Post marked complete for today.");
      });
    });

    tbody.querySelectorAll("[data-jump]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const task = DAILY_TASKS.find((t) => t.id === btn.dataset.jump);
        if (!task) return;
        setFilter(task.actionFilter);
        setFormat(task.actionFormat);
        setChannel(task.actionChannel);
        const list = getVisibleItems();
        if (list.length) selectItem(list[0]);
        $("reelPinStudio").scrollIntoView({ behavior: "smooth", block: "start" });
      });
    });
  }

  function getVisibleItems() {
    let items = [];
    if (state.filter === "high") items = state.highTicket.slice();
    else if (state.filter === "compare") items = state.compareHubs.slice();
    else if (state.filter === "seasonal") items = state.seasonalHubs.concat(state.highTicket.filter((d) => /geyser|water heater|blanket|humidifier|kettle|massager|watch|gift/i.test(d.title)));
    else items = state.deals.slice();

    if (state.search) {
      const q = state.search.toLowerCase();
      items = items.filter((i) => i.title.toLowerCase().includes(q) || i.category.toLowerCase().includes(q));
    }

    items.sort((a, b) => {
      if (state.sort === "disc") return b.discount_pct - a.discount_pct;
      if (state.sort === "price") return b.price - a.price;
      return b.est_commission_inr - a.est_commission_inr;
    });
    return items;
  }

  function renderQueue() {
    const items = getVisibleItems();
    const tbody = $("queueBody");
    tbody.innerHTML = "";

    if (!items.length) {
      tbody.innerHTML = `<tr><td colspan="4" style="text-align:center;color:var(--text-muted);padding:28px;">No matching items found. Try clearing your search filter.</td></tr>`;
      return;
    }

    items.forEach((item) => {
      const tr = document.createElement("tr");
      if (state.selected && state.selected.id === item.id) tr.className = "selected";
      tr.innerHTML = `
        <td>
          <div class="item-name" title="${item.title.replace(/"/g, "&quot;")}">${item.title}</div>
          <div class="item-sub">${item.category} · ${item.commission_pct}% est. rate</div>
        </td>
        <td class="right mono">${inr(item.price)}</td>
        <td class="right mono" style="color:var(--amber-text);">${item.discount_pct}%</td>
        <td class="right mono" style="color:var(--green-text);font-weight:700;">~${inr(item.est_commission_inr)}</td>
      `;
      tr.addEventListener("click", () => selectItem(item));
      tbody.appendChild(tr);
    });
  }

  function selectItem(item) {
    state.selected = item;
    state.loadedImage = null;
    $("selectedBanner").textContent = `${item.title.slice(0, 62)}${item.title.length > 62 ? "…" : ""} · ${inr(item.price)} (${item.discount_pct}% off)`;
    $("kpiSelectedComm").textContent = `~${inr(item.est_commission_inr)} / order`;
    $("kpiSelectedRate").textContent = `${item.commission_pct}% rate on ${inr(item.price)} price`;
    renderQueue();
    updateCalculator();
    updateCopyPack();
    loadSafeProductImage(item.image_url);
    drawStudioFrame(1.0);
  }

  function updateCalculator() {
    const clicks = Number($("clicksSlider").value || 300);
    const avgComm = state.selected ? Math.max(40, state.selected.est_commission_inr) : 180;
    const ordersDay = Math.max(1, Math.round(clicks * 0.05));
    const daily = ordersDay * avgComm;
    const monthly = daily * 30;

    $("clicksTargetVal").textContent = `${clicks.toLocaleString("en-IN")} clicks/day`;
    $("calcOrdersDay").textContent = `${ordersDay} orders`;
    $("calcAvgComm").textContent = `~${inr(avgComm)}`;
    $("calcDailyInr").textContent = `${inr(daily)} / day`;
    $("calcMonthlyInr").textContent = `${inr(monthly)} / mo`;
    $("kpiMonthlyEst").textContent = `${inr(monthly)} / mo`;
    $("kpiCalcHint").textContent = `${clicks} clicks/day × 5% CVR × ~${inr(avgComm)}`;
  }

  function loadSafeProductImage(url) {
    if (!url || url.includes("/images/P/")) return;
    const trySrcs = [];
    if (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1" || window.location.hostname.includes("run.app")) {
      trySrcs.push(`/api/img-proxy?url=${encodeURIComponent(url)}`);
    }
    trySrcs.push(url);

    let idx = 0;
    function next() {
      if (idx >= trySrcs.length) return;
      const img = new Image();
      img.crossOrigin = "anonymous";
      img.onload = () => {
        if (img.naturalWidth > 20 && img.naturalHeight > 20) {
          state.loadedImage = img;
          drawStudioFrame(1.0);
        } else {
          idx++;
          next();
        }
      };
      img.onerror = () => {
        idx++;
        next();
      };
      img.src = trySrcs[idx];
    }
    next();
  }

  function wrapLines(ctx, text, maxWidth, maxLines) {
    const words = String(text || "").split(/\s+/);
    const lines = [];
    let cur = "";
    for (const w of words) {
      const test = cur ? cur + " " + w : w;
      if (ctx.measureText(test).width > maxWidth && cur) {
        lines.push(cur);
        cur = w;
        if (lines.length >= maxLines) break;
      } else {
        cur = test;
      }
    }
    if (cur && lines.length < maxLines) lines.push(cur);
    return lines;
  }

  function roundRectPath(ctx, x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  }

  /**
   * Draw studio frame at normalized time t in [0..1] (1.0 = final crisp still poster)
   */
  function drawStudioFrame(t) {
    const canvas = $("studioCanvas");
    const ctx = canvas.getContext("2d");
    const fmt = FORMATS[state.format] || FORMATS.reel;
    if (canvas.width !== fmt.w || canvas.height !== fmt.h) {
      canvas.width = fmt.w;
      canvas.height = fmt.h;
    }

    const W = fmt.w;
    const H = fmt.h;
    const item = state.selected || {
      title: "Select a high-commission deal from the queue",
      category: "BharatBazaro",
      price: 1499,
      mrp: 3999,
      discount_pct: 62,
      savings_inr: 2500
    };

    // Deep slate gradient background
    const bg = ctx.createLinearGradient(0, 0, 0, H);
    bg.addColorStop(0, "#0b1220");
    bg.addColorStop(0.55, "#111c33");
    bg.addColorStop(1, "#090f1d");
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, W, H);

    // Subtle geometric accent grid lines
    ctx.strokeStyle = "rgba(148, 163, 184, 0.07)";
    ctx.lineWidth = 2;
    for (let y = 120; y < H; y += 140) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(W, y);
      ctx.stroke();
    }

    const pad = Math.round(W * 0.07);
    const contentW = W - pad * 2;

    // Top brand header
    ctx.fillStyle = "#fbbf24";
    ctx.font = `700 ${Math.round(W * 0.032)}px "Plus Jakarta Sans", sans-serif`;
    ctx.textAlign = "left";
    ctx.fillText("BHARATBAZARO.COM  ·  VERIFIED AMAZON INDIA DROP", pad, Math.round(H * 0.065));

    // Hook Headline (animates in 0 -> 0.25)
    const hookAlpha = Math.min(1, t / 0.18);
    const customHook = ($("customHookInput").value || "").trim();
    const hookText = customHook || (item.discount_pct >= 50
      ? `STOP PAYING FULL MRP — ${item.discount_pct}% OFF LIVE`
      : `VERIFIED INDIA PRICE CHECK — SAVE ${inr(item.savings_inr)}`);

    ctx.save();
    ctx.globalAlpha = hookAlpha;
    ctx.fillStyle = "#f8fafc";
    ctx.font = `800 ${Math.round(W * 0.056)}px "Plus Jakarta Sans", sans-serif`;
    const hookLines = wrapLines(ctx, hookText, contentW, 2);
    let yCursor = Math.round(H * 0.13);
    hookLines.forEach((line) => {
      ctx.fillText(line, pad, yCursor);
      yCursor += Math.round(W * 0.068);
    });
    ctx.restore();

    // Central visual stage (Product image or clean studio card)
    const stageY = Math.round(H * 0.235);
    const stageH = Math.round(H * (state.format === "card" ? 0.36 : 0.38));
    const slideOffset = (1 - Math.min(1, Math.max(0, (t - 0.08) / 0.22))) * 40;

    ctx.save();
    ctx.translate(0, slideOffset);
    roundRectPath(ctx, pad, stageY, contentW, stageH, 28);
    ctx.fillStyle = "#ffffff";
    ctx.fill();

    if (state.loadedImage) {
      const maxImgW = contentW - 80;
      const maxImgH = stageH - 80;
      const ratio = Math.min(maxImgW / state.loadedImage.naturalWidth, maxImgH / state.loadedImage.naturalHeight);
      const dw = state.loadedImage.naturalWidth * ratio;
      const dh = state.loadedImage.naturalHeight * ratio;
      ctx.drawImage(state.loadedImage, pad + (contentW - dw) / 2, stageY + (stageH - dh) / 2, dw, dh);
    } else {
      // Crisp editorial product card fallback (guaranteed CORS-safe on GitHub Pages)
      ctx.fillStyle = "#0f172a";
      ctx.font = `800 ${Math.round(W * 0.044)}px "Plus Jakarta Sans", sans-serif`;
      ctx.textAlign = "center";
      const titleLines = wrapLines(ctx, item.title, contentW - 100, 4);
      let ty = stageY + stageH * 0.36;
      titleLines.forEach((l) => {
        ctx.fillText(l, W / 2, ty);
        ty += Math.round(W * 0.058);
      });
      ctx.fillStyle = "#475569";
      ctx.font = `600 ${Math.round(W * 0.028)}px "Plus Jakarta Sans", sans-serif`;
      ctx.fillText(`${item.category}  ·  Verified Live on Amazon.in`, W / 2, stageY + stageH - 48);
      ctx.textAlign = "left";
    }

    // Discount corner ribbon on stage
    if (item.discount_pct > 0) {
      const badgeW = Math.round(W * 0.28);
      const badgeH = Math.round(W * 0.085);
      roundRectPath(ctx, pad + contentW - badgeW - 22, stageY + 22, badgeW, badgeH, 14);
      ctx.fillStyle = "#dc2626";
      ctx.fill();
      ctx.fillStyle = "#ffffff";
      ctx.font = `800 ${Math.round(W * 0.042)}px "JetBrains Mono", monospace`;
      ctx.textAlign = "center";
      ctx.fillText(`${item.discount_pct}% OFF`, pad + contentW - badgeW / 2 - 22, stageY + 22 + badgeH * 0.67);
      ctx.textAlign = "left";
    }
    ctx.restore();

    // Product Title below stage
    const infoY = stageY + stageH + Math.round(H * 0.048);
    ctx.fillStyle = "#e2e8f0";
    ctx.font = `700 ${Math.round(W * 0.038)}px "Plus Jakarta Sans", sans-serif`;
    const nameLines = wrapLines(ctx, item.title, contentW, 2);
    let ny = infoY;
    nameLines.forEach((l) => {
      ctx.fillText(l, pad, ny);
      ny += Math.round(W * 0.048);
    });

    // Price Drop Box (animates in 0.28 -> 0.55)
    const priceProgress = Math.min(1, Math.max(0, (t - 0.25) / 0.25));
    const priceBoxY = ny + Math.round(H * 0.022);
    const priceBoxH = Math.round(H * 0.145);

    ctx.save();
    ctx.globalAlpha = 0.25 + 0.75 * priceProgress;
    roundRectPath(ctx, pad, priceBoxY, contentW, priceBoxH, 22);
    ctx.fillStyle = "#1e293b";
    ctx.fill();
    ctx.strokeStyle = "rgba(74, 222, 128, 0.45)";
    ctx.lineWidth = 3;
    ctx.stroke();

    ctx.fillStyle = "#4ade80";
    ctx.font = `800 ${Math.round(W * 0.095)}px "JetBrains Mono", monospace`;
    ctx.fillText(inr(item.price), pad + 32, priceBoxY + Math.round(priceBoxH * 0.58));

    if (item.mrp > item.price) {
      const priceW = ctx.measureText(inr(item.price)).width;
      const mrpText = `MRP ${inr(item.mrp)}`;
      ctx.fillStyle = "#94a3b8";
      ctx.font = `600 ${Math.round(W * 0.038)}px "JetBrains Mono", monospace`;
      const mx = pad + 56 + priceW;
      const my = priceBoxY + Math.round(priceBoxH * 0.52);
      ctx.fillText(mrpText, mx, my);
      const mrpW = ctx.measureText(mrpText).width;
      ctx.strokeStyle = "#ef4444";
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.moveTo(mx - 4, my - 12);
      ctx.lineTo(mx + mrpW + 4, my - 12);
      ctx.stroke();
    }

    ctx.fillStyle = "#fbbf24";
    ctx.font = `700 ${Math.round(W * 0.032)}px "Plus Jakarta Sans", sans-serif`;
    const saveMsg = item.savings_inr > 0
      ? `Instant Savings: ${inr(item.savings_inr)}  ·  Direct Amazon Shopping App Checkout`
      : "Verified Live Price  ·  Direct Amazon Shopping App Checkout";
    ctx.fillText(saveMsg, pad + 32, priceBoxY + Math.round(priceBoxH * 0.85));
    ctx.restore();

    // Bottom CTA Bar (animates in 0.58 -> 0.82)
    const ctaY = H - Math.round(H * 0.115);
    const ctaH = Math.round(H * 0.072);
    const ctaPulse = t > 0.65 && t < 0.98 ? 1 + Math.sin(t * 24) * 0.012 : 1;

    ctx.save();
    ctx.translate(W / 2, ctaY + ctaH / 2);
    ctx.scale(ctaPulse, ctaPulse);
    ctx.translate(-W / 2, -(ctaY + ctaH / 2));
    roundRectPath(ctx, pad, ctaY, contentW, ctaH, 18);
    ctx.fillStyle = "#16a34a";
    ctx.fill();

    ctx.fillStyle = "#ffffff";
    ctx.font = `800 ${Math.round(W * 0.038)}px "Plus Jakarta Sans", sans-serif`;
    ctx.textAlign = "center";
    const ctaLabel = state.format === "pin"
      ? "Compare & Check Live Price at BharatBazaro.com"
      : "Link in Pinned Comment & Bio  →  BharatBazaro.com";
    ctx.fillText(ctaLabel, W / 2, ctaY + Math.round(ctaH * 0.62));
    ctx.restore();
  }

  function playReelAnimation(onComplete) {
    if (state.animId) cancelAnimationFrame(state.animId);
    const durationMs = 10000;
    const start = performance.now();
    function tick(now) {
      const t = Math.min(1, (now - start) / durationMs);
      drawStudioFrame(t);
      if (t < 1) {
        state.animId = requestAnimationFrame(tick);
      } else {
        state.animId = null;
        if (onComplete) onComplete();
      }
    }
    state.animId = requestAnimationFrame(tick);
  }

  function recordReelVideo() {
    if (state.isRecording) return;
    if (typeof MediaRecorder === "undefined" || !$("studioCanvas").captureStream) {
      $("exportStatus").textContent = "Your browser does not support video recording. Use 'Download High-Res PNG' instead.";
      return;
    }

    // Ensure 9:16 format for Shorts/Reels export
    if (state.format !== "reel") setFormat("reel");
    state.isRecording = true;
    $("recordVideoBtn").disabled = true;
    $("exportStatus").textContent = "Recording 10-second 9:16 Reel video (1080×1920)… please keep this tab active.";

    const canvas = $("studioCanvas");
    const stream = canvas.captureStream(30);
    const mimeCandidates = ["video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"];
    const mimeType = mimeCandidates.find((m) => MediaRecorder.isTypeSupported(m)) || "video/webm";
    const chunks = [];
    let recorder;
    try {
      recorder = new MediaRecorder(stream, { mimeType, videoBitsPerSecond: 4500000 });
    } catch {
      recorder = new MediaRecorder(stream);
    }

    recorder.ondataavailable = (e) => {
      if (e.data && e.data.size > 0) chunks.push(e.data);
    };
    recorder.onstop = () => {
      state.isRecording = false;
      $("recordVideoBtn").disabled = false;
      const blob = new Blob(chunks, { type: mimeType });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      const slug = (state.selected ? state.selected.id : "bharatbazaro").toLowerCase().replace(/[^a-z0-9]+/g, "-");
      a.href = url;
      a.download = `bharatbazaro-reel-${slug}.webm`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 4000);
      $("exportStatus").textContent = "10-second 9:16 Reel video downloaded. Upload directly to YouTube Shorts or Instagram Reels.";
      showToast("9:16 Reel video downloaded.");
    };

    recorder.start();
    playReelAnimation(() => {
      setTimeout(() => {
        if (recorder.state !== "inactive") recorder.stop();
      }, 250);
    });
  }

  function downloadHighResPng() {
    drawStudioFrame(1.0);
    try {
      const dataUrl = $("studioCanvas").toDataURL("image/png");
      const a = document.createElement("a");
      const slug = (state.selected ? state.selected.id : "deal").toLowerCase().replace(/[^a-z0-9]+/g, "-");
      a.href = dataUrl;
      a.download = `bharatbazaro-${state.format}-${slug}.png`;
      a.click();
      $("exportStatus").textContent = `Saved ${FORMATS[state.format].label} (${FORMATS[state.format].w}×${FORMATS[state.format].h} PNG).`;
      showToast("High-Res PNG downloaded.");
    } catch {
      // If an external image tainted canvas unexpectedly, clear image and redraw clean vector studio card
      state.loadedImage = null;
      drawStudioFrame(1.0);
      const dataUrl = $("studioCanvas").toDataURL("image/png");
      const a = document.createElement("a");
      a.href = dataUrl;
      a.download = `bharatbazaro-${state.format}.png`;
      a.click();
      showToast("PNG downloaded (studio graphic mode).");
    }
  }

  function buildFiveDealBroadcast() {
    const picks = (state.highTicket.length >= 5 ? state.highTicket : state.deals).slice(0, 5);
    const dateStr = new Date().toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
    const lines = [
      `🔥 *TODAY'S TOP HIGH-VALUE AMAZON INDIA DROPS (${dateStr})*`,
      `✅ Verified live discounts on Home, Winter, Kitchen & Gifting:\n`
    ];
    picks.forEach((p, idx) => {
      const mrpPart = p.mrp > p.price ? ` | MRP ~${inr(p.mrp)}~` : "";
      lines.push(`${idx + 1}. *${p.title.slice(0, 62)}*`);
      lines.push(`   Price: *${inr(p.price)}* (${p.discount_pct}% OFF${mrpPart})`);
      lines.push(`   Open in Amazon App: ${p.amazon_url}\n`);
    });
    lines.push(`🎄 *Christmas & Secret Santa Gift Guide:* ${HOST}/sales/christmas-secret-santa-gifts-india-2026.html`);
    lines.push(`⚖️ *Compare Top Geysers & Winter Deals:* ${HOST}/compare/best-water-heaters-geysers-india-2026.html`);
    return lines.join("\n");
  }

  function updateCopyPack() {
    const item = state.selected;
    if (!item) return;

    $("langRow").style.display = state.channel === "reel" ? "flex" : "none";
    let text = "";

    if (state.channel === "reel") {
      if (state.lang === "hinglish") {
        text = `YOUTUBE SHORTS / REELS TITLE:
${item.discount_pct}% OFF! ${item.title.slice(0, 48)} sirf ${inr(item.price)} mein!

[0–3s HOOK — Screen par MRP ${inr(item.mrp)} cut karke ${inr(item.price)} dikhao]
"Ruko! Amazon India par ${inr(item.mrp)} mat pay karo — ye exact ${item.title.slice(0, 36)} abhi sirf ${inr(item.price)} mein mil raha hai!"

[3–12s VALUE PROOF — Live savings ${inr(item.savings_inr)} highlight karo]
"Flat ${item.discount_pct}% verified price drop hai, seedha ${inr(item.savings_inr)} ki bachat. Checkout par green coupon checkbox aur Amazon Pay ICICI 5% cashback zaroor check karna."

[12–20s CTA — Pinned comment & bio ki taraf point karo]
"Direct Amazon Shopping App link aur full comparison pinned comment aur bio mein BharatBazaro.com par hai. Stock khatam hone se pehle check kar lo!"

PINNED COMMENT (Paste immediately after upload):
Direct Amazon App Link: ${item.amazon_url}
Side-by-Side Comparison: ${item.kind === "hub" ? item.deal_url : HOST + "/compare/best-water-heaters-geysers-india-2026.html"}
#AmazonIndiaDeals #LootDealsIndia #WinterDealsIndia #ChristmasGiftsIndia #BharatBazaro`;
      } else {
        text = `YOUTUBE SHORTS / REELS TITLE:
${item.discount_pct}% OFF on ${item.title.slice(0, 48)} (${inr(item.price)} Live Deal)

[0–3s HOOK — Show slashed MRP ${inr(item.mrp)} -> ${inr(item.price)}]
"Stop before paying ${inr(item.mrp)} on Amazon India — this verified ${item.title.slice(0, 36)} just dropped to ${inr(item.price)}!"

[3–12s VALUE PROOF — Show verified savings ${inr(item.savings_inr)}]
"That is a flat ${item.discount_pct}% verified discount, saving you ${inr(item.savings_inr)} today. Check for any on-page clip coupon and 5% Amazon Pay ICICI cashback at checkout."

[12–20s CTA — Point to Pinned Comment & Bio]
"Direct Amazon Shopping App link and full side-by-side comparison are in the pinned comment and bio at BharatBazaro.com."

PINNED COMMENT:
Direct Amazon App Link: ${item.amazon_url}
Comparison Guide: ${item.kind === "hub" ? item.deal_url : HOST + "/compare/best-water-heaters-geysers-india-2026.html"}
#AmazonIndiaDeals #IndianShopping #SmartSavingsIndia #ChristmasGiftsIndia #BharatBazaro`;
      }
    } else if (state.channel === "pin") {
      const dest = item.kind === "hub" ? item.deal_url : `${HOST}/sales/christmas-secret-santa-gifts-india-2026.html`;
      text = `PINTEREST PIN TITLE (Max 100 chars):
${item.title.slice(0, 74)} — ${inr(item.price)} (${item.discount_pct}% Off)

PINTEREST PIN DESCRIPTION:
Looking for verified Amazon India discounts in December 2026? Check out ${item.title} currently live at ${inr(item.price)} (MRP ${inr(item.mrp)}, saving ${inr(item.savings_inr)}). Compare specs, verified pros/cons, and direct Amazon Shopping App links on BharatBazaro.com.

DESTINATION URL (Paste in Pinterest Link field):
${dest}

RECOMMENDED BOARD:
Amazon India Winter & Christmas Deals 2026`;
    } else if (state.channel === "broadcast") {
      text = buildFiveDealBroadcast();
    } else {
      const picks = (state.highTicket.length >= 4 ? state.highTicket : state.deals).slice(0, 4);
      const rows = picks.map((p) => `| ${p.title.slice(0, 44)} | ${inr(p.price)} | ${inr(p.mrp)} | ${p.discount_pct}% Off | [Details](${p.deal_url}) |`).join("\n");
      text = `### Side-by-Side Price Check (${item.category} — India Dec 2026)

I put together a quick verified price check comparing current Amazon India drops (filtering out inflated MRP deals):

| Product | Live Price | Verified MRP | Savings | Breakdown |
| :--- | :--- | :--- | :--- | :--- |
${rows}

Full side-by-side comparison guide (pros, cons, wattage & warranty checklist):
${item.kind === "hub" ? item.deal_url : HOST + "/compare/best-water-heaters-geysers-india-2026.html"}`;
    }

    $("copyOutput").value = text;

    // Update direct share launchers
    const encodedText = encodeURIComponent(text);
    const targetUrl = encodeURIComponent(item.deal_url);
    $("waShareBtn").href = `https://api.whatsapp.com/send?text=${encodedText}`;
    $("tgShareBtn").href = `https://t.me/share/url?url=${targetUrl}&text=${encodeURIComponent(`${item.title.slice(0, 80)} — ${inr(item.price)} (${item.discount_pct}% OFF)`)}`;
    $("pinShareBtn").href = `https://www.pinterest.com/pin/create/button/?url=${targetUrl}&description=${encodeURIComponent(item.title + " — " + inr(item.price))}`;
    $("amzDirectBtn").href = item.amazon_url;
  }

  function setFilter(f) {
    state.filter = f;
    document.querySelectorAll("[data-filter]").forEach((b) => b.classList.toggle("active", b.dataset.filter === f));
    renderQueue();
  }

  function setFormat(fmt) {
    state.format = fmt;
    document.querySelectorAll("[data-format]").forEach((b) => b.classList.toggle("active", b.dataset.format === fmt));
    drawStudioFrame(1.0);
  }

  function setChannel(ch) {
    state.channel = ch;
    document.querySelectorAll("[data-channel]").forEach((b) => b.classList.toggle("active", b.dataset.channel === ch));
    updateCopyPack();
  }

  async function copyToClipboard(str, msg) {
    try {
      await navigator.clipboard.writeText(str);
      showToast(msg || "Copied to clipboard.");
    } catch {
      const ta = $("copyOutput");
      ta.select();
      document.execCommand("copy");
      showToast(msg || "Copied to clipboard.");
    }
  }

  function bindEvents() {
    document.querySelectorAll("[data-filter]").forEach((b) => b.addEventListener("click", () => setFilter(b.dataset.filter)));
    document.querySelectorAll("[data-format]").forEach((b) => b.addEventListener("click", () => setFormat(b.dataset.format)));
    document.querySelectorAll("[data-channel]").forEach((b) => b.addEventListener("click", () => setChannel(b.dataset.channel)));
    document.querySelectorAll("[data-lang]").forEach((b) => {
      b.addEventListener("click", () => {
        state.lang = b.dataset.lang;
        document.querySelectorAll("[data-lang]").forEach((x) => x.classList.toggle("active", x.dataset.lang === state.lang));
        updateCopyPack();
      });
    });

    $("queueSearch").addEventListener("input", (e) => {
      state.search = e.target.value.trim();
      renderQueue();
    });
    $("queueSort").addEventListener("change", (e) => {
      state.sort = e.target.value;
      renderQueue();
    });
    $("clicksSlider").addEventListener("input", updateCalculator);
    $("customHookInput").addEventListener("input", () => drawStudioFrame(1.0));
    $("previewReelBtn").addEventListener("click", () => {
      $("exportStatus").textContent = "Playing 10-second Reel preview…";
      playReelAnimation(() => {
        $("exportStatus").textContent = "Preview complete. Click 'Download 10s Reel Video (.webm)' to save.";
      });
    });
    $("recordVideoBtn").addEventListener("click", recordReelVideo);
    $("downloadPngBtn").addEventListener("click", downloadHighResPng);
    $("copyScriptBtn").addEventListener("click", () => copyToClipboard($("copyOutput").value, "Copy pack copied."));
    $("copyTopBundleBtn").addEventListener("click", () => copyToClipboard(buildFiveDealBroadcast(), "5-deal high-ticket broadcast copied."));
    $("resetTodayBtn").addEventListener("click", () => {
      saveTasksDone({});
      renderRoutine();
      showToast("Today's checklist reset.");
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    bindEvents();
    initData();
  });
})();
