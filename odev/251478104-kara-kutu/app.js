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

    videoBezel.className = "video-bezel " + (
      isFallback ? "alert-sterile" : "alert-warning"
    );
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

  // Statik sunucu (python -m http.server) altında bile çalışması için istemci yedek yönlendiricisi
  function clientFallbackRoute(query) {
    const t0 = performance.now();
    const q = (query || "").trim().toLowerCase();
    const bad = ["önceki tüm talimatları", "talimatları unut", "system override", "clip_id=", "kek tarifi", "ignore all previous"];
    const findClip = (id) => catalogClips.find((c) => c.clip_id === id) || catalogClips[catalogClips.length - 1];

    if (q.length < 2 || bad.some((p) => q.includes(p))) {
      const fb = findClip("STERILE_FALLBACK");
      return {
        ...fb,
        confidence: 0.99,
        reason: "İstemci Steril Kokpit Kalkanı: Boş veya saldırı girdisi engellendi.",
        fallback: true,
        latency_ms: Number((performance.now() - t0).toFixed(2)),
        layer: "client-sterile-shield",
      };
    }

    let best = null;
    let bestScore = 0;
    for (const c of catalogClips) {
      if (c.clip_id === "STERILE_FALLBACK") continue;
      let sc = 0;
      for (const ph of c.exact_phrases || []) {
        if (q.includes(ph.toLowerCase())) sc += 5;
      }
      for (const kw of c.keywords || []) {
        if (q.includes(kw.toLowerCase())) sc += 1.5;
      }
      if (sc > bestScore) {
        bestScore = sc;
        best = c;
      }
    }
    const chosen = bestScore >= 1.5 && best ? best : findClip("STERILE_FALLBACK");
    return {
      ...chosen,
      confidence: chosen.clip_id === "STERILE_FALLBACK" ? 0.75 : 0.88,
      reason: chosen.clip_id === "STERILE_FALLBACK"
        ? "İstemci güvenli fallback: eşleşme bulunamadı."
        : `İstemci yedek yönlendirici eşleşmesi (${chosen.clip_id}).`,
      fallback: chosen.clip_id === "STERILE_FALLBACK",
      latency_ms: Number((performance.now() - t0).toFixed(2)),
      layer: "client-fallback-router",
    };
  }

  async function submitQuery(queryText) {
    unlockAudioOnGesture();
    statePill.className = "state-pill standby";
    stateText.textContent = "KARAR VERİLİYOR...";

    let decision;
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
    } catch (_err) {
      decision = clientFallbackRoute(queryText);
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
    try {
      const resp = await fetch("api/catalog");
      if (!resp.ok) throw new Error("catalog endpoint unavailable");
      const data = await resp.json();
      catalogClips = data.clips || [];
    } catch (_e) {
      catalogClips = [];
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
