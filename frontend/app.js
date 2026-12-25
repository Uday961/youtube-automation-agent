// State variables
let pollingInterval = null;
let currentAgentRunning = false;

// DOM Elements
const settingsForm = document.getElementById("settings-form");
const statusGlow = document.getElementById("status-glow");
const statusText = document.getElementById("status-text");
const youtubeStatus = document.getElementById("youtube-connection-status");
const clientSecretsAlert = document.getElementById("client-secrets-alert");
const authYoutubeBtn = document.getElementById("auth-youtube-btn");
const triggerRunBtn = document.getElementById("trigger-run-btn");
const progressContainer = document.getElementById("progress-container");
const progressBarFill = document.getElementById("progress-bar-fill");
const stepLabel = document.getElementById("step-label");
const percentLabel = document.getElementById("percent-label");
const progressMessage = document.getElementById("progress-message");
const consoleOutput = document.getElementById("console-output");
const clearLogsBtn = document.getElementById("clear-logs-btn");
const libraryGrid = document.getElementById("library-grid");
const libraryEmpty = document.getElementById("library-empty");
const agentPowerBtn = document.getElementById("agent-power-btn");
const powerBtnText = document.getElementById("power-btn-text");

// Modal Elements
const videoModal = document.getElementById("video-modal");
const modalCloseBtn = document.getElementById("modal-close-btn");
const modalTitle = document.getElementById("modal-title");
const previewVideoPlayer = document.getElementById("preview-video-player");
const modalNiche = document.getElementById("modal-niche");
const modalDesc = document.getElementById("modal-desc");

// Initialize dashboard
document.addEventListener("DOMContentLoaded", () => {
    loadSettings();
    checkYoutubeStatus();
    loadLibrary();
    startAgentPolling();
    
    // Event Listeners
    settingsForm.addEventListener("submit", saveSettings);
    authYoutubeBtn.addEventListener("click", authorizeYoutube);
    triggerRunBtn.addEventListener("click", triggerAutomationRun);
    agentPowerBtn.addEventListener("click", toggleAgentPower);
    
    const analyzeStyleBtn = document.getElementById("analyze-style-btn");
    if (analyzeStyleBtn) {
        analyzeStyleBtn.addEventListener("click", analyzeAndTrainStyle);
    }
    loadStyleProfiles();
    document.getElementById("scheduler_active").addEventListener("change", async (e) => {
        const targetState = e.target.checked;
        try {
            const response = await fetch(`/api/agent/toggle?active=${targetState}`, {
                method: "POST"
            });
            if (!response.ok) throw new Error("Could not update state.");
            const res = await response.json();
            updatePowerButtonUI(res.scheduler_active);
            addLogLine(`Daily auto-pilot scheduler turned ${res.scheduler_active ? "ON" : "OFF"}.`, res.scheduler_active ? "success" : "system");
        } catch (error) {
            addLogLine(`Failed to toggle scheduler: ${error.message}`, "error");
            e.target.checked = !targetState;
        }
    });
    
    // Auto/Manual mode toggle
    const scriptRadios = document.querySelectorAll('input[name="script_mode"]');
    const manualScriptText = document.getElementById("manual_script_text");
    scriptRadios.forEach(radio => {
        radio.addEventListener("change", (e) => {
            if(e.target.value === "manual") {
                manualScriptText.style.display = "block";
            } else {
                manualScriptText.style.display = "none";
            }
        });
    });
    
    const verifyKeysBtn = document.getElementById("verify-keys-btn");
    if (verifyKeysBtn) verifyKeysBtn.addEventListener("click", verifyApiKeys);

    // Auto-align voice and language selectors
    const langSelect = document.getElementById("content_language");
    const voiceSelect = document.getElementById("selected_voice");
    if (langSelect && voiceSelect) {
        langSelect.addEventListener("change", (e) => {
            const lang = e.target.value;
            const currentVoice = voiceSelect.value;
            if (lang === "telugu") {
                // If switched to Telugu and have an English voice, default to te-IN-MohanNeural
                if (!currentVoice.startsWith("te-IN") && !currentVoice.includes("telugu")) {
                    voiceSelect.value = "te-IN-MohanNeural";
                }
            } else if (lang === "english") {
                // If switched to English and have a Telugu voice, default to en-US-GuyNeural
                if (currentVoice.startsWith("te-IN") || currentVoice.includes("telugu")) {
                    voiceSelect.value = "en-US-GuyNeural";
                }
            }
        });
        
        voiceSelect.addEventListener("change", (e) => {
            const voice = e.target.value;
            if (voice.startsWith("te-IN") || voice.includes("telugu")) {
                langSelect.value = "telugu";
            } else {
                langSelect.value = "english";
            }
        });
    }

    clearLogsBtn.addEventListener("click", () => consoleOutput.innerHTML = "");
    
    // Secrets dropzone upload registration
    const dropzone = document.getElementById("secrets-dropzone");
    const fileInput = document.getElementById("secrets-file-input");

    dropzone.addEventListener("click", () => fileInput.click());

    fileInput.addEventListener("change", (e) => {
        if (e.target.files.length > 0) {
            handleSecretsFileUpload(e.target.files[0]);
        }
    });

    dropzone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropzone.classList.add("dragover");
    });

    ["dragleave", "dragend"].forEach(type => {
        dropzone.addEventListener(type, () => dropzone.classList.remove("dragover"));
    });

    dropzone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropzone.classList.remove("dragover");
        if (e.dataTransfer.files.length > 0) {
            handleSecretsFileUpload(e.dataTransfer.files[0]);
        }
    });

    // Modal controls
    modalCloseBtn.addEventListener("click", closePreviewModal);
    videoModal.addEventListener("click", (e) => {
        if (e.target === videoModal) closePreviewModal();
    });
});

// ----------------- Settings Manager -----------------

async function loadSettings() {
    try {
        const response = await fetch("/api/settings");
        if (!response.ok) throw new Error("Could not load settings.");
        const data = await response.json();
        
        document.getElementById("gemini_api_key").value = data.gemini_api_key || "";
        document.getElementById("pexels_api_key").value = data.pexels_api_key || "";
        document.getElementById("elevenlabs_api_key").value = data.elevenlabs_api_key || "";
        document.getElementById("selected_voice").value = data.selected_voice || "en-US-GuyNeural";
        document.getElementById("video_format").value = data.video_format || "shorts";
        document.getElementById("video_duration").value = data.video_duration || 45;
        document.getElementById("video_source").value = data.video_source || "pexels";
        document.getElementById("content_language").value = data.content_language || "english";
        document.getElementById("scheduler_active").checked = data.scheduler_active || false;
        updatePowerButtonUI(data.scheduler_active || false);
        
        // Setup 3 times
        document.getElementById("daily_time_1").value = data.daily_time_1 || "09:00";
        document.getElementById("daily_time_2").value = data.daily_time_2 || "14:00";
        document.getElementById("daily_time_3").value = data.daily_time_3 || "19:00";
        
        // Setup checkboxes for niches
        const selectedNiches = data.selected_niches || ["psychology_secrets", "cosmic_mysteries", "trending"];
        const checkboxes = document.querySelectorAll('input[name="niche"]');
        checkboxes.forEach(box => {
            box.checked = selectedNiches.includes(box.value);
        });
        
        addLogLine("System settings loaded.", "system");
    } catch (error) {
        addLogLine(`Error loading settings: ${error.message}`, "error");
    }
}

async function saveSettings(e) {
    e.preventDefault();
    const saveBtn = document.getElementById("save-settings-btn");
    saveBtn.disabled = true;
    saveBtn.innerText = "Saving...";
    
    // Get list of checked niches
    const nicheBoxes = document.querySelectorAll('input[name="niche"]:checked');
    const selectedNiches = Array.from(nicheBoxes).map(box => box.value);
    
    if (selectedNiches.length === 0) {
        alert("Please select at least one content niche category.");
        saveBtn.disabled = false;
        saveBtn.innerText = "Save Configurations";
        return;
    }
    
    const payload = {
        gemini_api_key: document.getElementById("gemini_api_key").value.trim(),
        pexels_api_key: document.getElementById("pexels_api_key").value.trim(),
        elevenlabs_api_key: document.getElementById("elevenlabs_api_key").value.trim(),
        selected_niches: selectedNiches,
        selected_voice: document.getElementById("selected_voice").value,
        content_language: document.getElementById("content_language").value,
        daily_time_1: document.getElementById("daily_time_1").value,
        daily_time_2: document.getElementById("daily_time_2").value,
        daily_time_3: document.getElementById("daily_time_3").value,
        video_format: document.getElementById("video_format").value,
        video_duration: parseInt(document.getElementById("video_duration").value) || 45,
        video_source: document.getElementById("video_source").value,
        scheduler_active: document.getElementById("scheduler_active").checked
    };
    
    try {
        const response = await fetch("/api/settings", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        
        if (!response.ok) throw new Error("Could not update settings.");
        const result = await response.json();
        
        updatePowerButtonUI(payload.scheduler_active);
        addLogLine("Configurations saved and scheduler updated.", "success");
        alert("Settings saved successfully!");
    } catch (error) {
        addLogLine(`Error saving settings: ${error.message}`, "error");
    } finally {
        saveBtn.disabled = false;
        saveBtn.innerText = "Save Configurations";
    }
}

async function verifyApiKeys() {
    const btn = document.getElementById("verify-keys-btn");
    btn.innerText = "Verifying...";
    btn.disabled = true;
    try {
        const response = await fetch("/api/verify_keys", { method: "POST" });
        const result = await response.json();
        if (response.ok) {
            alert(result.message);
        } else {
            alert("Error: " + result.detail);
        }
    } catch (e) {
        alert("Failed to verify API keys.");
    } finally {
        btn.innerText = "Verify API Keys";
        btn.disabled = false;
    }
}

async function handleSecretsFileUpload(file) {
    if (file.name !== "client_secret.json" && !file.name.endsWith(".json")) {
        alert("Please upload a valid JSON secrets file (preferably client_secret.json).");
        return;
    }
    
    addLogLine(`Uploading file: ${file.name}...`, "system");
    const formData = new FormData();
    formData.append("file", file);
    
    try {
        const response = await fetch("/api/youtube/upload-secrets", {
            method: "POST",
            body: formData
        });
        
        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || "File upload failed.");
        }
        
        const res = await response.json();
        addLogLine("client_secret.json uploaded successfully!", "success");
        alert("YouTube API Credentials uploaded successfully!");
        
        // Refresh YouTube auth status elements
        checkYoutubeStatus();
    } catch (error) {
        addLogLine(`Upload failed: ${error.message}`, "error");
        alert(`Failed to upload client secrets: ${error.message}`);
    }
}

window.toggleTutorial = function() {
    const content = document.getElementById("tutorial-content");
    const chevron = document.getElementById("tutorial-chevron");
    
    if (content.classList.contains("show")) {
        content.classList.remove("show");
        chevron.innerText = "▼";
    } else {
        content.classList.add("show");
        chevron.innerText = "▲";
    }
}


// ----------------- YouTube OAuth Integration -----------------

async function checkYoutubeStatus() {
    try {
        const response = await fetch("/api/youtube/status");
        if (!response.ok) throw new Error();
        const data = await response.json();
        
        // Handle Client Secrets Alert
        if (data.has_client_secrets) {
            clientSecretsAlert.style.display = "none";
            authYoutubeBtn.disabled = false;
        } else {
            clientSecretsAlert.style.display = "block";
            authYoutubeBtn.disabled = true;
        }
        
        // Handle Authentication dot
        if (data.authenticated) {
            youtubeStatus.className = "auth-status-bar success";
            youtubeStatus.innerHTML = '<span class="auth-dot"></span><span class="auth-message">YouTube Connected</span>';
            authYoutubeBtn.innerHTML = '<span class="btn-icon-symbol">🔄</span> Re-Authorize YouTube Channel';
        } else {
            youtubeStatus.className = "auth-status-bar error";
            youtubeStatus.innerHTML = '<span class="auth-dot"></span><span class="auth-message">YouTube Disconnected</span>';
            authYoutubeBtn.innerHTML = '<span class="btn-icon-symbol">🔑</span> Authorize YouTube Channel';
        }
    } catch (error) {
        console.error("Error checking YouTube status:", error);
    }
}

async function authorizeYoutube() {
    addLogLine("Initializing YouTube OAuth authentication...", "system");
    try {
        const response = await fetch("/api/youtube/auth");
        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || "Authorization fail.");
        }
        const data = await response.json();
        
        // Redirect the user to Google OAuth page
        window.location.href = data.url;
    } catch (error) {
        addLogLine(`OAuth Error: ${error.message}`, "error");
        alert(`Authentication Error: ${error.message}`);
    }
}

// ----------------- Agent Run Controls -----------------

async function triggerAutomationRun() {
    if (currentAgentRunning) return;
    
    const niche = document.getElementById("selected_niche").value;
    const scriptMode = document.querySelector('input[name="script_mode"]:checked')?.value || "auto";
    const manualScriptText = document.getElementById("manual_script_text")?.value || "";
    
    if (scriptMode === "manual" && !manualScriptText.trim()) {
        alert("Please paste your script text for manual generation.");
        return;
    }
    
    addLogLine(`Triggering manual runner for niche: ${niche} (Mode: ${scriptMode})...`, "system");
    
    try {
        const response = await fetch('/api/agent/run', { 
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ niche: niche, script_mode: scriptMode, manual_script: manualScriptText })
        });
        if (!response.ok) throw new Error("Could not start agent runner.");
        
        addLogLine("Agent execution pipeline triggered.", "success");
        progressContainer.style.display = "block";
    } catch (error) {
        addLogLine(`Run failed: ${error.message}`, "error");
    }
}

function startAgentPolling() {
    if (pollingInterval) clearInterval(pollingInterval);
    
    pollingInterval = setInterval(async () => {
        try {
            const response = await fetch("/api/agent/status");
            if (!response.ok) {
                statusGlow.className = "status-indicator offline";
                statusText.innerText = "Offline (Server Error)";
                return;
            }
            const data = await response.json();
            
            updateAgentUI(data);
        } catch (error) {
            console.error("Polling error:", error);
            statusGlow.className = "status-indicator offline";
            statusText.innerText = "Offline (Double-click start_server_silent.vbs)";
        }
    }, 1500);
}

function updateAgentUI(data) {
    const isRunning = data.is_running;
    
    // Sync daily auto-pilot power button
    if (data.scheduler_active !== undefined) {
        updatePowerButtonUI(data.scheduler_active);
        const schedulerCheckbox = document.getElementById("scheduler_active");
        if (schedulerCheckbox) {
            schedulerCheckbox.checked = data.scheduler_active;
        }
    }
    
    // Status indicators
    if (isRunning) {
        statusGlow.className = "status-indicator running";
        statusText.innerText = "Agent Active...";
        triggerRunBtn.disabled = true;
        progressContainer.style.display = "block";
        
        // Update progress bar
        progressBarFill.style.width = `${data.progress}%`;
        stepLabel.innerText = `Step: ${data.current_step.toUpperCase()}`;
        percentLabel.innerText = `${data.progress}%`;
        progressMessage.innerText = data.message;
        
        // Stream logs
        if (data.active_logs && data.active_logs.length > 0) {
            // Replace console output with active logs
            consoleOutput.innerHTML = "";
            data.active_logs.forEach(line => {
                const lineClass = line.toLowerCase().includes("error") ? "error" : 
                                  line.toLowerCase().includes("success") ? "success" : "system";
                addLogLine(line, lineClass, false);
            });
        }
    } else {
        statusGlow.className = "status-indicator active";
        statusText.innerText = "Agent Idle";
        triggerRunBtn.disabled = false;
        progressContainer.style.display = "none";
        
        if (currentAgentRunning) {
            // Pipeline just finished
            addLogLine("Automation pipeline finished.", "success");
            loadLibrary(); // Reload list of videos
            checkYoutubeStatus(); // In case credentials updated
        }
    }
    
    currentAgentRunning = isRunning;
}

// ----------------- Library & Video history -----------------

window.videoHistory = [];

async function loadLibrary() {
    try {
        const response = await fetch("/api/history");
        if (!response.ok) throw new Error();
        const history = await response.json();
        window.videoHistory = history;
        renderLibrary(history);
    } catch (error) {
        console.error("Error loading library history:", error);
    }
}

function renderLibrary(history) {
    // Clear dynamic cards (keep empty card fallback)
    libraryGrid.innerHTML = "";
    
    if (history.length === 0) {
        libraryGrid.appendChild(libraryEmpty);
        return;
    }
    
    history.forEach((item, index) => {
        const row = document.createElement("div");
        row.className = "video-row";
        
        // Determine status styling
        let statusClass = "warning";
        if (item.status.includes("Uploaded")) statusClass = "success";
        if (item.status.includes("Failed")) statusClass = "error";
        
        const dateObj = new Date(item.timestamp * 1000);
        const dateStr = dateObj.toLocaleDateString() + " " + dateObj.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
        
        row.innerHTML = `
            <div class="video-row-main" onclick="previewVideoByIndex(${index})">
                <span class="video-row-play">▶</span>
                <a href="javascript:void(0)" class="video-row-title" title="${item.title.replace(/"/g, '&quot;')}">${item.title}</a>
                <span class="video-row-niche">${item.niche.replace('_', ' ')}</span>
            </div>
            <div class="video-row-meta">
                <span class="video-row-date">${dateStr}</span>
                <span class="video-status-indicator ${statusClass}">⬤ ${item.status}</span>
                <div class="video-row-actions">
                    <a href="/videos/${item.filename}" download class="btn-row-action">Download</a>
                    ${item.youtube_id ? `<a href="https://youtu.be/${item.youtube_id}" target="_blank" class="btn-row-action btn-row-primary">YouTube</a>` : ""}
                </div>
            </div>
        `;
        
        libraryGrid.appendChild(row);
    });
}

// ----------------- Video Preview Modal -----------------

window.previewVideoByIndex = function(index) {
    const item = window.videoHistory[index];
    if (!item) return;
    previewVideo(item.filename, item.title, item.niche, item.description);
}

window.previewVideo = function(filename, title, niche, description) {
    modalTitle.innerText = title;
    modalNiche.innerText = niche.replace('_', ' ').toUpperCase();
    modalDesc.innerText = description || "No description generated.";
    
    // Set video src and play
    previewVideoPlayer.src = `/videos/${filename}`;
    videoModal.classList.add("active");
    previewVideoPlayer.play();
}

function closePreviewModal() {
    previewVideoPlayer.pause();
    previewVideoPlayer.src = "";
    videoModal.classList.remove("active");
}

// ----------------- Helpers -----------------

function addLogLine(message, type = "system", autoScroll = true) {
    const line = document.createElement("div");
    line.className = `log-line ${type}`;
    line.innerText = message;
    consoleOutput.appendChild(line);
    
    if (autoScroll) {
        consoleOutput.scrollTop = consoleOutput.scrollHeight;
    }
}

// ----------------- Power Toggle Handlers -----------------

async function toggleAgentPower() {
    const isCurrentlyOn = agentPowerBtn.classList.contains("btn-on");
    const targetState = !isCurrentlyOn;
    
    agentPowerBtn.disabled = true;
    powerBtnText.innerText = targetState ? "ON..." : "OFF...";
    
    try {
        const response = await fetch(`/api/agent/toggle?active=${targetState}`, {
            method: "POST"
        });
        if (!response.ok) throw new Error("Could not update state.");
        const res = await response.json();
        
        updatePowerButtonUI(res.scheduler_active);
        
        // Also sync the scheduler checkbox in settings form
        const schedulerCheckbox = document.getElementById("scheduler_active");
        if (schedulerCheckbox) {
            schedulerCheckbox.checked = res.scheduler_active;
        }
        
        addLogLine(`Daily auto-pilot scheduler turned ${res.scheduler_active ? "ON" : "OFF"}.`, res.scheduler_active ? "success" : "system");
    } catch (error) {
        addLogLine(`Failed to toggle scheduler: ${error.message}`, "error");
        updatePowerButtonUI(isCurrentlyOn);
    } finally {
        agentPowerBtn.disabled = false;
    }
}

// Note: text container includes icon, so we rewrite completely
function updatePowerButtonUI(isActive) {
    if (isActive) {
        agentPowerBtn.className = "power-btn btn-on";
        powerBtnText.innerText = "ON";
    } else {
        agentPowerBtn.className = "power-btn btn-off";
        powerBtnText.innerText = "OFF";
    }
}

// ----------------- Style Cloning Handlers -----------------

async function loadStyleProfiles() {
    try {
        const response = await fetch("/api/styles");
        if (!response.ok) return;
        const data = await response.json();
        const styles = data.styles || {};
        const activeId = data.active_style_id || "";
        
        if (activeId && styles[activeId]) {
            renderStyleBlueprint(styles[activeId]);
        }
    } catch (e) {
        console.warn("Could not load style profiles:", e);
    }
}

async function analyzeAndTrainStyle() {
    const input = document.getElementById("reference-url-input");
    const btn = document.getElementById("analyze-style-btn");
    const urlOrText = input ? input.value.trim() : "";
    
    if (!urlOrText) {
        alert("Please enter a reference YouTube URL or transcript text.");
        return;
    }
    
    btn.disabled = true;
    btn.innerHTML = "<span>⏳</span> Analyzing Formula...";
    addLogLine("Analyzing reference video for style cloning...", "info");
    
    try {
        const response = await fetch("/api/styles/analyze", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ url_or_text: urlOrText })
        });
        
        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || "Failed to analyze style.");
        }
        
        const res = await response.json();
        const bp = res.blueprint;
        renderStyleBlueprint(bp);
        addLogLine(`✅ Style Blueprint '${bp.name}' successfully extracted & trained!`, "success");
    } catch (error) {
        addLogLine(`❌ Style analysis failed: ${error.message}`, "error");
        alert(`Analysis Error: ${error.message}`);
    } finally {
        btn.disabled = false;
        btn.innerHTML = "<span>🧠</span> Train Agent";
    }
}

function renderStyleBlueprint(bp) {
    const container = document.getElementById("style-blueprint-container");
    if (!container) return;
    
    document.getElementById("blueprint-name").innerText = bp.name || "Learned Viral Style";
    document.getElementById("blueprint-hook").innerText = bp.hook_formula || "N/A";
    document.getElementById("blueprint-arc").innerText = bp.storytelling_arc || "N/A";
    document.getElementById("blueprint-tone").innerText = bp.tone || "N/A";
    document.getElementById("blueprint-visuals").innerText = bp.visual_style_prompt || "N/A";
    
    container.style.display = "block";
}
