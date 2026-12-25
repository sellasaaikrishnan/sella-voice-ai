(() => {
  "use strict";

  const MAX_CHARS = 5000;
  const PLAYBACK_RATES = [0.75, 1.0, 1.25, 1.5, 1.75];

  const SAMPLE_SCRIPTS = {
    bilingual: {
      lang: "mix",
      text: "வணக்கம் நண்பர்களே! Welcome to Sella Voice AI. இந்த புதிய Bold Bilingual feature மூலம் Tamil மற்றும் English words கலந்த passage-ஐ ஒரே குரலில் crystal clear audio-ஆகப் பதிவிறக்கலாம்!",
    },
    "ta-welcome": {
      lang: "ta",
      text: "வணக்கம்! செல்லா வாய்ஸ் ஏஐ-க்கு உங்களை அன்புடன் வரவேற்கிறோம். உங்கள் தமிழ் மற்றும் ஆங்கில உரையை சில நொடிகளில் இயற்கையான ஆடியோவாக மாற்றி எளிதாகப் பதிவிறக்கம் செய்யலாம்.",
    },
    "ta-kural": {
      lang: "ta",
      text: "அகர முதல எழுத்தெல்லாம் ஆதி பகவன் முதற்றே உலகு. கற்க கசடறக் கற்பவை கற்றபின் நிற்க அதற்குத் தக. இந்த அழகிய திருக்குறளை செல்லா வாய்ஸ் ஏஐ மூலம் தெளிவாகக் கேட்கலாம்.",
    },
    "en-intro": {
      lang: "en",
      text: "Welcome to Sella Voice AI! Turn any Tamil, English, or mixed script into bold, natural-sounding speech in seconds. Adjust speed, pitch, and volume, then download your audio as MP3 or WAV.",
    },
  };

  // DOM References
  const el = {
    themeToggle: document.getElementById("themeToggle"),
    statusBadge: document.getElementById("statusBadge"),
    statusText: document.getElementById("statusText"),
    scriptInput: document.getElementById("scriptInput"),
    detectedBadge: document.getElementById("detectedBadge"),
    langButtons: document.querySelectorAll(".seg-btn"),
    sampleButtons: document.querySelectorAll(".chip-btn"),
    txtUpload: document.getElementById("txtUpload"),
    pasteBtn: document.getElementById("pasteBtn"),
    clearBtn: document.getElementById("clearBtn"),
    charCount: document.getElementById("charCount"),
    wordCount: document.getElementById("wordCount"),
    estDuration: document.getElementById("estDuration"),
    filenameInput: document.getElementById("filenameInput"),
    autoMixToggle: document.getElementById("autoMixToggle"),
    voiceCountBadge: document.getElementById("voiceCountBadge"),
    filterButtons: document.querySelectorAll(".filter-btn"),
    voiceList: document.getElementById("voiceList"),
    rateSlider: document.getElementById("rateSlider"),
    pitchSlider: document.getElementById("pitchSlider"),
    volumeSlider: document.getElementById("volumeSlider"),
    rateValue: document.getElementById("rateValue"),
    pitchValue: document.getElementById("pitchValue"),
    volumeValue: document.getElementById("volumeValue"),
    resetTuningBtn: document.getElementById("resetTuningBtn"),
    generateBtn: document.getElementById("generateBtn"),
    generateBtnText: document.getElementById("generateBtnText"),
    outputSection: document.getElementById("outputSection"),
    outputTitle: document.getElementById("outputTitle"),
    outVoiceBadge: document.getElementById("outVoiceBadge"),
    outSizeBadge: document.getElementById("outSizeBadge"),
    outEngineBadge: document.getElementById("outEngineBadge"),
    warningBanner: document.getElementById("warningBanner"),
    downloadMp3Btn: document.getElementById("downloadMp3Btn"),
    downloadWavBtn: document.getElementById("downloadWavBtn"),
    playPauseBtn: document.getElementById("playPauseBtn"),
    waveformCanvas: document.getElementById("waveformCanvas"),
    progressTrack: document.getElementById("progressTrack"),
    progressFill: document.getElementById("progressFill"),
    progressThumb: document.getElementById("progressThumb"),
    currentTime: document.getElementById("currentTime"),
    totalTime: document.getElementById("totalTime"),
    playbackRateBtn: document.getElementById("playbackRateBtn"),
    audioPlayer: document.getElementById("audioPlayer"),
    historySection: document.getElementById("historySection"),
    historyCount: document.getElementById("historyCount"),
    historyList: document.getElementById("historyList"),
    clearHistoryBtn: document.getElementById("clearHistoryBtn"),
    toastContainer: document.getElementById("toastContainer"),
  };

  // App State
  const state = {
    voices: [],
    selectedLang: "auto",
    detectedLang: "mix",
    voiceFilter: "all",
    selectedVoiceId: "bilingual-vikram",
    currentClip: null,
    playbackRateIdx: 1,
    history: [],
    isGenerating: false,
    previewAudio: null,
    previewingId: null,
    waveformPeaks: [],
    rafId: null,
  };

  // Helpers
  function showToast(message, type = "info") {
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.textContent = message;
    el.toastContainer.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transform = "translateY(8px)";
      toast.style.transition = "all 0.2s";
      setTimeout(() => toast.remove(), 220);
    }, 3200);
  }

  function formatBytes(bytes) {
    if (!bytes) return "0 KB";
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }

  function formatTime(sec) {
    if (!Number.isFinite(sec) || sec < 0) return "0:00";
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${m}:${String(s).padStart(2, "0")}`;
  }

  function detectLanguage(text) {
    const taMatches = text.match(/[\u0B80-\u0BFF]/g);
    const enMatches = text.match(/[A-Za-z]/g);
    const ta = taMatches ? taMatches.length : 0;
    const en = enMatches ? enMatches.length : 0;
    if (ta === 0 && en === 0) return null;
    if (ta > 0 && en > 0) return "mix";
    if (ta > 0) return "ta";
    return "en";
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  // Theme
  function initTheme() {
    const saved = localStorage.getItem("sella_theme");
    const theme = saved === "light" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", theme);
  }

  function toggleTheme() {
    const current = document.documentElement.getAttribute("data-theme");
    const next = current === "light" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("sella_theme", next);
    drawWaveform();
  }

  // Fetch Voices from Backend
  async function loadVoices() {
    try {
      const res = await fetch("/api/voices");
      if (!res.ok) throw new Error("Failed to load voices");
      const data = await res.json();
      state.voices = data.voices || [];
      el.statusBadge.classList.remove("offline");
      el.statusText.textContent = `${state.voices.length} Voices Ready`;

      if (state.voices.length > 0 && !state.voices.some((v) => v.id === state.selectedVoiceId)) {
        state.selectedVoiceId = state.voices[0].id;
      }
      renderVoices();
    } catch (err) {
      el.statusBadge.classList.add("offline");
      el.statusText.textContent = "Server Offline";
      el.voiceList.innerHTML = `<div class="voice-skeleton">Could not connect to Sella Voice AI backend. Make sure server.py is running.</div>`;
    }
  }

  function getFilteredVoices() {
    const langFilter = state.selectedLang;
    return state.voices.filter((v) => {
      let matchLang = true;
      if (langFilter === "mix") {
        matchLang = v.language === "mix" || v.region === "Multilingual";
      } else if (langFilter === "ta") {
        matchLang = v.language === "ta" || v.language === "mix";
      } else if (langFilter === "en") {
        matchLang = v.language === "en" || v.language === "mix";
      }

      let matchVoice = true;
      if (state.voiceFilter === "bold-male") {
        matchVoice = Boolean(v.bold) && v.gender === "Male";
      } else if (state.voiceFilter === "Male" || state.voiceFilter === "Female") {
        matchVoice = v.gender === state.voiceFilter;
      }

      return matchLang && matchVoice;
    });
  }

  function ensureVoiceMatchesLanguage(lang) {
    if (!lang || state.voices.length === 0) return;
    const current = state.voices.find((v) => v.id === state.selectedVoiceId);
    if (lang === "mix") {
      if (!current || current.language !== "mix") {
        const mixVoice = state.voices.find((v) => v.language === "mix");
        if (mixVoice) state.selectedVoiceId = mixVoice.id;
      }
      return;
    }
    if (!current || (current.language !== lang && current.language !== "mix")) {
      const candidate =
        state.voices.find((v) => v.language === lang && v.bold) ||
        state.voices.find((v) => v.language === lang);
      if (candidate) state.selectedVoiceId = candidate.id;
    }
  }

  function renderVoices() {
    const filtered = getFilteredVoices();
    el.voiceCountBadge.textContent = `${filtered.length} voice${filtered.length === 1 ? "" : "s"}`;

    if (filtered.length === 0) {
      el.voiceList.innerHTML = `<div class="voice-skeleton">No voices match this filter. Try switching to "All".</div>`;
      return;
    }

    // Prioritize Anand cloned voice and bilingual mixed profiles
    const sorted = [...filtered].sort((a, b) => {
      if (a.cloned !== b.cloned) return a.cloned ? -1 : 1;
      const target = state.selectedLang === "auto" ? state.detectedLang : state.selectedLang;
      const score = (v) => {
        if (target === "mix") return v.language === "mix" ? 0 : v.region === "Multilingual" ? 1 : 2;
        if (v.language === target) return 0;
        if (v.language === "mix") return 1;
        return 2;
      };
      return score(a) - score(b);
    });

    el.voiceList.innerHTML = "";
    sorted.forEach((voice) => {
      const item = document.createElement("div");
      item.className = `voice-item${voice.id === state.selectedVoiceId ? " selected" : ""}`;
      item.setAttribute("role", "option");
      item.setAttribute("aria-selected", voice.id === state.selectedVoiceId ? "true" : "false");

      const initials = voice.name.slice(0, 2).toUpperCase();
      const langBadge =
        voice.language === "mix" ? "MIX" : voice.language === "ta" ? "தமிழ்" : "EN";
      const boldBadge = voice.bold ? `<span class="bold-tag">BOLD</span>` : "";
      const cloneBadge = voice.cloned
        ? voice.clone_ready
          ? `<span class="clone-tag live">CLONE LIVE</span>`
          : `<span class="clone-tag setup">SETUP</span>`
        : "";
      const isPreviewing = state.previewingId === voice.id;

      item.innerHTML = `
        <div class="voice-avatar ${voice.language}">${initials}</div>
        <div class="voice-info">
          <div class="voice-name-row">
            <span class="voice-name">${escapeHtml(voice.name)}</span>
            <span class="lang-tag ${voice.language}">${langBadge}</span>
            ${cloneBadge || boldBadge}
          </div>
          <div class="voice-sub">${escapeHtml(voice.region)} &bull; ${escapeHtml(voice.gender)} &bull; ${escapeHtml(voice.style || "Neural HD")}</div>
        </div>
        <button type="button" class="preview-btn${isPreviewing ? " loading" : ""}" title="Preview ${escapeHtml(voice.name)}" aria-label="Preview ${escapeHtml(voice.name)}">
          <svg viewBox="0 0 24 24" width="13" height="13" fill="currentColor">
            <polygon points="6 4 20 12 6 20 6 4"></polygon>
          </svg>
        </button>
      `;

      item.addEventListener("click", (e) => {
        if (e.target.closest(".preview-btn")) return;
        state.selectedVoiceId = voice.id;
        renderVoices();
      });

      const previewBtn = item.querySelector(".preview-btn");
      previewBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        previewVoice(voice);
      });

      el.voiceList.appendChild(item);
    });
  }

  // Quick Voice Preview
  async function previewVoice(voice) {
    if (state.previewAudio) {
      state.previewAudio.pause();
      state.previewAudio = null;
    }
    if (state.previewingId === voice.id) {
      state.previewingId = null;
      renderVoices();
      return;
    }

    state.previewingId = voice.id;
    renderVoices();

    try {
      const sampleText =
        voice.sample ||
        (voice.language === "ta"
          ? "வணக்கம்! செல்லா வாய்ஸ் ஏஐ மூலம் உரையை ஆடியோவாக மாற்றுங்கள்."
          : "Hello! Welcome to Sella Voice AI.");

      const res = await fetch("/api/synthesize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: sampleText,
          voice: voice.id,
          rate: 0,
          pitch: 0,
          volume: 0,
          language: voice.language,
          auto_mix: true,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        if (voice.cloned && !voice.clone_ready) {
          showToast("Anand needs ElevenLabs keys or IndicF5 URL — see ANAND_VOICE_SETUP.md", "info");
        } else {
          showToast(data.detail || "Could not preview this voice right now.", "error");
        }
        state.previewingId = null;
        renderVoices();
        return;
      }

      const audio = new Audio(data.audio_url);
      state.previewAudio = audio;
      audio.onended = () => {
        state.previewingId = null;
        state.previewAudio = null;
        renderVoices();
      };
      audio.onerror = () => {
        state.previewingId = null;
        state.previewAudio = null;
        renderVoices();
      };
      await audio.play();
    } catch (err) {
      state.previewingId = null;
      renderVoices();
      showToast("Could not preview this voice right now.", "error");
    }
  }

  // Text Stats & Language Auto-Detect
  function updateTextStats() {
    const text = el.scriptInput.value;
    const len = text.length;
    const trimmed = text.trim();
    const words = trimmed ? trimmed.split(/\s+/).length : 0;

    el.charCount.textContent = `${len.toLocaleString()} / ${MAX_CHARS.toLocaleString()}`;
    el.charCount.classList.toggle("near-limit", len >= MAX_CHARS * 0.9);
    el.wordCount.textContent = `${words} word${words === 1 ? "" : "s"}`;

    const rateMultiplier = 1 + Number(el.rateSlider.value) / 100;
    const estSeconds = words > 0 ? Math.max(1, Math.round((words / 2.2) / rateMultiplier)) : 0;
    el.estDuration.textContent = `~${estSeconds}s`;

    const detected = detectLanguage(trimmed);
    if (state.selectedLang === "auto") {
      if (detected === "mix") {
        el.detectedBadge.textContent = "Detected: தமிழ் + EN";
        el.detectedBadge.className = "detect-badge is-mix";
        if (state.detectedLang !== "mix") {
          state.detectedLang = "mix";
          ensureVoiceMatchesLanguage("mix");
          renderVoices();
        }
      } else if (detected === "ta") {
        el.detectedBadge.textContent = "Detected: தமிழ்";
        el.detectedBadge.className = "detect-badge is-ta";
        if (state.detectedLang !== "ta") {
          state.detectedLang = "ta";
          ensureVoiceMatchesLanguage("ta");
          renderVoices();
        }
      } else if (detected === "en") {
        el.detectedBadge.textContent = "Detected: English";
        el.detectedBadge.className = "detect-badge is-en";
        if (state.detectedLang !== "en") {
          state.detectedLang = "en";
          ensureVoiceMatchesLanguage("en");
          renderVoices();
        }
      } else {
        el.detectedBadge.textContent = "Auto Ready";
        el.detectedBadge.className = "detect-badge";
      }
    } else if (state.selectedLang === "mix") {
      el.detectedBadge.textContent = "Mode: தமிழ் + EN";
      el.detectedBadge.className = "detect-badge is-mix";
    } else if (state.selectedLang === "ta") {
      el.detectedBadge.textContent = "Mode: தமிழ்";
      el.detectedBadge.className = "detect-badge is-ta";
    } else {
      el.detectedBadge.textContent = "Mode: English";
      el.detectedBadge.className = "detect-badge is-en";
    }
  }

  // Sliders Display
  function updateSlidersUI() {
    const rate = Number(el.rateSlider.value);
    const pitch = Number(el.pitchSlider.value);
    const volume = Number(el.volumeSlider.value);

    el.rateValue.textContent = `${(1 + rate / 100).toFixed(2)}×`;
    el.pitchValue.textContent = `${pitch >= 0 ? "+" : ""}${pitch} Hz`;
    el.volumeValue.textContent = `${100 + volume}%`;
    updateTextStats();
  }

  // Generate Audio
  async function generateAudio() {
    if (state.isGenerating) return;
    const text = el.scriptInput.value.trim();
    if (!text) {
      showToast("Please enter some Tamil or English text first.", "error");
      el.scriptInput.focus();
      return;
    }

    if (state.previewAudio) {
      state.previewAudio.pause();
      state.previewAudio = null;
      state.previewingId = null;
      renderVoices();
    }

    state.isGenerating = true;
    el.generateBtn.disabled = true;
    const icon = el.generateBtn.querySelector(".btn-icon");
    if (icon) icon.style.display = "none";
    const spinner = document.createElement("span");
    spinner.className = "spinner";
    el.generateBtn.querySelector(".btn-content").prepend(spinner);
    el.generateBtnText.textContent = "Generating audio...";

    try {
      const payload = {
        text,
        voice: state.selectedVoiceId,
        rate: Number(el.rateSlider.value),
        pitch: Number(el.pitchSlider.value),
        volume: Number(el.volumeSlider.value),
        filename: el.filenameInput.value.trim() || null,
        language: state.selectedLang,
        auto_mix: el.autoMixToggle.checked,
      };

      const res = await fetch("/api/synthesize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Synthesis failed");
      }

      const clip = {
        ...data,
        textSnippet: text.length > 95 ? `${text.slice(0, 95)}…` : text,
      };

      state.history.unshift(clip);
      if (state.history.length > 20) state.history.pop();
      renderHistory();

      await loadClipIntoPlayer(clip, true);
      showToast(`Audio ready: ${clip.filename}`, "success");
    } catch (err) {
      showToast(err.message || "Failed to generate audio.", "error");
    } finally {
      state.isGenerating = false;
      el.generateBtn.disabled = false;
      spinner.remove();
      if (icon) icon.style.display = "";
      el.generateBtnText.textContent = "Generate Voice Audio";
    }
  }

  // Load clip into custom player & compute real waveform peaks
  async function loadClipIntoPlayer(clip, autoPlay = false) {
    state.currentClip = clip;
    el.outputSection.classList.remove("hidden");
    el.outputTitle.textContent = clip.filename;

    const langLabel =
      clip.effective_language === "mix"
        ? "தமிழ் + EN"
        : clip.effective_language === "ta"
        ? "தமிழ்"
        : "English";
    el.outVoiceBadge.textContent = `${clip.voice.name} • ${langLabel}`;
    el.outSizeBadge.textContent = formatBytes(clip.size_bytes);
    el.outEngineBadge.textContent = clip.engine.includes("Anand Clone")
      ? clip.engine.includes("ElevenLabs")
        ? "Anand Clone • HD"
        : "Anand Clone • GPU"
      : clip.engine.includes("Mix")
      ? `Mix HD (${clip.segments_count} parts)`
      : clip.engine.includes("Neural")
      ? "Neural HD"
      : "Standard";

    const dlText = clip.format === "wav" ? "Download WAV" : "Download MP3";
    el.downloadMp3Btn.lastChild.textContent = ` ${dlText}`;

    if (clip.warning) {
      el.warningBanner.textContent = clip.warning;
      el.warningBanner.classList.remove("hidden");
    } else {
      el.warningBanner.classList.add("hidden");
    }

    el.audioPlayer.src = clip.audio_url;
    el.audioPlayer.playbackRate = PLAYBACK_RATES[state.playbackRateIdx];
    el.progressFill.style.width = "0%";
    el.progressThumb.style.left = "0%";
    el.currentTime.textContent = "0:00";

    state.waveformPeaks = [];
    drawWaveform();
    computeWaveformPeaks(clip.audio_url);

    el.outputSection.scrollIntoView({ behavior: "smooth", block: "nearest" });

    if (autoPlay) {
      try {
        await el.audioPlayer.play();
      } catch {
        // Autoplay might be restricted; user can click play
      }
    }
  }

  async function computeWaveformPeaks(url) {
    try {
      const res = await fetch(url);
      const arrBuf = await res.arrayBuffer();
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      const ctx = new AudioCtx();
      const decoded = await ctx.decodeAudioData(arrBuf);
      const channel = decoded.getChannelData(0);
      const barCount = 96;
      const blockSize = Math.floor(channel.length / barCount);
      const peaks = [];
      let max = 0.001;

      for (let i = 0; i < barCount; i++) {
        let sum = 0;
        const start = i * blockSize;
        for (let j = 0; j < blockSize; j++) {
          const val = Math.abs(channel[start + j] || 0);
          if (val > sum) sum = val;
        }
        peaks.push(sum);
        if (sum > max) max = sum;
      }

      state.waveformPeaks = peaks.map((p) => Math.max(0.08, p / max));
      await ctx.close();
      drawWaveform();
    } catch {
      state.waveformPeaks = Array.from({ length: 96 }, (_, i) => {
        const wave = Math.abs(Math.sin(i * 0.24) * 0.55 + Math.cos(i * 0.61) * 0.3);
        return Math.max(0.1, Math.min(1, wave + 0.12));
      });
      drawWaveform();
    }
  }

  function drawWaveform() {
    const canvas = el.waveformCanvas;
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) return;

    canvas.width = Math.round(rect.width * dpr);
    canvas.height = Math.round(rect.height * dpr);
    const ctx = canvas.getContext("2d");
    ctx.scale(dpr, dpr);

    const w = rect.width;
    const h = rect.height;
    ctx.clearRect(0, 0, w, h);

    const peaks =
      state.waveformPeaks.length > 0
        ? state.waveformPeaks
        : Array.from({ length: 72 }, () => 0.22);

    const duration = el.audioPlayer.duration || 0;
    const progress = duration > 0 ? el.audioPlayer.currentTime / duration : 0;

    const barGap = 3;
    const barWidth = Math.max(2, (w - barGap * (peaks.length - 1)) / peaks.length);
    const midY = h / 2;
    const isLight = document.documentElement.getAttribute("data-theme") === "light";

    const playedGrad = ctx.createLinearGradient(0, 0, w, 0);
    playedGrad.addColorStop(0, "#f59e0b");
    playedGrad.addColorStop(0.55, "#f97316");
    playedGrad.addColorStop(1, "#06b6d4");

    const unplayedColor = isLight ? "rgba(15, 23, 42, 0.16)" : "rgba(148, 163, 184, 0.28)";

    peaks.forEach((amp, i) => {
      const x = i * (barWidth + barGap);
      const barH = Math.max(4, amp * (h - 8));
      const ratio = i / peaks.length;

      ctx.fillStyle = ratio <= progress ? playedGrad : unplayedColor;
      ctx.beginPath();
      ctx.roundRect(x, midY - barH / 2, barWidth, barH, barWidth / 2);
      ctx.fill();
    });
  }

  function startProgressLoop() {
    if (state.rafId) cancelAnimationFrame(state.rafId);
    const tick = () => {
      const dur = el.audioPlayer.duration || 0;
      const cur = el.audioPlayer.currentTime || 0;
      const pct = dur > 0 ? Math.min(100, (cur / dur) * 100) : 0;
      el.progressFill.style.width = `${pct}%`;
      el.progressThumb.style.left = `${pct}%`;
      el.progressTrack.setAttribute("aria-valuenow", String(Math.round(pct)));
      el.currentTime.textContent = formatTime(cur);
      drawWaveform();
      if (!el.audioPlayer.paused && !el.audioPlayer.ended) {
        state.rafId = requestAnimationFrame(tick);
      }
    };
    state.rafId = requestAnimationFrame(tick);
  }

  function seekToRatio(ratio) {
    const dur = el.audioPlayer.duration || 0;
    if (dur <= 0) return;
    const clamped = Math.max(0, Math.min(1, ratio));
    el.audioPlayer.currentTime = clamped * dur;
    el.progressFill.style.width = `${clamped * 100}%`;
    el.progressThumb.style.left = `${clamped * 100}%`;
    el.currentTime.textContent = formatTime(el.audioPlayer.currentTime);
    drawWaveform();
  }

  // Downloads (MP3 direct + WAV client-side PCM export)
  function triggerMp3Download(clip) {
    if (!clip) return;
    const encodedName = encodeURIComponent(clip.filename);
    const url = `/api/audio/${clip.id}?download=1&name=${encodedName}`;
    const a = document.createElement("a");
    a.href = url;
    a.download = clip.filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    showToast(`Downloading ${clip.filename}`, "success");
  }

  async function triggerWavDownload(clip) {
    if (!clip) return;
    el.downloadWavBtn.disabled = true;
    const orig = el.downloadWavBtn.innerHTML;
    el.downloadWavBtn.textContent = "Converting…";

    try {
      const res = await fetch(clip.audio_url);
      if (!res.ok) throw new Error("Could not fetch audio for WAV export.");
      const arrBuf = await res.arrayBuffer();
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      const ctx = new AudioCtx();
      const decoded = await ctx.decodeAudioData(arrBuf);
      const wavBlob = audioBufferToWav(decoded);
      await ctx.close();

      const wavName = clip.filename.replace(/\.mp3$/i, "") + ".wav";
      const blobUrl = URL.createObjectURL(wavBlob);
      const a = document.createElement("a");
      a.href = blobUrl;
      a.download = wavName;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(blobUrl), 2500);
      showToast(`Downloaded ${wavName}`, "success");
    } catch (err) {
      showToast("WAV conversion failed in this browser. Please download MP3.", "error");
    } finally {
      el.downloadWavBtn.disabled = false;
      el.downloadWavBtn.innerHTML = orig;
    }
  }

  function audioBufferToWav(buffer) {
    const numChannels = buffer.numberOfChannels;
    const sampleRate = buffer.sampleRate;
    const numFrames = buffer.length;
    const bytesPerSample = 2;
    const blockAlign = numChannels * bytesPerSample;
    const dataSize = numFrames * blockAlign;
    const ab = new ArrayBuffer(44 + dataSize);
    const view = new DataView(ab);

    const writeString = (offset, str) => {
      for (let i = 0; i < str.length; i++) {
        view.setUint8(offset + i, str.charCodeAt(i));
      }
    };

    writeString(0, "RIFF");
    view.setUint32(4, 36 + dataSize, true);
    writeString(8, "WAVE");
    writeString(12, "fmt ");
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, numChannels, true);
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, sampleRate * blockAlign, true);
    view.setUint16(32, blockAlign, true);
    view.setUint16(34, 16, true);
    writeString(36, "data");
    view.setUint32(40, dataSize, true);

    const channels = [];
    for (let c = 0; c < numChannels; c++) {
      channels.push(buffer.getChannelData(c));
    }

    let offset = 44;
    for (let i = 0; i < numFrames; i++) {
      for (let c = 0; c < numChannels; c++) {
        const s = Math.max(-1, Math.min(1, channels[c][i]));
        view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7fff, true);
        offset += 2;
      }
    }

    return new Blob([ab], { type: "audio/wav" });
  }

  // History
  function renderHistory() {
    if (state.history.length === 0) {
      el.historySection.classList.add("hidden");
      return;
    }

    el.historySection.classList.remove("hidden");
    el.historyCount.textContent = `${state.history.length} clip${state.history.length === 1 ? "" : "s"}`;
    el.historyList.innerHTML = "";

    state.history.forEach((clip) => {
      const row = document.createElement("div");
      row.className = "history-item";
      const langLabel =
        clip.effective_language === "mix"
          ? "தமிழ்+EN"
          : clip.effective_language === "ta"
          ? "தமிழ்"
          : "English";

      row.innerHTML = `
        <div class="history-main">
          <div class="history-text">${escapeHtml(clip.textSnippet)}</div>
          <div class="history-meta">
            <span><strong>${escapeHtml(clip.voice.name)}</strong> (${langLabel})</span>
            <span>&bull;</span>
            <span class="mono">${formatBytes(clip.size_bytes)}</span>
            <span>&bull;</span>
            <span class="mono">${escapeHtml(clip.filename)}</span>
          </div>
        </div>
        <div class="history-actions">
          <button type="button" class="mini-btn play-hist" title="Load & play">Play</button>
          <button type="button" class="mini-btn dl-hist" title="Download MP3">MP3</button>
          <button type="button" class="mini-btn del del-hist" title="Delete">&times;</button>
        </div>
      `;

      row.querySelector(".play-hist").addEventListener("click", () => loadClipIntoPlayer(clip, true));
      row.querySelector(".dl-hist").addEventListener("click", () => triggerMp3Download(clip));
      row.querySelector(".del-hist").addEventListener("click", async () => {
        state.history = state.history.filter((h) => h.id !== clip.id);
        fetch(`/api/audio/${clip.id}`, { method: "DELETE" }).catch(() => {});
        renderHistory();
      });

      el.historyList.appendChild(row);
    });
  }

  // Event Bindings
  function bindEvents() {
    el.themeToggle.addEventListener("click", toggleTheme);

    el.scriptInput.addEventListener("input", updateTextStats);
    el.scriptInput.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
        e.preventDefault();
        generateAudio();
      }
    });

    el.langButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        el.langButtons.forEach((b) => {
          b.classList.remove("active");
          b.setAttribute("aria-selected", "false");
        });
        btn.classList.add("active");
        btn.setAttribute("aria-selected", "true");
        state.selectedLang = btn.dataset.lang;
        if (state.selectedLang !== "auto") {
          ensureVoiceMatchesLanguage(state.selectedLang);
        }
        updateTextStats();
        renderVoices();
      });
    });

    el.sampleButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const sample = SAMPLE_SCRIPTS[btn.dataset.sample];
        if (!sample) return;
        el.scriptInput.value = sample.text;
        const targetLangBtn = Array.from(el.langButtons).find((b) => b.dataset.lang === sample.lang);
        if (targetLangBtn) targetLangBtn.click();
        updateTextStats();
        el.scriptInput.focus();
      });
    });

    el.txtUpload.addEventListener("change", (e) => {
      const file = e.target.files?.[0];
      if (!file) return;
      if (file.size > 200 * 1024) {
        showToast("Please upload a .txt file smaller than 200 KB.", "error");
        return;
      }
      const reader = new FileReader();
      reader.onload = () => {
        const content = String(reader.result || "").slice(0, MAX_CHARS);
        el.scriptInput.value = content;
        const baseName = file.name.replace(/\.txt$/i, "");
        if (!el.filenameInput.value.trim()) el.filenameInput.value = baseName;
        updateTextStats();
        showToast(`Loaded "${file.name}"`, "success");
      };
      reader.readAsText(file, "UTF-8");
      el.txtUpload.value = "";
    });

    el.pasteBtn.addEventListener("click", async () => {
      try {
        const text = await navigator.clipboard.readText();
        if (text) {
          el.scriptInput.value = text.slice(0, MAX_CHARS);
          updateTextStats();
          showToast("Text pasted from clipboard.", "info");
        }
      } catch {
        showToast("Clipboard access blocked. Please use Ctrl+V.", "error");
      }
    });

    el.clearBtn.addEventListener("click", () => {
      el.scriptInput.value = "";
      updateTextStats();
      el.scriptInput.focus();
    });

    el.filterButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        el.filterButtons.forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        state.voiceFilter = btn.dataset.filter;
        renderVoices();
      });
    });

    [el.rateSlider, el.pitchSlider, el.volumeSlider].forEach((slider) => {
      slider.addEventListener("input", updateSlidersUI);
    });

    el.resetTuningBtn.addEventListener("click", () => {
      el.rateSlider.value = "0";
      el.pitchSlider.value = "0";
      el.volumeSlider.value = "0";
      updateSlidersUI();
      showToast("Voice tuning reset to defaults.", "info");
    });

    el.generateBtn.addEventListener("click", generateAudio);
    el.downloadMp3Btn.addEventListener("click", () => triggerMp3Download(state.currentClip));
    el.downloadWavBtn.addEventListener("click", () => triggerWavDownload(state.currentClip));

    el.playPauseBtn.addEventListener("click", () => {
      if (!el.audioPlayer.src) return;
      if (el.audioPlayer.paused) {
        el.audioPlayer.play().catch(() => {});
      } else {
        el.audioPlayer.pause();
      }
    });

    el.audioPlayer.addEventListener("play", () => {
      el.playPauseBtn.classList.add("playing");
      startProgressLoop();
    });
    el.audioPlayer.addEventListener("pause", () => {
      el.playPauseBtn.classList.remove("playing");
      if (state.rafId) cancelAnimationFrame(state.rafId);
      drawWaveform();
    });
    el.audioPlayer.addEventListener("ended", () => {
      el.playPauseBtn.classList.remove("playing");
      el.progressFill.style.width = "100%";
      el.progressThumb.style.left = "100%";
      if (state.rafId) cancelAnimationFrame(state.rafId);
      drawWaveform();
    });
    el.audioPlayer.addEventListener("loadedmetadata", () => {
      el.totalTime.textContent = formatTime(el.audioPlayer.duration);
      drawWaveform();
    });

    const handleSeek = (clientX, target) => {
      const rect = target.getBoundingClientRect();
      seekToRatio((clientX - rect.left) / rect.width);
    };

    el.waveformCanvas.addEventListener("click", (e) => handleSeek(e.clientX, el.waveformCanvas));
    el.progressTrack.addEventListener("click", (e) => handleSeek(e.clientX, el.progressTrack));

    el.playbackRateBtn.addEventListener("click", () => {
      state.playbackRateIdx = (state.playbackRateIdx + 1) % PLAYBACK_RATES.length;
      const rate = PLAYBACK_RATES[state.playbackRateIdx];
      el.audioPlayer.playbackRate = rate;
      el.playbackRateBtn.textContent = `${rate.toFixed(rate % 1 === 0 ? 1 : 2)}×`;
    });

    el.clearHistoryBtn.addEventListener("click", () => {
      state.history.forEach((clip) => {
        fetch(`/api/audio/${clip.id}`, { method: "DELETE" }).catch(() => {});
      });
      state.history = [];
      renderHistory();
      showToast("Session history cleared.", "info");
    });

    document.addEventListener("keydown", (e) => {
      if (
        e.code === "Space" &&
        state.currentClip &&
        !["TEXTAREA", "INPUT", "BUTTON"].includes(document.activeElement?.tagName)
      ) {
        e.preventDefault();
        el.playPauseBtn.click();
      }
    });

    window.addEventListener("resize", () => {
      if (!el.outputSection.classList.contains("hidden")) {
        drawWaveform();
      }
    });
  }

  // Initialize
  initTheme();
  bindEvents();
  updateSlidersUI();
  loadVoices();
})();
