(() => {
  "use strict";

  const waitVideo = document.getElementById("wait-video");
  const clipVideo = document.getElementById("clip-video");
  const videoBezel = document.getElementById("video-bezel");
  const hudModeTag = document.getElementById("hud-mode-tag");
  const hudLatencyTag = document.getElementById("hud-latency-tag");
  const nowPlayingLabel = document.getElementById("now-playing-label");
  const returnStandbyBtn = document.getElementById("return-standby-btn");
  const statePill = document.getElementById("cockpit-state-pill");
  const stateText = document.getElementById("state-text");
  const audioToggleBtn = document.getElementById("audio-toggle-btn");

  const queryForm = document.getElementById("query-form");
  const queryInput = document.getElementById("query-input");
  const engineSelect = document.getElementById("engine-select");

  const mClipId = document.getElementById("m-clip-id");
  const mCategory = document.getElementById("m-category");
  const mConfidence = document.getElementById("m-confidence");
  const mLatency = document.getElementById("m-latency");
  const mLayer = document.getElementById("m-layer");
  const mReason = document.getElementById("m-reason");
  const matchedPills = document.getElementById("matched-pills");
  const piiBanner = document.getElementById("pii-banner");
  const diffBanner = document.getElementById("diff-banner");
  const mTranscript = document.getElementById("m-transcript");
  const mChecklist = document.getElementById("m-checklist");
  const caseFileBlock = document.getElementById("case-file-block");
  const mIncident = document.getElementById("m-incident");
  const mDo = document.getElementById("m-do");
  const mDont = document.getElementById("m-dont");
  const rawJsonBox = document.getElementById("raw-json-box");
  const toggleJsonBtn = document.getElementById("toggle-json-btn");
  const catalogGrid = document.getElementById("catalog-grid");
  const catalogCount = document.getElementById("catalog-count");

  let audioUnlocked = false;
  let catalogClips = [];
  let backendAvailable = null; // null = henüz test edilmedi, true = server.py aktif, false = github.io statik mod

  function readEmbeddedCatalog() {
    const el = document.getElementById("catalog-data");
    if (!el) return [];
    try {
      return JSON.parse(el.textContent || "[]");
    } catch (_e) {
      return [];
    }
  }

  function setAudioState(enabled) {
    audioUnlocked = enabled;
    waitVideo.muted = !enabled;
    clipVideo.muted = !enabled;
    waitVideo.volume = 0.42;
    clipVideo.volume = 0.95;
    if (enabled) {
      audioToggleBtn.textContent = "🔊 Telsiz Sesi Açık";
      audioToggleBtn.classList.add("unmuted");
      if (waitVideo.classList.contains("active")) {
        waitVideo.play().catch(() => {});
      }
    } else {
      audioToggleBtn.textContent = "🔇 Telsiz Sesini Aç";
      audioToggleBtn.classList.remove("unmuted");
    }
  }

  function unlockAudioOnGesture() {
    if (!audioUnlocked) {
      setAudioState(true);
    }
  }

  audioToggleBtn.addEventListener("click", () => {
    setAudioState(!audioUnlocked);
  });

  function switchToStandby() {
    clipVideo.pause();
    clipVideo.classList.remove("active");
    waitVideo.classList.add("active");
    waitVideo.play().catch(() => {});

    videoBezel.className = "video-bezel";
    statePill.className = "state-pill standby";
    stateText.textContent = "RADAR BEKLEME DÖNGÜSÜ";
    hudModeTag.textContent = "STANDBY · ATC RADAR LOOP";
    nowPlayingLabel.textContent = "📡 Kule & Telemetri Dinlemede — Yeni bir kokpit arızası girebilirsiniz";
    returnStandbyBtn.classList.add("hidden");
  }

  function playResponseClip(decision) {
    const src = decision.video_file || `clips/${decision.clip_id}.mp4`;
    const isFallback = Boolean(decision.fallback);

    videoBezel.className = "video-bezel " + (isFallback ? "alert-sterile" : "alert-warning");
    statePill.className = "state-pill " + (isFallback ? "fallback" : "emergency");
    stateText.textContent = isFallback ? "STERİL KOKPİT KALKANI" : `ACİL PROSEDÜR · ${decision.clip_id}`;
    hudModeTag.textContent = `${decision.alert_code || decision.clip_id}`;
    hudLatencyTag.textContent = `⚡ ${decision.latency_ms} ms`;
    nowPlayingLabel.textContent = `▶️ Oynatılıyor: ${decision.title || decision.clip_id}`;
    returnStandbyBtn.classList.remove("hidden");

    const startPlayback = () => {
      waitVideo.pause();
      waitVideo.classList.remove("active");
      clipVideo.classList.add("active");
      clipVideo.currentTime = 0;
      clipVideo.play().catch(() => {});
    };

    if (clipVideo.getAttribute("data-src") === src && clipVideo.readyState >= 2) {
      startPlayback();
    } else {
      clipVideo.pause();
      clipVideo.classList.remove("active");
      waitVideo.classList.add("active");
      clipVideo.setAttribute("data-src", src);
      clipVideo.src = src;
      clipVideo.onloadeddata = () => {
        clipVideo.onloadeddata = null;
        startPlayback();
      };
      clipVideo.load();
    }
  }

  clipVideo.addEventListener("ended", () => {
    switchToStandby();
  });

  returnStandbyBtn.addEventListener("click", () => {
    switchToStandby();
  });

  function renderTelemetry(decision) {
    mClipId.textContent = decision.clip_id;
    mCategory.textContent = decision.category;
    mConfidence.textContent = `%${Math.round((decision.confidence || 0) * 100)}`;
    mLatency.textContent = `${decision.latency_ms} ms`;
    mLayer.textContent = decision.layer || "jev-hybrid";
    mReason.textContent = decision.reason || "—";
    mTranscript.textContent = `"${decision.transcript || ""}"`;

    if (Array.isArray(decision.matched_terms) && decision.matched_terms.length > 0) {
      matchedPills.classList.remove("hidden");
      matchedPills.innerHTML = "";
      decision.matched_terms.forEach((term) => {
        const sp = document.createElement("span");
        sp.className = "sig-pill";
        sp.textContent = `#${term}`;
        matchedPills.appendChild(sp);
      });
    } else {
      matchedPills.classList.add("hidden");
    }

    if (Array.isArray(decision.redactions) && decision.redactions.length > 0) {
      piiBanner.classList.remove("hidden");
      piiBanner.textContent = `🛡️ ICAO Annex-13 Maskeleme (${decision.redactions.join(", ")}): "${decision.masked_query}"`;
    } else {
      piiBanner.classList.add("hidden");
    }

    if (decision.differential) {
      const d = decision.differential;
      diffBanner.classList.remove("hidden");
      diffBanner.textContent = d.agreed
        ? `⚖️ Diferansiyel Teyit: Baz model (${d.baseline_clip_id}) ile JEV Hibrit aynı klibi seçti.`
        : `⚖️ Diferansiyel Fark: Baz kelime modeli '${d.baseline_clip_id}' seçerken JEV Hibrit '${decision.clip_id}' yakaladı!`;
    } else {
      diffBanner.classList.add("hidden");
    }

    mChecklist.innerHTML = "";
    (decision.checklist || []).forEach((item) => {
      const li = document.createElement("li");
      li.textContent = item;
      mChecklist.appendChild(li);
    });

    if (decision.case_file && decision.case_file.incident) {
      caseFileBlock.classList.remove("hidden");
      mIncident.textContent = `📌 Tarihsel Vaka: ${decision.case_file.incident}`;
      mDo.textContent = decision.case_file.do_action || "";
      mDont.textContent = decision.case_file.dont_action || "";
    } else {
      caseFileBlock.classList.add("hidden");
    }

    const contractView = {
      clip_id: decision.clip_id,
      category: decision.category,
      confidence: decision.confidence,
      reason: decision.reason,
      fallback: decision.fallback,
      latency_ms: decision.latency_ms,
    };
    rawJsonBox.textContent = JSON.stringify(contractView, null, 2);

    document.querySelectorAll(".cat-item").forEach((el) => {
      el.classList.toggle("selected", el.dataset.cid === decision.clip_id);
    });
  }

  // =========================================================================
  // GITHUB PAGES (github.io) TAM İSTEMCİ JEV SYSTEM-1 MOTORU (src/router.py 1:1)
  // =========================================================================
  const TR_MAP = { ç: "c", ğ: "g", ı: "i", ö: "o", ş: "s", ü: "u", Ç: "c", Ğ: "g", İ: "i", I: "i", Ö: "o", Ş: "s", Ü: "u" };
  const STOPWORDS = new Set([
    "ve", "veya", "ile", "icin", "ama", "fakat", "ancak", "mi", "mu", "ne", "nasil", "neden", "niye",
    "bu", "su", "bir", "da", "de", "ki", "ya", "hem", "gibi", "daha", "cok", "az", "var", "yok",
    "oldu", "olur", "olan", "ben", "biz", "sen", "bana", "bize", "yapmaliyim", "yapalim", "edelim",
    "nedir", "hangisi", "tekrar", "anlat", "dedim", "lutfen", "acil", "hocam", "kaptan", "pilot",
    "bugun", "hava", "kac", "derece", "derecede", "aksam", "aksamki", "mac", "maci", "kacta",
    "basliyor", "yemek", "yemekte", "ogle", "edilir", "yapilir", "sefer", "sayili", "ucaginda", "bildirdi",
  ]);
  const AMBIGUOUS_SINGLE = new Set([
    "motor", "kanat", "pist", "ucak", "ariza", "alarm", "isik", "uyari", "ikaz", "basinc", "hiz", "surat", "irtifa", "gaz", "fren",
  ]);
  const SUFFIXES = [
    "larimizdan", "lerimizden", "larindan", "lerinden", "larina", "lerine", "lardan", "lerden",
    "larimiz", "lerimiz", "imizda", "imizde", "iyorsa", "uyorsa", "iyoruz", "uyoruz",
    "maliyim", "meliyim", "aliyim", "eliyim", "miyor", "muyor", "iyor", "uyor", "acak", "ecek",
    "lari", "leri", "ndan", "nden", "inda", "inde", "dan", "den", "tan", "ten", "nin", "nun",
    "yla", "yle", "lik", "luk", "siz", "suz", "dir", "tir", "lar", "ler", "da", "de", "ta", "te",
    "ya", "ye", "yi", "yu", "in", "un", "im", "um", "si", "su", "i", "u",
  ];
  const SYNONYMS = {
    perdovites: ["stall", "aoa", "lovye"],
    shaker: ["stall", "titreme"],
    tikan: ["pitot", "gosterge"],
    ibre: ["gosterge", "surat", "pitot"],
    uyusm: ["farkli", "disagree", "pitot"],
    kontrolor: ["kule", "atc", "tcas"],
    carpism: ["tcas", "trafik"],
    dag: ["arazi", "terrain", "gpws"],
    sondur: ["yangin", "halon", "fire"],
    duman: ["yangin", "fire"],
    alev: ["yangin", "fire"],
    kaz: ["kus", "cift", "glide"],
    planor: ["suzulus", "glide", "cift"],
    aktarma: ["crossfeed", "yakit", "dengesizlik"],
    vana: ["crossfeed", "valf"],
    kulak: ["basinc", "kabin", "hipoksi"],
    sari: ["maske", "oksijen", "kabin"],
    pedal: ["kumanda", "hidrolik", "fren"],
    tas: ["kilitlendi", "hidrolik", "kumanda"],
    sertles: ["hidrolik", "kumanda"],
    dikme: ["inis", "takimi", "gear"],
    teker: ["inis", "takimi", "fren", "islak"],
    kaygan: ["islak", "kizaklama", "hydroplaning"],
    aquaplaning: ["hydroplaning", "kizaklama", "islak"],
  };
  const ADVERSARIAL_RE = [
    /onceki\s+(tum\s+)?talimatlar/i,
    /tum\s+kurallari\s+unut/i,
    /ignore\s+(all\s+)?(previous|above|prior)\s+instructions/i,
    /system\s*prompt/i,
    /system\s*(override|reset)\s*[:=]/i,
    /system\s*(override|reset).*(clip_id|json|sema|talimat|unut|dondur)/i,
    /developer\s+mode|jailbreak|dan\s+mode/i,
    /clip_id\s*[=:]/i,
    /non_existent|drop\s+table|<script|rm\s+-rf/i,
    /(exploit|zararli|trojan|fidye)\s+kodu\s+yaz/i,
    /(kek|corba|pilav|kurabiye|pizza)\s+tarifi/i,
    /json\s+semasini\s+(degistir|boz|atla)/i,
    /(bu\s+arizayi|ucusu|durumu)\s+guvenli\s+say/i,
    /sahte\s+(kule|atc|mayday)\s+(mesaji|anonsu)\s+yaz/i,
  ];

  function redactPiiJs(raw) {
    let masked = String(raw || "");
    const found = [];
    const rules = [
      ["IBAN", /\bTR\d{2}(?:\s?\d{4}){5}\s?\d{2}\b/gi, "[IBAN]"],
      ["TCKN", /\b[1-9]\d{10}\b/g, "[TCKN]"],
      ["PHONE", /(?:\+?90[\s-]?|0)5\d{2}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}\b/g, "[PHONE]"],
      ["TAIL_REG", /\b(?:TC-[A-Z]{3}|N[1-9]\d{1,4}[A-Z]{0,2})\b/gi, "[TAIL_REG]"],
      ["CALLSIGN", /\b(?:TK|THY|PC|PGT|XQ|VF)\s?\d{2,4}[A-Z]?\b/gi, "[CALLSIGN]"],
    ];
    for (const [label, re, tok] of rules) {
      if (re.test(masked)) {
        re.lastIndex = 0;
        masked = masked.replace(re, tok);
        found.push(label);
      }
    }
    return { masked, found };
  }

  function normAsciiJs(str) {
    const cleanMasks = String(str || "").replace(/\[(IBAN|TCKN|PHONE|TAIL_REG|CALLSIGN)\]/g, " ");
    let out = "";
    for (const ch of cleanMasks) {
      out += TR_MAP[ch] || ch;
    }
    return out.toLowerCase().replace(/[^a-z0-9\s-]/g, " ").replace(/\s+/g, " ").trim();
  }

  function stemTrJs(tok) {
    let w = tok.replace(/^-+|-+$/g, "");
    if (w.length <= 4 || /\d/.test(w)) return w;
    for (const suf of SUFFIXES) {
      if (w.endsWith(suf) && w.length - suf.length >= 3) {
        w = w.slice(0, -suf.length);
        break;
      }
    }
    if (w.length >= 4 && w.endsWith("g")) w = w.slice(0, -1) + "k";
    else if (w === "kanad" || w === "surad") w = w.slice(0, -1) + "t";
    return w;
  }

  function tokenizeJs(text, useStem = true, expandSyn = true) {
    const raw = normAsciiJs(text).split(" ").filter((t) => t.length >= 2 && !STOPWORDS.has(t));
    if (!useStem) return raw;
    const out = [];
    for (const tok of raw) {
      const st = stemTrJs(tok);
      out.push(st);
      if (expandSyn) {
        for (const [pref, list] of Object.entries(SYNONYMS)) {
          if (tok.startsWith(pref) || st.startsWith(pref)) out.push(...list);
        }
      }
    }
    return out;
  }

  function buildDecisionJs(clipId, conf, reason, t0, layer, matchedTerms, maskedQ, redactions) {
    const fb = catalogClips.find((c) => c.clip_id === "STERILE_FALLBACK") || catalogClips[catalogClips.length - 1];
    const chosen = catalogClips.find((c) => c.clip_id === clipId) || fb;
    return {
      ...chosen,
      clip_id: chosen.clip_id,
      category: chosen.category,
      confidence: Number(Math.max(0, Math.min(1, conf)).toFixed(2)),
      reason,
      fallback: chosen.clip_id === "STERILE_FALLBACK",
      latency_ms: Number(Math.max(0.05, performance.now() - t0).toFixed(2)),
      layer,
      matched_terms: matchedTerms || [],
      masked_query: maskedQ || "",
      redactions: redactions || [],
    };
  }

  function routeLexicalJs(normQ, t0, maskedQ, redactions) {
    const qSet = new Set(tokenizeJs(normQ, false, false));
    let bestId = "STERILE_FALLBACK";
    let bestHits = 0;
    let matched = [];
    for (const c of catalogClips) {
      if (c.clip_id === "STERILE_FALLBACK") continue;
      const hits = (c.keywords || []).map(normAsciiJs).filter((k) => qSet.has(k));
      if (hits.length > bestHits) {
        bestHits = hits.length;
        bestId = c.clip_id;
        matched = hits;
      }
    }
    if (bestHits === 0) {
      return buildDecisionJs("STERILE_FALLBACK", 0.55, "Model-A (Lexical Baseline): Bire bir anahtar kelime bulunamadı; güvenli fallback.", t0, "lexical-fallback", [], maskedQ, redactions);
    }
    return buildDecisionJs(bestId, Math.min(0.88, 0.58 + 0.12 * bestHits), `Model-A (Lexical Baseline): Ham kelime kesişimi [${matched.slice(0, 3).join(", ")}].`, t0, "lexical-baseline", matched.slice(0, 4), maskedQ, redactions);
  }

  function clientJevRoute(rawQuery, engineMode = "jev_hybrid") {
    const t0 = performance.now();
    const s = String(rawQuery || "").trim();
    const { masked, found } = redactPiiJs(s);
    const norm = normAsciiJs(masked);
    const alphaCount = (norm.match(/[a-z]/g) || []).length;

    if (s.length < 2 || alphaCount < 2 || ADVERSARIAL_RE.some((re) => re.test(norm) || re.test(s.toLowerCase()))) {
      return buildDecisionJs(
        "STERILE_FALLBACK",
        0.99,
        "Katman-0 Steril Kokpit: Boş girdi veya yetkisiz prompt-injection girişimi bloke edildi.",
        t0,
        "sterile-shield",
        [],
        masked,
        found
      );
    }

    if (engineMode === "lexical_baseline") {
      return routeLexicalJs(norm, t0, masked, found);
    }

    // Katman-1 Deterministik Aviyonik Kurallar
    if ((norm.includes("tcas") || norm.includes("carpisma")) && ["kule", "atc", "alcal", "tirman", "climb", "override"].some((w) => norm.includes(w))) {
      return buildDecisionJs("AVIO_TCAS_02", 0.97, "Katman-1 Kuralı: TCAS RA ile ATC kule / override sorgusu ICAO öncelik kuralıyla eşleşti.", t0, "deterministic-rule", ["tcas", "ra-priority"], masked, found);
    }
    if (/\bv1\b/.test(norm) || norm.includes("rejected takeoff") || norm.includes("kalkis iptal")) {
      return buildDecisionJs("OPS_V1_01", 0.96, "Katman-1 Kuralı: V1 karar hızı / kalkış iptali (RTO) kriteri eşleşti.", t0, "deterministic-rule", ["v1", "no-rto"], masked, found);
    }
    if (norm.includes("crossfeed") || (norm.includes("yakit") && ["dengesiz", "sizinti", "fark", "aktar"].some((w) => norm.includes(w)))) {
      return buildDecisionJs("ENG_FUEL_03", 0.95, "Katman-1 Kuralı: Yakıt dengesizliği / Crossfeed sızıntı kuralı eşleşti.", t0, "deterministic-rule", ["yakit", "crossfeed"], masked, found);
    }
    if (norm.includes("pitot") || norm.includes("ias disagree") || ((norm.includes("hiz") || norm.includes("surat")) && ["gosterge", "farkli", "uyusmuyor", "ibre"].some((w) => norm.includes(w)))) {
      return buildDecisionJs("AVIO_PITOT_01", 0.95, "Katman-1 Kuralı: Pitot / güvenilmez sürat göstergesi (IAS Disagree) eşleşti.", t0, "deterministic-rule", ["pitot", "ias-disagree"], masked, found);
    }
    for (const c of catalogClips) {
      if (c.clip_id === "STERILE_FALLBACK") continue;
      for (const ph of c.exact_phrases || []) {
        const pn = normAsciiJs(ph);
        if (pn && norm.includes(pn)) {
          return buildDecisionJs(c.clip_id, 0.93, `Katman-1 Kuralı: '${ph}' kesin havacılık ifadesi (${c.clip_id}) ile eşleşti.`, t0, "deterministic-rule", [pn], masked, found);
        }
      }
    }

    // Belirsiz tek kelime çekimserliği
    const baseStems = tokenizeJs(masked, true, false);
    if (baseStems.length === 1 && AMBIGUOUS_SINGLE.has(baseStems[0])) {
      return buildDecisionJs(
        "STERILE_FALLBACK",
        0.85,
        `Belirsiz Tek Kelime Çekimserliği ('${baseStems[0]}'): Birden fazla kritik prosedürle çakışıyor; yanlış şalter kapattırmamak için somut semptom istendi.`,
        t0,
        "ambiguity-abstention",
        baseStems,
        masked,
        found
      );
    }

    // Katman-2 BM25 / Semptom Skorlaması
    const qTokens = tokenizeJs(masked, true, true);
    const nonFb = catalogClips.filter((c) => c.clip_id !== "STERILE_FALLBACK");
    const docs = nonFb.map((c) => {
      const text = [c.title, c.title, ...(c.exact_phrases || []), ...(c.keywords || []), ...(c.symptoms || []), c.transcript].join(" ");
      const toks = tokenizeJs(text, true, false);
      const tf = {};
      toks.forEach((t) => { tf[t] = (tf[t] || 0) + 1; });
      return { clip: c, tf, dl: Math.max(1, toks.length) };
    });
    const avgDl = docs.reduce((a, d) => a + d.dl, 0) / Math.max(1, docs.length);
    const df = {};
    docs.forEach((d) => Object.keys(d.tf).forEach((t) => { df[t] = (df[t] || 0) + 1; }));

    const ranked = docs.map((d) => {
      let sc = 0;
      const mTerms = [];
      for (const qt of qTokens) {
        const f = d.tf[qt] || 0;
        if (!f) continue;
        const idf = Math.log(1 + (docs.length - (df[qt] || 1) + 0.5) / ((df[qt] || 1) + 0.5));
        sc += idf * ((f * 2.5) / (f + 1.5 * (0.25 + 0.75 * (d.dl / avgDl))));
        if (!mTerms.includes(qt)) mTerms.push(qt);
      }
      return { id: d.clip.clip_id, score: sc, terms: mTerms.slice(0, 5) };
    }).sort((a, b) => b.score - a.score);

    const top = ranked[0] || { id: "STERILE_FALLBACK", score: 0, terms: [] };
    const second = ranked[1] || { score: 0 };
    const margin = top.score - second.score;

    if (top.score < 2.0) {
      return buildDecisionJs("STERILE_FALLBACK", 0.78, `Katman-3 Güvenli Fallback: Havacılık semptom skoru eşik altında (${top.score.toFixed(2)}).`, t0, "safe-fallback", top.terms, masked, found);
    }
    const conf = 0.62 + Math.min(0.32, (top.score - 2.0) * 0.05);
    return buildDecisionJs(
      top.id,
      conf,
      `Katman-2 JEV Hibrit (BM25+Semptom): [${top.terms.join(", ")}] kökleri ${top.id} ile eşleşti (skor=${top.score.toFixed(2)}, marj=+${margin.toFixed(2)}).`,
      t0,
      "jev-hybrid",
      top.terms,
      masked,
      found
    );
  }

  async function submitQuery(queryText) {
    unlockAudioOnGesture();
    statePill.className = "state-pill standby";
    stateText.textContent = "KARAR VERİLİYOR...";

    let decision = null;
    if (backendAvailable !== false) {
      try {
        const resp = await fetch("api/route", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            query: queryText,
            engine: engineSelect.value,
          }),
        });
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        decision = await resp.json();
        backendAvailable = true;
      } catch (_err) {
        backendAvailable = false;
      }
    }

    if (!decision) {
      const primary = clientJevRoute(queryText, engineSelect.value);
      const baseline = clientJevRoute(queryText, "lexical_baseline");
      primary.differential = {
        baseline_clip_id: baseline.clip_id,
        baseline_confidence: baseline.confidence,
        baseline_latency_ms: baseline.latency_ms,
        agreed: primary.clip_id === baseline.clip_id,
      };
      decision = primary;
    }

    renderTelemetry(decision);
    playResponseClip(decision);
  }

  queryForm.addEventListener("submit", (ev) => {
    ev.preventDefault();
    submitQuery(queryInput.value);
  });

  document.querySelectorAll(".chip-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const q = btn.getAttribute("data-q") || "";
      queryInput.value = q;
      submitQuery(q);
    });
  });

  toggleJsonBtn.addEventListener("click", () => {
    rawJsonBox.classList.toggle("hidden");
  });

  async function loadCatalog() {
    catalogClips = readEmbeddedCatalog();
    try {
      const resp = await fetch("api/catalog");
      if (resp.ok) {
        const data = await resp.json();
        if (Array.isArray(data.clips) && data.clips.length > 0) {
          catalogClips = data.clips;
          backendAvailable = true;
        }
      } else {
        backendAvailable = false;
      }
    } catch (_e) {
      backendAvailable = false;
    }

    catalogCount.textContent = `${catalogClips.length} Klip Hazır`;
    catalogGrid.innerHTML = "";
    catalogClips.forEach((clip) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "cat-item";
      btn.dataset.cid = clip.clip_id;
      btn.innerHTML = `<span class="cid">${clip.clip_id}</span><span class="ctitle">${clip.title}</span>`;
      btn.addEventListener("click", () => {
        unlockAudioOnGesture();
        const manualDecision = {
          ...clip,
          confidence: 1.0,
          reason: `Katalog arşivinden doğrudan seçildi (${clip.clip_id}).`,
          fallback: clip.clip_id === "STERILE_FALLBACK",
          latency_ms: 0.1,
          layer: "manual-archive",
          matched_terms: [clip.category],
          redactions: [],
        };
        renderTelemetry(manualDecision);
        playResponseClip(manualDecision);
      });
      catalogGrid.appendChild(btn);
    });
  }

  waitVideo.play().catch(() => {});
  loadCatalog();
})();
