/**

 * AutoApply AI - Frontend Application Controller

 * Handles reactivity, API interactions, resume upload, live logs, and jobs tracker.

 */



// Global State

const state = {

  config: null,

  resume: null,

  stats: null,

  platforms: [],

  subscription: null,

  availablePlans: [],

  engineStatus: { isRunning: false, currentAction: null },

  scheduler: {

    isRunning: false,

    intervalHours: 1,

    currentCycleStatus: "idle",

    nextCycleTime: null,

    totalCyclesCompleted: 0

  },

  jobs: {

    items: [],

    page: 1,

    pageSize: 20,

    totalPages: 1,

    total: 0,

    filters: {

      platform: "all",

      status: "all",

      minScore: 0,

      search: ""

    }

  },

  autoScrollLogs: true,

  logInterval: null,

  statusInterval: null

};



// ==============================================================================

// SaaS Auth & Plan Guard

// ==============================================================================

async function checkAuthAndEntitlement() {
  try {
    const res = await fetch("/api/auth/me");
    if (!res.ok) {
      window.location.href = "/landing";
      return;
    }
    const data = await res.json();
    if (!data.authenticated || !data.user) {
      // First-time user or session expired: redirect to Plans & Pricing landing page
      window.location.href = "/landing";
      return;
    }
    state.user = data.user;
    const entitlement = data.entitlement || {};



    // Set user greeting

    const userNameEl = document.getElementById("navUserName");

    if (userNameEl) {

      userNameEl.textContent = data.user.displayName || data.user.email.split("@")[0];

    }



    // Harmonize state

    if (state.subscription) {

      state.subscription.isPro = Boolean(entitlement.isPro);

      state.subscription.usedToday = entitlement.usedToday || 0;

      state.subscription.remainingToday = entitlement.remainingToday;

      state.subscription.isQuotaExceeded = Boolean(entitlement.isQuotaExceeded);

      state.subscription.nextResetTime = entitlement.nextResetTime;

      updateSubscriptionUI(state.subscription, state.availablePlans);

    }

  } catch (err) {

    console.warn("Auth check failed:", err);
  }
}

window.logoutUser = async function () {
  try {
    await fetch("/api/auth/logout", { method: "POST" });
  } catch (e) {
    console.error("Logout error:", e);
  }
  window.location.href = "/landing";
};



// UI Initialization

document.addEventListener("DOMContentLoaded", () => {

  // Security & Plan Entitlement Gate

  checkAuthAndEntitlement();



  initTabs();

  initDropzone();

  initSliders();

  initTagsInput();

  initJobsTable();

  initControlDeck();



  // Initial Data Fetching

  loadSystemStatus();

  loadSubscriptionStatus();

  loadConfig();

  loadResume();

  loadDashboardStats();

  loadJobs();



  // Background Polling

  state.statusInterval = setInterval(loadSystemStatus, 3000);

});



// Toast Notification Engine

function showToast(message, type = "info") {

  const container = document.getElementById("toastContainer");

  if (!container) return;



  const toast = document.createElement("div");

  toast.className = `toast ${type}`;



  const icon = type === "success" ? "✓" : type === "error" ? "✕" : "ℹ";

  toast.innerHTML = `<span style="font-size:16px;">${icon}</span> <span>${message}</span>`;



  container.appendChild(toast);

  setTimeout(() => {

    toast.style.opacity = "0";

    toast.style.transform = "translateX(100%)";

    setTimeout(() => toast.remove(), 300);

  }, 4000);

}



// Tabs & Stepper Controller

window.switchToTab = function (targetId) {

  const tabBtns = document.querySelectorAll(".tab-btn");

  tabBtns.forEach(b => {

    if (b.getAttribute("data-tab") === targetId) {

      b.classList.add("active");

    } else {

      b.classList.remove("active");

    }

  });



  document.querySelectorAll(".tab-pane").forEach(pane => {

    pane.classList.remove("active");

  });



  const activePane = document.getElementById(targetId);

  if (activePane) activePane.classList.add("active");



  // Update 3-Step Wizard indicators

  updateStepperWizard(targetId);



  // Polling adjustments

  if (targetId === "tab-control" || (state.engineStatus && state.engineStatus.isRunning)) {

    startLogStream();

  } else {

    stopLogStream();

  }



  if (targetId === "tab-jobs") {

    loadJobs();

  }



  window.scrollTo({ top: 0, behavior: "smooth" });

};



function updateStepperWizard(tabId) {

  const s1 = document.getElementById("stepIndicator1");

  const s2 = document.getElementById("stepIndicator2");

  const s3 = document.getElementById("stepIndicator3");

  const n1 = document.getElementById("stepNum1");

  const n2 = document.getElementById("stepNum2");

  const n3 = document.getElementById("stepNum3");



  if (!s1 || !s2 || !s3) return;



  [s1, s2, s3].forEach(el => el.classList.remove("active", "completed"));

  if (n1) n1.textContent = "1";

  if (n2) n2.textContent = "2";

  if (n3) n3.textContent = "3";



  if (tabId === "tab-profile") {

    s1.classList.add("active");

  } else if (tabId === "tab-platforms") {

    s1.classList.add("completed");

    if (n1) n1.textContent = "✓";

    s2.classList.add("active");

  } else if (tabId === "tab-control") {

    s1.classList.add("completed");

    s2.classList.add("completed");

    if (n1) n1.textContent = "✓";

    if (n2) n2.textContent = "✓";

    s3.classList.add("active");

  } else if (tabId === "tab-jobs") {

    s1.classList.add("completed");

    s2.classList.add("completed");

    s3.classList.add("completed");

    if (n1) n1.textContent = "✓";

    if (n2) n2.textContent = "✓";

    if (n3) n3.textContent = "✓";

  }

}



function initTabs() {

  const tabBtns = document.querySelectorAll(".tab-btn");

  tabBtns.forEach(btn => {

    btn.addEventListener("click", () => {

      const targetId = btn.getAttribute("data-tab");

      switchToTab(targetId);

    });

  });



  // Step 1 -> Step 2

  const btnSaveAndGoStep2 = document.getElementById("btnSaveAndGoStep2");

  if (btnSaveAndGoStep2) {

    btnSaveAndGoStep2.addEventListener("click", async () => {

      btnSaveAndGoStep2.disabled = true;

      btnSaveAndGoStep2.textContent = "Saving Details...";

      try {

        if (typeof saveAllSettings === "function") {

          await saveAllSettings();

        }

        showToast("Profile settings saved! Proceeding to Step 2: Connect Platforms.", "success");

        switchToTab("tab-platforms");

      } catch (err) {

        console.error("Error saving profile:", err);

        switchToTab("tab-platforms");

      } finally {

        btnSaveAndGoStep2.disabled = false;

        btnSaveAndGoStep2.innerHTML = "Save &amp; Continue to Step 2 ➔";

      }

    });

  }

  // Review Profile Changes in Step 1
  const btnReviewProfile = document.getElementById("btnReviewProfile");
  if (btnReviewProfile) {
    btnReviewProfile.addEventListener("click", () => {
      openProfileReviewModal();
    });
  }

  const btnReviewConfirmGoStep2 = document.getElementById("btnReviewConfirmGoStep2");
  if (btnReviewConfirmGoStep2) {
    btnReviewConfirmGoStep2.addEventListener("click", async () => {
      btnReviewConfirmGoStep2.disabled = true;
      btnReviewConfirmGoStep2.textContent = "Saving...";
      try {
        if (typeof saveAllSettings === "function") {
          await saveAllSettings();
        }
        closeProfileReviewModal();
        showToast("Profile changes saved! Proceeding to Step 2: Connect Platforms.", "success");
        switchToTab("tab-platforms");
      } catch (err) {
        console.error("Error saving in review:", err);
        closeProfileReviewModal();
        switchToTab("tab-platforms");
      } finally {
        btnReviewConfirmGoStep2.disabled = false;
        btnReviewConfirmGoStep2.innerHTML = "Save &amp; Continue to Step 2 ➔";
      }
    });
  }

  // Step 2 -> Step 1
  const btnBackToStep1 = document.getElementById("btnBackToStep1");

  if (btnBackToStep1) {

    btnBackToStep1.addEventListener("click", () => {

      switchToTab("tab-profile");

    });

  }



  // Step 2 -> Step 3

  const btnGoToStep3 = document.getElementById("btnGoToStep3");

  if (btnGoToStep3) {

    btnGoToStep3.addEventListener("click", async () => {

      btnGoToStep3.disabled = true;

      btnGoToStep3.textContent = "Saving preferences...";

      try {

        if (typeof saveAllSettings === "function") {

          await saveAllSettings();

        }

      } catch (err) {

        console.error("Error saving settings on step 2:", err);

      } finally {

        btnGoToStep3.disabled = false;

        btnGoToStep3.innerHTML = "Continue to Step 3: Run Agent ➔";

      }



      const connectedCount = (state.platforms || []).filter(p => p.connected).length;

      if (connectedCount === 0) {

        showToast("Notice: No platforms connected yet. Connect at least one account (e.g. Naukri or LinkedIn) to apply.", "info");

      } else {

        showToast(`Step 2 complete! ${connectedCount} platform(s) connected. Ready to run agent!`, "success");

      }

      switchToTab("tab-control");

    });

  }

}



// System Status Polling

async function loadSystemStatus() {

  try {

    const res = await fetch("/api/status");

    if (!res.ok) return;

    const data = await res.json();



    state.engineStatus = data.engine;

    state.platforms = data.platforms;

    if (data.scheduler) {

      state.scheduler = data.scheduler;

      updateMasterDaemonUI();

    }

    if (data.subscription) {

      updateSubscriptionUI(data.subscription);

    }



    updateHeaderStatusBadge();

    updatePlatformsUI();



    if ((state.engineStatus && state.engineStatus.isRunning) || (state.scheduler && state.scheduler.isRunning)) {

      startLogStream();

    }

  } catch (err) {

    console.warn("Status fetch failed:", err);

  }

}



function updateMasterDaemonUI() {

  const s = state.scheduler || {};

  const isRunning = Boolean(s.isRunning);



  // Top Navbar Badge

  const topDot = document.getElementById("topDaemonDot");

  const topText = document.getElementById("topDaemonText");

  if (topDot && topText) {

    topDot.className = isRunning ? "pulse-dot" : "pulse-dot running";

    topDot.style.backgroundColor = isRunning ? "var(--accent-emerald)" : "var(--text-muted)";

    topText.textContent = isRunning ? "Master Daemon: 24/7 Active" : "Master Daemon: Idle";

  }



  // Master Agent Card Badge

  const badgeDot = document.getElementById("masterDaemonPulseDot");

  const badgeText = document.getElementById("masterDaemonStatusText");

  if (badgeDot && badgeText) {

    badgeDot.className = isRunning ? "pulse-dot" : "pulse-dot running";

    badgeDot.style.backgroundColor = isRunning ? "var(--accent-emerald)" : "var(--text-muted)";

    badgeText.textContent = isRunning ? `Active (Every ${s.intervalHours || 1}h)` : "Daemon Stopped";

  }



  // Metrics

  setValText("daemonPhaseText", s.currentCycleStatus ? s.currentCycleStatus.toUpperCase() : "IDLE");

  setValText("daemonIntervalText", `Every ${s.intervalHours || 1} Hour(s)`);

  setValText("daemonNextRunText", s.nextCycleTime ? s.nextCycleTime.split(" ")[1] : (isRunning ? "Scheduled" : "—"));

  setValText("daemonCompletedCyclesText", s.totalCyclesCompleted || 0);



  // Buttons

  const btnStart = document.getElementById("btnStartMasterDaemon");

  const btnStop = document.getElementById("btnStopMasterDaemon");

  if (btnStart) btnStart.disabled = isRunning;

  if (btnStop) btnStop.disabled = !isRunning;

}





function updateHeaderStatusBadge() {

  const dot = document.getElementById("enginePulseDot");

  const text = document.getElementById("engineStatusText");

  const currentActionBadge = document.getElementById("currentActionBadge");



  if (!dot || !text) return;



  if (state.engineStatus.isRunning) {

    dot.className = "pulse-dot running";

    text.textContent = `Running: ${state.engineStatus.currentAction || "Active"}`;

    if (currentActionBadge) currentActionBadge.style.display = "inline-flex";

  } else {

    dot.className = "pulse-dot";

    text.textContent = "Engine Ready";

    if (currentActionBadge) currentActionBadge.style.display = "none";

  }

}



// Config & Candidate Profile

async function loadConfig() {

  try {

    const res = await fetch("/api/config");

    if (!res.ok) return;

    const config = await res.json();

    state.config = config;



    populateCandidateForm(config);

    populateEngineForm(config);

  } catch (err) {

    console.error("Config fetch error:", err);

  }

}



function populateCandidateForm(cfg) {

  const c = cfg.candidate || {};

  const search = cfg.search || {};

  const filters = cfg.filters || {};



  // Form Fields

  setVal("candName", c.name || "");

  setVal("candEmail", c.email || "");

  setVal("candPhone", c.phone || "");

  setVal("candNotice", c.notice_period_days || 15);

  setVal("candExpectedSalary", c.preferred_salary_lpa || 12.0);

  setVal("candCurrentSalary", c.current_salary_lpa || 6.5);

  setVal("candMinSalary", c.min_salary_lpa || 10.0);

  setVal("candPortfolio", c.portfolio_url || "");

  setVal("candLinkedin", c.linkedin_url || "");

  setVal("candGithub", c.github_url || "");



  // Experience Slider

  const expYears = c.experience_years !== undefined ? c.experience_years : (search.experience_years || 2.7);

  setSlider("candExpSlider", "candExpVal", expYears, " Yrs");



  // Filter Exp Range

  setSlider("filterExpMinSlider", "filterExpMinVal", filters.experience_min !== undefined ? filters.experience_min : 0, " Yrs");

  setSlider("filterExpMaxSlider", "filterExpMaxVal", filters.experience_max !== undefined ? filters.experience_max : 99, " Yrs");



  // Checkboxes

  setChecked("checkFresher", filters.include_entry_level_0_to_2 !== false);

  setChecked("checkStrictExp", Boolean(filters.strict_experience_match));

  setChecked("checkPrioritizeRemote", filters.prioritize_remote !== false);

  setChecked("checkStrictLocation", Boolean(filters.strict_location_match));



  // Locations Tags

  const activeLocs = c.preferred_locations || search.locations || ["Remote", "Bengaluru", "Hyderabad"];

  renderLocationTags(activeLocs);



  // Target Roles Tags

  const activeRoles = c.target_roles || search.keywords || ["Data Scientist", "GenAI Engineer"];

  renderRoleTags(activeRoles);

}



function populateEngineForm(cfg) {

  const f = cfg.filters || {};

  const exec = cfg.execution || {};

  const llm = cfg.llm || {};

  const delays = cfg.delays || {};



  setSlider("minScoreSlider", "minScoreVal", f.min_relevance_score || 75, "%");

  setVal("maxAppsRun", f.max_applications_per_run || 20);

  setVal("maxPagesRun", f.max_pages_per_run || 2);

  setVal("maxJobAgeDays", f.max_job_age_days || 30);

  setSlider("minDelaySlider", "minDelayVal", delays.min_delay_sec || 3.5, "s");

  setSlider("maxDelaySlider", "maxDelayVal", delays.max_delay_sec || 7.0, "s");



  setVal("llmModelSelect", llm.model || "qwen/qwen3.8-27b");

  setChecked("execHeadless", Boolean(exec.headless));

  setChecked("execDryRun", Boolean(exec.dry_run));

  setChecked("execApproval", Boolean(exec.interactive_approval));

}



// Resume Upload & Intelligence

function initDropzone() {

  const dropzone = document.getElementById("resumeDropzone");

  const fileInput = document.getElementById("resumeFileInput");



  if (!dropzone || !fileInput) return;



  dropzone.addEventListener("click", () => fileInput.click());



  ["dragenter", "dragover"].forEach(evt => {

    dropzone.addEventListener(evt, e => {

      e.preventDefault();

      dropzone.classList.add("dragover");

    });

  });



  ["dragleave", "drop"].forEach(evt => {

    dropzone.addEventListener(evt, e => {

      e.preventDefault();

      dropzone.classList.remove("dragover");

    });

  });



  dropzone.addEventListener("drop", e => {

    const files = e.dataTransfer.files;

    if (files.length > 0) {

      uploadResumeFile(files[0]);

    }

  });



  fileInput.addEventListener("change", e => {

    if (e.target.files.length > 0) {

      uploadResumeFile(e.target.files[0]);

    }

  });



  // Save Raw Text button

  const saveTextBtn = document.getElementById("saveResumeTextBtn");

  if (saveTextBtn) {

    saveTextBtn.addEventListener("click", async () => {

      const text = document.getElementById("resumeTextArea").value;

      if (!text.trim()) {

        showToast("Resume text cannot be empty.", "error");

        return;

      }

      try {

        saveTextBtn.disabled = true;

        saveTextBtn.textContent = "Saving...";

        const res = await fetch("/api/resume/save", {

          method: "POST",

          headers: { "Content-Type": "application/json" },

          body: JSON.stringify({ text })

        });

        const data = await res.json();

        if (data.success) {

          showToast("Resume text updated successfully!", "success");

          renderResumeMetadata(data.metadata);

        }

      } catch (err) {

        showToast(`Failed to save: ${err}`, "error");

      } finally {

        saveTextBtn.disabled = false;

        saveTextBtn.textContent = "Save Changes";

      }

    });

  }

}



async function uploadResumeFile(file) {

  const formData = new FormData();

  formData.append("file", file);



  const dropTitle = document.getElementById("dropzoneTitle");

  if (dropTitle) dropTitle.textContent = `Processing ${file.name}...`;



  try {

    const res = await fetch("/api/resume/upload", {

      method: "POST",

      body: formData

    });

    const data = await res.json();

    if (res.ok && data.success) {

      showToast(`Resume uploaded & parsed: ${file.name}. Saved to resume.txt`, "success");

      const txtArea = document.getElementById("resumeTextArea");

      if (txtArea) {

        txtArea.value = data.text || data.content || data.preview || "";

      }

      renderResumeMetadata(data.metadata);



      // Refresh config to reflect auto-extracted candidate details

      loadConfig();

    } else {

      showToast(data.detail || "Failed to process resume.", "error");

    }

  } catch (err) {

    showToast(`Upload failed: ${err.message}`, "error");

  } finally {

    if (dropTitle) dropTitle.textContent = "Drag & Drop Resume (PDF, DOCX, TXT)";

  }

}



async function loadResume() {
  try {
    const res = await fetch("/api/resume");
    if (!res.ok) return;
    const data = await res.json();
    state.resume = data;

    const resumeContent = data.text || data.content || "";
    const textArea = document.getElementById("resumeTextArea");
    if (textArea) textArea.value = resumeContent;

    if (data.metadata) {
      renderResumeMetadata(data.metadata);
    }
  } catch (err) {
    console.warn("Resume fetch error:", err);
  }
}



let currentExtractedSkills = [];



function renderResumeMetadata(meta) {

  if (meta && meta.skills && Array.isArray(meta.skills)) {

    currentExtractedSkills = [...meta.skills];

  }

  const container = document.getElementById("parsedSkillsCloud");

  if (container && meta.skills) {

    container.innerHTML = meta.skills.map(s => `

      <span class="tag-pill active">${escapeHtml(s)}</span>

    `).join("");

  }



  const badgeName = document.getElementById("metaParsedName");

  if (badgeName) badgeName.textContent = meta.name || "Candidate Name";



  const badgeExp = document.getElementById("metaParsedExp");

  if (badgeExp) badgeExp.textContent = meta.experience_years ? `${meta.experience_years} Yrs Exp` : "Exp Unspecified";



  const previewSummary = document.getElementById("metaParsedSummary");

  if (previewSummary) previewSummary.textContent = meta.summary || "No summary detected.";

}



// Sliders and Interactive Inputs

function initSliders() {

  bindSlider("candExpSlider", "candExpVal", " Yrs");

  bindSlider("filterExpMinSlider", "filterExpMinVal", " Yrs");

  bindSlider("filterExpMaxSlider", "filterExpMaxVal", " Yrs");

  bindSlider("minScoreSlider", "minScoreVal", "%");

  bindSlider("minDelaySlider", "minDelayVal", "s");

  bindSlider("maxDelaySlider", "maxDelayVal", "s");

}



function bindSlider(sliderId, valId, suffix = "") {

  const slider = document.getElementById(sliderId);

  const display = document.getElementById(valId);

  if (!slider || !display) return;



  slider.addEventListener("input", e => {

    display.textContent = e.target.value + suffix;

  });

}



function setSlider(sliderId, valId, val, suffix = "") {

  const slider = document.getElementById(sliderId);

  const display = document.getElementById(valId);

  if (slider) slider.value = val;

  if (display) display.textContent = val + suffix;

}



// Tags Management (Locations and Roles)

let selectedLocations = ["Remote", "Bengaluru", "Hyderabad"];

let selectedRoles = ["Data Scientist", "GenAI Engineer", "Machine Learning Engineer", "AI Engineer"];



function initTagsInput() {

  const addLocBtn = document.getElementById("addLocationBtn");

  const locInput = document.getElementById("customLocationInput");

  if (addLocBtn && locInput) {

    addLocBtn.addEventListener("click", () => {

      const val = locInput.value.trim();

      if (val && !selectedLocations.includes(val)) {

        selectedLocations.push(val);

        renderLocationTags(selectedLocations);

        locInput.value = "";

      }

    });

    locInput.addEventListener("keypress", e => {

      if (e.key === "Enter") {

        e.preventDefault();

        addLocBtn.click();

      }

    });

  }



  const addRoleBtn = document.getElementById("addRoleBtn");

  const roleInput = document.getElementById("customRoleInput");

  if (addRoleBtn && roleInput) {

    addRoleBtn.addEventListener("click", () => {

      const val = roleInput.value.trim();

      if (val && !selectedRoles.includes(val)) {

        selectedRoles.push(val);

        renderRoleTags(selectedRoles);

        roleInput.value = "";

      }

    });

    roleInput.addEventListener("keypress", e => {

      if (e.key === "Enter") {

        e.preventDefault();

        addRoleBtn.click();

      }

    });

  }



  // Save Settings Form Button

  const saveProfileBtn = document.getElementById("saveProfileBtn");

  if (saveProfileBtn) {

    saveProfileBtn.addEventListener("click", saveAllSettings);

  }



  const saveEngineBtn = document.getElementById("saveEngineBtn");

  if (saveEngineBtn) {

    saveEngineBtn.addEventListener("click", saveAllSettings);

  }

}



function renderLocationTags(locs) {

  selectedLocations = [...locs];

  const container = document.getElementById("locationTagsContainer");

  if (!container) return;



  container.innerHTML = selectedLocations.map(loc => `

    <span class="tag-pill active">

      ${escapeHtml(loc)}

      <span class="remove-tag" onclick="removeLocation('${escapeHtml(loc)}')">×</span>

    </span>

  `).join("");

}



window.removeLocation = function (loc) {

  selectedLocations = selectedLocations.filter(l => l !== loc);

  renderLocationTags(selectedLocations);

};



function renderRoleTags(roles) {

  selectedRoles = [...roles];

  const container = document.getElementById("roleTagsContainer");

  if (!container) return;



  container.innerHTML = selectedRoles.map(r => `

    <span class="tag-pill active">

      ${escapeHtml(r)}

      <span class="remove-tag" onclick="removeRole('${escapeHtml(r)}')">×</span>

    </span>

  `).join("");

}



window.removeRole = function (role) {

  selectedRoles = selectedRoles.filter(r => r !== role);

  renderRoleTags(selectedRoles);

};



// Save All Settings

async function saveAllSettings() {

  const payload = {

    candidate: {

      name: getVal("candName"),

      email: getVal("candEmail"),

      phone: getVal("candPhone"),

      experience_years: parseFloat(getVal("candExpSlider")) || 0,

      skills: currentExtractedSkills,

      preferred_locations: selectedLocations,

      preferred_salary_lpa: parseFloat(getVal("candExpectedSalary")) || 12.0,

      current_salary_lpa: parseFloat(getVal("candCurrentSalary")) || 6.5,

      min_salary_lpa: parseFloat(getVal("candMinSalary")) || 10.0,

      currency: "INR",

      notice_period_days: parseInt(getVal("candNotice"), 10) || 15,

      target_roles: selectedRoles,

      portfolio_url: getVal("candPortfolio"),

      linkedin_url: getVal("candLinkedin"),

      github_url: getVal("candGithub")

    },

    search: {

      keywords: selectedRoles,

      locations: selectedLocations,

      experience_years: parseFloat(getVal("candExpSlider")) || 0

    },

    filters: {

      experience_min: parseFloat(getVal("filterExpMinSlider")) || 0,

      experience_max: parseFloat(getVal("filterExpMaxSlider")) || 99,

      strict_experience_match: getChecked("checkStrictExp"),

      include_entry_level_0_to_2: getChecked("checkFresher"),

      strict_domain_match: true,

      target_domains: selectedRoles,

      target_skills: currentExtractedSkills,

      prioritize_remote: getChecked("checkPrioritizeRemote"),

      strict_location_match: getChecked("checkStrictLocation"),

      max_job_age_days: parseInt(getVal("maxJobAgeDays"), 10) || 30,

      min_relevance_score: parseInt(getVal("minScoreSlider"), 10) || 75,

      max_pages_per_run: parseInt(getVal("maxPagesRun"), 10) || 2,

      max_applications_per_run: parseInt(getVal("maxAppsRun"), 10) || 20

    },

    delays: {

      min_delay_sec: parseFloat(getVal("minDelaySlider")) || 3.5,

      max_delay_sec: parseFloat(getVal("maxDelaySlider")) || 7.0

    },

    execution: {

      headless: getChecked("execHeadless"),

      dry_run: getChecked("execDryRun"),

      interactive_approval: getChecked("execApproval")

    },

    llm: {

      model: getVal("llmModelSelect"),

      temperature: 0.1,

      max_retries: 3

    }

  };



  try {

    const res = await fetch("/api/config", {

      method: "POST",

      headers: { "Content-Type": "application/json" },

      body: JSON.stringify(payload)

    });

    const data = await res.json();

    if (data.success) {

      showToast("Profile & automation settings saved!", "success");

      return true;

    } else {

      showToast("Error saving settings.", "error");

      return false;

    }

  } catch (err) {

    showToast(`Error: ${err.message}`, "error");

    return false;

  }

}



// Platforms Switchboard

function updatePlatformsUI() {

  const container = document.getElementById("platformsGrid");

  if (!container || !state.platforms.length) return;



  const connectedCount = state.platforms.filter(p => p.connected).length;

  const totalCount = state.platforms.length;



  const counterBadge = document.getElementById("platformsConnectedCounter");

  if (counterBadge) {

    counterBadge.textContent = `${connectedCount} of ${totalCount} Connected`;

    counterBadge.className = connectedCount > 0 ? "status-pill status-applied" : "status-pill status-skipped";

  }



  const navBadge = document.getElementById("navPlatformBadge");

  if (navBadge) {

    navBadge.textContent = `${connectedCount}/${totalCount} Ready`;

  }



  container.innerHTML = state.platforms.map(p => {

    const connClass = p.connected ? "connected" : "disconnected";

    const connText = p.connected ? `Connected (${Math.round(p.sessionSize / 1024)} KB)` : "Login Required";



    return `

      <div class="platform-card">

        <div class="platform-top">

          <div class="platform-brand">

            <div class="platform-logo-box">${p.displayName.charAt(0)}</div>

            <div>

              <div class="platform-name">${escapeHtml(p.displayName)}</div>

              <div class="session-badge ${connClass}">${connText}</div>

            </div>

          </div>

        </div>

        <div class="platform-actions">

          <button class="btn btn-secondary btn-sm" style="flex:1;" onclick="launchPlatformLogin('${p.code}')">

            🔑 Launch Login

          </button>

          <button class="btn btn-danger btn-sm" onclick="resetPlatformSession('${p.code}')" title="Reset Session">

            ↺

          </button>

        </div>

      </div>

    `;

  }).join("");

}



window.launchPlatformLogin = async function (platform) {

  showToast(`Opening visible login browser for ${platform.toUpperCase()}...`, "info");

  try {

    const res = await fetch(`/api/platforms/login/${platform}`, { method: "POST" });

    const data = await res.json();

    if (data.success) {

      showToast(data.message, "success");

    } else {

      showToast(data.detail || "Login trigger failed", "error");

    }

  } catch (err) {

    showToast(`Error: ${err.message}`, "error");

  }

};



window.resetPlatformSession = async function (platform) {

  if (!confirm(`Reset session credentials for ${platform}?`)) return;

  try {

    const res = await fetch(`/api/platforms/reset/${platform}`, { method: "POST" });

    const data = await res.json();

    showToast(data.message, "info");

    loadSystemStatus();

  } catch (err) {

    showToast(`Error: ${err.message}`, "error");

  }

};



// Control Deck & Execution

function initControlDeck() {

  const btnRunAll = document.getElementById("btnRunAll");

  const btnScrape = document.getElementById("btnScrape");

  const btnRank = document.getElementById("btnRank");

  const btnApply = document.getElementById("btnApply");

  const btnStop = document.getElementById("btnStopAgent");

  const btnClearLogs = document.getElementById("btnClearLogs");

  const chkAutoScroll = document.getElementById("chkAutoScroll");



  if (btnRunAll) btnRunAll.addEventListener("click", () => triggerAgentAction("run"));

  if (btnScrape) btnScrape.addEventListener("click", () => triggerAgentAction("scrape"));

  if (btnRank) btnRank.addEventListener("click", () => triggerAgentAction("rank"));

  if (btnApply) btnApply.addEventListener("click", () => triggerAgentAction("apply"));



  if (btnStop) {

    btnStop.addEventListener("click", async () => {

      try {

        const res = await fetch("/api/agent/stop", { method: "POST" });

        const data = await res.json();

        showToast(data.message, "info");

        loadSystemStatus();

      } catch (err) {

        showToast(`Stop error: ${err.message}`, "error");

      }

    });

  }



  if (btnClearLogs) {

    btnClearLogs.addEventListener("click", () => {

      const tb = document.getElementById("terminalLogsBody");

      if (tb) tb.innerHTML = "<div class='log-line'>Console cleared.</div>";

    });

  }



  if (chkAutoScroll) {

    chkAutoScroll.addEventListener("change", e => {

      state.autoScrollLogs = e.target.checked;

    });

  }



  // Master Agent 24/7 Daemon Controls

  const btnStartDaemon = document.getElementById("btnStartMasterDaemon");

  const btnStopDaemon = document.getElementById("btnStopMasterDaemon");

  const btnTriggerNow = document.getElementById("btnTriggerCycleNow");



  if (btnStartDaemon) {

    btnStartDaemon.addEventListener("click", async () => {

      showToast("Starting 24/7 Master Agent Daemon...", "info");

      try {

        const res = await fetch("/api/scheduler/start", { method: "POST" });

        const data = await res.json();

        showToast(data.message, "success");

        loadSystemStatus();

        startLogStream();

      } catch (err) {

        showToast(`Error: ${err.message}`, "error");

      }

    });

  }



  if (btnStopDaemon) {

    btnStopDaemon.addEventListener("click", async () => {

      try {

        const res = await fetch("/api/scheduler/stop", { method: "POST" });

        const data = await res.json();

        showToast(data.message, "info");

        loadSystemStatus();

      } catch (err) {

        showToast(`Error: ${err.message}`, "error");

      }

    });

  }



  if (btnTriggerNow) {

    btnTriggerNow.addEventListener("click", async () => {

      showToast("Triggering full Master Agent cycle immediately...", "info");

      try {

        const res = await fetch("/api/scheduler/trigger", { method: "POST" });

        const data = await res.json();

        showToast(data.message, "success");

        loadSystemStatus();

        startLogStream();

      } catch (err) {

        showToast(`Error: ${err.message}`, "error");

      }

    });

  }

}



async function triggerAgentAction(action) {

  // Pre-execution quota guard

  const isDry = getChecked("execDryRun");

  if ((action === "run" || action === "apply") && !isDry) {

    if (state.subscription && state.subscription.isQuotaExceeded) {

      showToast("Monthly application quota reached. Please upgrade or activate a license key.", "error");

      openSubscriptionModal();

      return;

    }

  }



  showToast(`Initiating agent action: ${action.toUpperCase()}...`, "info");

  try {

    const res = await fetch("/api/agent/run", {

      method: "POST",

      headers: { "Content-Type": "application/json" },

      body: JSON.stringify({ action, dry_run: isDry })

    });

    const data = await res.json();

    if (data.success) {

      const actionMsg = (action === "apply" || action === "run")

        ? "🚀 Agent active! Opening browser window on your screen to apply platform-by-platform..."

        : data.message;

      showToast(actionMsg, "success");

      loadSystemStatus();

      startLogStream();

      const consoleEl = document.querySelector(".terminal-deck");

      if (consoleEl) {

        consoleEl.scrollIntoView({ behavior: "smooth", block: "nearest" });

      }

    } else {

      showToast(data.detail || "Action failed to start", "error");

    }

  } catch (err) {

    showToast(`Launch failed: ${err.message}`, "error");

  }

}



function startLogStream() {

  if (state.logInterval) return;

  fetchLogs();

  state.logInterval = setInterval(fetchLogs, 2500);

}



function stopLogStream() {

  if (state.logInterval && !state.engineStatus.isRunning) {

    clearInterval(state.logInterval);

    state.logInterval = null;

  }

}



async function fetchLogs() {

  try {

    const res = await fetch("/api/agent/logs?lines=120");

    if (!res.ok) return;

    const data = await res.json();

    renderLogs(data.logs || []);

  } catch (err) {

    console.warn("Log fetch error:", err);

  }

}



function renderLogs(lines) {

  const terminal = document.getElementById("terminalLogsBody");

  if (!terminal) return;



  terminal.innerHTML = lines.map(line => {

    let css = "log-line";

    if (line.includes("[ERROR]")) css += " log-error";

    else if (line.includes("[WARNING]")) css += " log-warning";

    else if (line.includes("[OK]") || line.includes("successfully")) css += " log-success";

    else if (line.includes("==") || line.includes("---")) css += " log-platform";

    else css += " log-info";



    return `<div class="${css}">${escapeHtml(line)}</div>`;

  }).join("");



  if (state.autoScrollLogs) {

    terminal.scrollTop = terminal.scrollHeight;

  }

}



// Dashboard KPIs

async function loadDashboardStats() {

  try {

    const res = await fetch("/api/stats");

    if (!res.ok) return;

    const stats = await res.json();

    state.stats = stats;



    setValText("statTotalJobs", stats.total || 0);

    setValText("statAppliedJobs", stats.statusCounts?.applied || 0);

    setValText("statScoredJobs", (stats.statusCounts?.scored || 0) + (stats.statusCounts?.applied || 0));

    setValText("statRedirects", stats.statusCounts?.["external redirect"] || 0);

    setValText("statAvgScore", `${stats.avgScore || 0}%`);

    setValText("navTotalJobsCount", `${stats.total || 0} Jobs Tracked`);

  } catch (err) {

    console.warn("Stats fetch failed:", err);

  }

}



// Jobs Table & Tracker

function initJobsTable() {

  const searchInput = document.getElementById("jobSearchInput");

  const platformSelect = document.getElementById("filterPlatform");

  const statusSelect = document.getElementById("filterStatus");

  const minScoreInput = document.getElementById("filterScoreMin");

  const btnPrev = document.getElementById("btnPagePrev");

  const btnNext = document.getElementById("btnPageNext");



  if (searchInput) {

    let debounce;

    searchInput.addEventListener("input", e => {

      clearTimeout(debounce);

      debounce = setTimeout(() => {

        state.jobs.filters.search = e.target.value;

        state.jobs.page = 1;

        loadJobs();

      }, 350);

    });

  }



  if (platformSelect) {

    platformSelect.addEventListener("change", e => {

      state.jobs.filters.platform = e.target.value;

      state.jobs.page = 1;

      loadJobs();

    });

  }



  if (statusSelect) {

    statusSelect.addEventListener("change", e => {

      state.jobs.filters.status = e.target.value;

      state.jobs.page = 1;

      loadJobs();

    });

  }



  if (minScoreInput) {

    minScoreInput.addEventListener("input", e => {

      state.jobs.filters.minScore = parseInt(e.target.value, 10) || 0;

      state.jobs.page = 1;

      loadJobs();

    });

  }



  if (btnPrev) {

    btnPrev.addEventListener("click", () => {

      if (state.jobs.page > 1) {

        state.jobs.page--;

        loadJobs();

      }

    });

  }



  if (btnNext) {

    btnNext.addEventListener("click", () => {

      if (state.jobs.page < state.jobs.totalPages) {

        state.jobs.page++;

        loadJobs();

      }

    });

  }



  // Modal Dismissal

  const modal = document.getElementById("jobModal");

  const closeBtn = document.getElementById("modalCloseBtn");

  if (modal && closeBtn) {

    closeBtn.addEventListener("click", () => modal.classList.remove("open"));

    modal.addEventListener("click", e => {

      if (e.target === modal) modal.classList.remove("open");

    });



    document.addEventListener("keydown", e => {

      if (e.key === "Escape") {

        modal.classList.remove("open");

        const subModal = document.getElementById("subscriptionModal");

        if (subModal) subModal.classList.remove("open");

      }

    });



    const subModal = document.getElementById("subscriptionModal");

    if (subModal) {

      subModal.addEventListener("click", e => {

        if (e.target === subModal) closeSubscriptionModal();

      });

    }

  }

}



async function loadJobs() {

  const { page, pageSize, filters } = state.jobs;

  const params = new URLSearchParams({

    page: page.toString(),

    page_size: pageSize.toString(),

    platform: filters.platform,

    status: filters.status

  });



  if (filters.minScore > 0) params.append("min_score", filters.minScore.toString());

  if (filters.search) params.append("search", filters.search);



  try {

    const res = await fetch(`/api/jobs?${params.toString()}`);

    if (!res.ok) return;

    const data = await res.json();



    state.jobs.items = data.jobs || [];

    state.jobs.total = data.total;

    state.jobs.totalPages = data.totalPages;



    renderJobsTable();

    updatePaginationUI();

  } catch (err) {

    console.error("Jobs load failed:", err);

  }

}



function renderJobsTable() {

  const tbody = document.getElementById("jobsTableBody");

  if (!tbody) return;



  if (state.jobs.items.length === 0) {

    tbody.innerHTML = `<tr><td colspan="8" style="text-align:center; padding:32px; color:var(--text-muted);">No job listings matching your filter criteria.</td></tr>`;

    return;

  }



  tbody.innerHTML = state.jobs.items.map(job => {

    const score = job.relevance_score;

    let scoreClass = "score-low";

    if (score >= 85) scoreClass = "score-high";

    else if (score >= 70) scoreClass = "score-medium";



    const scoreDisplay = score !== null ? `${score}%` : "—";

    const statusClass = `status-${(job.status || "scraped").toLowerCase().replace(/\s+/g, "-")}`;

    const dateDisplay = job.applied_at || job.posted_date || "Recent";



    return `

      <tr>

        <td style="font-family:monospace; color:var(--text-muted); font-size:12px;">#${job.id}</td>

        <td>

          <span style="font-weight:700; color:var(--brand-primary); text-transform:uppercase; font-size:11.5px;">

            ${escapeHtml(job.platform || "naukri")}

          </span>

        </td>

        <td>

          <div style="font-weight:700; color:#fff;">${escapeHtml(job.title || "Untitled")}</div>

          <div style="font-size:12px; color:var(--text-secondary);">${escapeHtml(job.company || "Unknown Company")}</div>

        </td>

        <td>

          <div style="font-size:12px; color:#cbd5e1;">${escapeHtml(job.location || "Remote")}</div>

          <div style="font-size:11.5px; color:var(--text-muted);">${escapeHtml(job.experience || "Unspecified")}</div>

        </td>

        <td>

          <span class="score-badge ${scoreClass}">${scoreDisplay}</span>

        </td>

        <td>

          <span class="status-pill ${statusClass}">${escapeHtml(job.status || "scraped")}</span>

        </td>

        <td style="font-size:12px; color:var(--text-muted); white-space:nowrap;">

          ${escapeHtml(dateDisplay.split(" ")[0])}

        </td>

        <td>

          <button class="btn btn-secondary btn-sm" onclick="viewJobDetails(${job.id})">

            Details

          </button>

        </td>

      </tr>

    `;

  }).join("");

}



function updatePaginationUI() {

  setValText("pageInfoText", `Page ${state.jobs.page} of ${state.jobs.totalPages} (${state.jobs.total} jobs)`);



  const btnPrev = document.getElementById("btnPagePrev");

  const btnNext = document.getElementById("btnPageNext");

  if (btnPrev) btnPrev.disabled = state.jobs.page <= 1;

  if (btnNext) btnNext.disabled = state.jobs.page >= state.jobs.totalPages;

}



// Job Details Modal

window.viewJobDetails = async function (jobId) {

  try {

    const res = await fetch(`/api/jobs/${jobId}`);

    if (!res.ok) return;

    const job = await res.json();



    document.getElementById("modalJobTitle").textContent = job.title || "Job Details";

    document.getElementById("modalJobCompany").textContent = `${job.company} • ${job.platform.toUpperCase()} • ${job.location}`;



    const scoreBadge = document.getElementById("modalFitScore");

    if (scoreBadge) {

      scoreBadge.textContent = job.relevance_score ? `Fit Score: ${job.relevance_score}/100` : "Fit Score: Unscored";

    }



    const rationale = document.getElementById("modalRationale");

    if (rationale) rationale.textContent = job.justification || "No fit justification recorded.";



    const desc = document.getElementById("modalDescription");

    if (desc) desc.textContent = job.description || "No job description text cached.";



    const urlBtn = document.getElementById("modalJobLink");

    if (urlBtn) urlBtn.href = job.url;



    // Screening QA section

    const qaBox = document.getElementById("modalQABox");

    if (qaBox) {

      if (job.screening_qa) {

        qaBox.style.display = "block";

        document.getElementById("modalQAContent").textContent = typeof job.screening_qa === "object" ? JSON.stringify(job.screening_qa, null, 2) : job.screening_qa;

      } else {

        qaBox.style.display = "none";

      }

    }



    // Screenshot section

    const ssBox = document.getElementById("modalScreenshotBox");

    const ssImg = document.getElementById("modalScreenshotImg");

    if (ssBox && ssImg) {

      if (job.screenshot_url) {

        ssBox.style.display = "block";

        ssImg.src = job.screenshot_url;

      } else {

        ssBox.style.display = "none";

      }

    }



    document.getElementById("jobModal").classList.add("open");

  } catch (err) {

    showToast(`Failed to load details: ${err}`, "error");

  }

};



// Utilities

function setVal(id, val) {

  const el = document.getElementById(id);

  if (el) el.value = val;

}



function getVal(id) {

  const el = document.getElementById(id);

  return el ? el.value : "";

}



function setValText(id, text) {

  const el = document.getElementById(id);

  if (el) el.textContent = text;

}



function setChecked(id, checked) {

  const el = document.getElementById(id);

  if (el) el.checked = checked;

}



function getChecked(id) {

  const el = document.getElementById(id);

  return el ? el.checked : false;

}



function escapeHtml(str) {

  if (!str) return "";

  return String(str)

    .replace(/&/g, "&amp;")

    .replace(/</g, "&lt;")

    .replace(/>/g, "&gt;")

    .replace(/"/g, "&quot;")

    .replace(/'/g, "&#039;");

}



// ==============================================================================

// Subscription & License Controller

// ==============================================================================



async function loadSubscriptionStatus() {

  try {

    const res = await fetch("/api/subscription/status");

    if (!res.ok) return;

    const data = await res.json();

    state.subscription = data.subscription;

    state.availablePlans = data.availablePlans || [];

    updateSubscriptionUI(state.subscription, state.availablePlans);

    checkQuotaAlert();

  } catch (err) {

    console.warn("Subscription status fetch error:", err);

  }

}



function updateSubscriptionUI(sub, plans = null) {

  if (!sub) return;

  state.subscription = sub;



  const isPro = Boolean(sub.isPro);

  const usedToday = sub.usedToday !== undefined ? Number(sub.usedToday) : Number(sub.applicationsUsed || 0);

  const remainingToday = sub.remainingToday !== undefined ? sub.remainingToday : (isPro ? "Unlimited" : Math.max(0, 10 - usedToday));

  const isQuotaExceeded = !isPro && (usedToday >= 10);



  // 1. Tier Body Classes & Theme State

  if (isPro) {

    document.body.classList.add("user-tier-pro");

    document.body.classList.remove("user-tier-free");

  } else {

    document.body.classList.add("user-tier-free");

    document.body.classList.remove("user-tier-pro");

  }



  // 2. Navbar Live Badge & Upgrade CTA

  const planPill = document.getElementById("navPlanPill");

  const quotaBar = document.getElementById("navQuotaBar");

  const quotaText = document.getElementById("navQuotaText");

  const btnNavUpgrade = document.getElementById("btnNavbarUpgradePro");



  if (planPill) {

    if (isPro) {

      planPill.innerHTML = "👑 PRO MEMBER (Unlimited)";

      planPill.className = "status-badge";

      planPill.style.background = "linear-gradient(135deg, rgba(234, 179, 8, 0.25) 0%, rgba(168, 85, 247, 0.25) 100%)";

      planPill.style.borderColor = "#eab308";

      planPill.style.color = "#fde047";

      planPill.style.boxShadow = "0 0 12px rgba(234, 179, 8, 0.35)";

    } else {

      planPill.innerHTML = "🌱 Free Plan (10 apps/day)";

      planPill.className = "status-badge";

      planPill.style.background = "rgba(16, 185, 129, 0.15)";

      planPill.style.borderColor = "#10b981";

      planPill.style.color = "#34d399";

      planPill.style.boxShadow = "none";

    }

  }



  // Navbar Upgrade Button: Visible for both Free and Pro (shows status / manage)

  if (btnNavUpgrade) {

    btnNavUpgrade.style.display = "inline-flex";

    if (isPro) {

      btnNavUpgrade.innerHTML = "👑 Pro Active (Manage)";

      btnNavUpgrade.title = "Manage Pro Subscription & Daily Limits";

      btnNavUpgrade.onclick = () => openSubscriptionModal();

    } else {

      btnNavUpgrade.innerHTML = "⚡ Upgrade to Pro (₹1)";

      btnNavUpgrade.title = "Upgrade to Pro Unlimited for ₹1.00";

      btnNavUpgrade.onclick = () => openProUpgradeModal();

    }

  }



  // Live Quota Progress Bar

  if (quotaBar && quotaText) {

    if (isPro) {

      quotaBar.style.width = "100%";

      quotaBar.style.background = "linear-gradient(90deg, #6366f1 0%, #38bdf8 100%)";

      quotaText.textContent = "♾️ Unlimited Applications";

    } else {

      const pct = Math.min(100, Math.max(0, Math.round((usedToday / 10) * 100)));

      quotaBar.style.width = `${pct}%`;

      if (isQuotaExceeded) {

        quotaBar.style.background = "var(--accent-rose)";

        quotaText.textContent = "10 / 10 Used Today (Daily Limit Reached)";

      } else if (pct >= 80) {

        quotaBar.style.background = "var(--accent-amber)";

        quotaText.textContent = `${usedToday} / 10 Used Today (${remainingToday} Left)`;

      } else {

        quotaBar.style.background = "var(--accent-emerald)";

        quotaText.textContent = `${usedToday} / 10 Used Today (${remainingToday} Left)`;

      }

    }

  }



  // 3. Tab 3 & Global Quota Alert Banners

  const globalWarningBanner = document.getElementById("quotaWarningBanner");

  const tab3WarningBanner = document.getElementById("tab3QuotaWarning");



  if (isPro) {

    if (globalWarningBanner) globalWarningBanner.style.display = "none";

    if (tab3WarningBanner) tab3WarningBanner.classList.remove("visible");

  } else {

    if (isQuotaExceeded) {

      if (globalWarningBanner) {

        globalWarningBanner.style.display = "block";

        const wTitle = document.getElementById("quotaWarningTitle");

        const wText = document.getElementById("quotaWarningText");

        if (wTitle) wTitle.textContent = "Free Plan Limit: 10 Applications Reached Today";

        if (wText) wText.textContent = `The agent has safely stopped applying after reaching the Free tier limit of 10 jobs today. It resets tomorrow (${sub.nextResetTime || 'midnight IST'}). Upgrade to Pro for unlimited autonomous applications and hourly background runs!`;

      }

      if (tab3WarningBanner) tab3WarningBanner.classList.add("visible");

    } else {

      if (globalWarningBanner) globalWarningBanner.style.display = "none";

      if (tab3WarningBanner) tab3WarningBanner.classList.remove("visible");

    }

  }



  // 4. Automation Daemon Schedule Display (Hourly for Pro vs 24h for Free)

  const daemonIntervalText = document.getElementById("daemonIntervalText");

  const masterDaemonSubText = document.getElementById("masterDaemonSubText");



  if (isPro) {

    if (daemonIntervalText) daemonIntervalText.textContent = "Every 1 Hour (Continuous 24x7)";

    if (masterDaemonSubText) {

      masterDaemonSubText.innerHTML = "⚡ <strong>Pro Mode:</strong> Continuous automated hourly pipeline (Scrape ➔ Groq LLM Score ➔ Stealth Apply ➔ Excel Tracking).";

    }

  } else {

    if (daemonIntervalText) daemonIntervalText.textContent = "Once Every 24 Hours (Free)";

    if (masterDaemonSubText) {

      masterDaemonSubText.innerHTML = "🌱 <strong>Free Mode:</strong> Automated daily cycle (runs once every 24 hours, max 10 jobs/day). <em>Upgrade to Pro for hourly execution.</em>";

    }

  }



  // 5. Subscription Modal Details

  const modalBadge = document.getElementById("subCurrentPlanBadge");

  const modalNumbers = document.getElementById("subQuotaNumbers");

  const modalMeterFill = document.getElementById("subMeterFill");

  const modalRemaining = document.getElementById("subRemainingText");

  const modalPercent = document.getElementById("subPercentText");

  const modalMaskedKey = document.getElementById("subMaskedKey");

  const modalExpiry = document.getElementById("subExpiryDate");



  if (modalBadge) modalBadge.textContent = isPro ? "👑 Pro Tier (Unlimited)" : "🌱 Free Plan (10 apps/day)";

  if (modalNumbers) {

    modalNumbers.textContent = isPro

      ? `${usedToday} Used Today (♾️ Unlimited)`

      : `${usedToday} / 10 Used Today`;

  }



  if (modalMeterFill) {

    if (isPro) {

      modalMeterFill.style.width = "100%";

      modalMeterFill.style.background = "linear-gradient(90deg, #6366f1 0%, #a855f7 100%)";

    } else {

      const pct = Math.min(100, Math.max(0, Math.round((usedToday / 10) * 100)));

      modalMeterFill.style.width = `${pct}%`;

      modalMeterFill.style.background = isQuotaExceeded

        ? "linear-gradient(90deg, #f43f5e 0%, #fb7185 100%)"

        : (pct >= 80 ? "linear-gradient(90deg, #f59e0b 0%, #fbbf24 100%)" : "linear-gradient(90deg, #10b981 0%, #06b6d4 100%)");

    }

  }



  if (modalRemaining) {

    modalRemaining.textContent = isPro

      ? "♾️ Unlimited applications authorized"

      : `${remainingToday} applications remaining today (resets daily)`;

  }

  if (modalPercent) {

    modalPercent.textContent = isPro ? "Unlimited Pro Tier" : `${Math.round((usedToday / 10) * 100)}% utilized today`;

  }



  if (modalMaskedKey) {

    modalMaskedKey.textContent = sub.licenseKeyMasked || (isPro ? "PRO-VERIFIED-ACTIVATED" : "None (Free Tier)");

  }

  if (modalExpiry) {

    modalExpiry.textContent = isPro ? "Active Pro Membership" : `Next daily reset: ${sub.nextResetTime || '00:00 IST'}`;

  }



  // 6. Render Available Plans Grid

  const plansToRender = plans || state.availablePlans;

  if (plansToRender && plansToRender.length) {

    renderSubscriptionPlansGrid(plansToRender, isPro ? "pro" : "free");

  }

}



function renderSubscriptionPlansGrid(plans, currentPlanName) {

  const container = document.getElementById("subscriptionPlansGrid");

  if (!container) return;



  const activeName = (currentPlanName || "").toLowerCase();



  container.innerHTML = plans.map(p => {

    const isCurrent = activeName.includes(p.id) || activeName.includes(p.name.toLowerCase());

    const isPro = p.id === "pro";



    return `

      <div class="plan-card ${isCurrent ? 'active' : ''}">

        ${isCurrent ? '<span class="plan-card-tag" style="background:var(--accent-emerald);">Current Active</span>' : (isPro ? '<span class="plan-card-tag">Most Popular</span>' : '')}

        <div>

          <div class="plan-card-title">${escapeHtml(p.name)}</div>

          <div class="plan-price">${escapeHtml(p.price)}</div>

          <div style="font-size:11px; color:var(--text-muted); margin-bottom:10px;">${escapeHtml(p.description)}</div>

          <ul class="plan-features">

            ${(p.features || []).map(f => `<li>${escapeHtml(f)}</li>`).join("")}

          </ul>

        </div>

        <div>

          ${isCurrent

        ? '<button class="btn btn-secondary btn-sm" style="width:100%; opacity:0.8;" disabled>Active Plan</button>'

        : `<button class="btn btn-outline-gradient btn-sm" style="width:100%;" onclick="openKeyForPlan('${p.id}')">Select / Enter Key</button>`

      }

        </div>

      </div>

    `;

  }).join("");

}



// Modal Helpers & Activation Handlers

window.openSubscriptionModal = function () {

  const modal = document.getElementById("subscriptionModal");

  if (modal) {

    modal.classList.add("open");

    loadSubscriptionStatus();

  }

};



window.closeSubscriptionModal = function () {

  const modal = document.getElementById("subscriptionModal");

  if (modal) modal.classList.remove("open");

};



window.openKeyForPlan = function (planId) {

  const input = document.getElementById("licenseKeyInput");

  if (input) {

    if (planId === "starter") input.value = "DEV-STARTER-2026";

    else if (planId === "pro") input.value = "DEV-PRO-2026";

    else if (planId === "unlimited") input.value = "DEV-UNLIMITED-2026";

    input.focus();

  }

};



window.useTestKey = function (key) {

  const input = document.getElementById("licenseKeyInput");

  if (input) {

    input.value = key;

    input.focus();

  }

};



window.handleLicenseActivation = async function (e) {

  if (e) e.preventDefault();

  const input = document.getElementById("licenseKeyInput");

  const btn = document.getElementById("btnActivateLicense");

  if (!input) return;



  const key = input.value.trim();

  if (!key) {

    showToast("Please enter a license key.", "error");

    return;

  }



  if (btn) {

    btn.disabled = true;

    btn.textContent = "Verifying...";

  }



  try {

    const res = await fetch("/api/subscription/activate", {

      method: "POST",

      headers: { "Content-Type": "application/json" },

      body: JSON.stringify({ license_key: key })

    });

    const data = await res.json();

    if (res.ok && data.success) {

      showToast(data.message || "License activated successfully!", "success");

      updateSubscriptionUI(data.subscription);

      input.value = "";

    } else {

      showToast(data.detail || data.message || "License activation rejected.", "error");

    }

  } catch (err) {

    showToast(`Activation error: ${err.message}`, "error");

  } finally {

    if (btn) {

      btn.disabled = false;

      btn.textContent = "Activate License";

    }

  }

};



window.resetToTrial = async function () {

  if (!confirm("Reset subscription back to default Free Trial (10 applications)?")) return;

  try {

    const res = await fetch("/api/subscription/reset-trial", { method: "POST" });

    const data = await res.json();

    if (res.ok && data.success) {

      showToast(data.message, "info");

      updateSubscriptionUI(data.subscription);

    } else {

      showToast(data.detail || "Reset failed.", "error");

    }

  } catch (err) {

    showToast(`Error: ${err.message}`, "error");

  }

};



window.upgradeToProWithRazorpay = async function () {

  const btn = document.getElementById("btnModalPayPro") || document.getElementById("btnNavbarUpgradePro");

  if (btn) {

    btn.disabled = true;

    btn.textContent = "Creating Order...";

  }



  try {

    const res = await fetch("/api/payments/create-order", {

      method: "POST",

      headers: { "Content-Type": "application/json" },

      body: JSON.stringify({ plan_id: "pro" })

    });

    const data = await res.json();

    if (!res.ok || !data.success) {

      throw new Error(data.detail || data.message || "Failed to create payment order.");

    }



    const order = data.order;



    // Check if real Razorpay Checkout script is loaded and configured

    if (window.Razorpay && !order.is_mock) {

      const options = {

        key: order.key_id,

        amount: order.amount,

        currency: order.currency,

        name: "AutoApply AI",

        description: "Pro Tier Upgrade - Unlimited Applications",

        order_id: order.order_id,

        handler: async function (response) {

          showToast("Verifying payment signature with server...", "info");

          try {

            const vRes = await fetch("/api/payments/verify", {

              method: "POST",

              headers: { "Content-Type": "application/json" },

              body: JSON.stringify({

                razorpay_order_id: response.razorpay_order_id,

                razorpay_payment_id: response.razorpay_payment_id,

                razorpay_signature: response.razorpay_signature

              })

            });

            const vData = await vRes.json();

            if (vRes.ok && vData.success) {

              showToast("🎉 Payment verified! Pro Tier is now ACTIVE!", "success");

              loadSubscriptionStatus();

              loadDashboardStats();

            } else {

              showToast(vData.detail || "Payment verification failed.", "error");

            }

          } catch (e) {

            showToast(`Verification error: ${e.message}`, "error");

          }

        },

        prefill: {

          name: (state.subscription?.user?.displayName) || "AutoApply Candidate",

          email: (state.subscription?.user?.email) || "candidate@autoapply.ai",

          contact: "9876543210"

        },

        config: {

          display: {

            blocks: {

              upi_block: {

                name: "Pay using UPI / QR Code",

                instruments: [

                  {

                    method: "upi"

                  }

                ]

              },

              other_block: {

                name: "Cards / Netbanking / Wallets",

                instruments: [

                  {

                    method: "card"

                  },

                  {

                    method: "netbanking"

                  },

                  {

                    method: "wallet"

                  }

                ]

              }

            },

            sequence: [

              "block.upi_block",

              "block.other_block"

            ],

            preferences: {

              show_default_blocks: true

            }

          }

        },

        theme: {

          color: "#6366f1"

        }

      };

      const rzp = new window.Razorpay(options);

      rzp.open();

    } else {

      // Sandbox Mode: simulate verified server flow for testing ₹1 Pro upgrade

      const confirmMock = confirm(

        `[AutoApply AI Sandbox]\n\nRazorpay live keys not detected in .env.\n\nSimulate successful ₹1.00 Pro test payment for Order ${order.order_id}?`

      );

      if (confirmMock) {

        const mockPaymentId = `pay_sim_${Date.now()}`;

        const mockSig = `mock_sig_${order.order_id}_${mockPaymentId}`;

        const vRes = await fetch("/api/payments/verify", {

          method: "POST",

          headers: { "Content-Type": "application/json" },

          body: JSON.stringify({

            razorpay_order_id: order.order_id,

            razorpay_payment_id: mockPaymentId,

            razorpay_signature: mockSig

          })

        });

        const vData = await vRes.json();

        if (vRes.ok && vData.success) {

          showToast("🎉 Pro Tier activated successfully via verified receipt!", "success");

          loadSubscriptionStatus();

          loadDashboardStats();

        } else {

          showToast(vData.detail || "Verification failed.", "error");

        }

      }

    }

  } catch (err) {

    showToast(`Payment error: ${err.message}`, "error");

  } finally {

    if (btn) {

      btn.disabled = false;

      btn.textContent = "💳 Pay ₹1.00 & Upgrade";

    }

  }

};



// Dedicated Pro Plan Modal Helpers

window.openProUpgradeModal = function () {

  const modal = document.getElementById("proUpgradeModal");

  if (modal) {

    modal.classList.add("open");

  } else {

    openSubscriptionModal();

  }

};



window.closeProUpgradeModal = function () {

  const modal = document.getElementById("proUpgradeModal");

  if (modal) modal.classList.remove("open");

};


window.openProfileReviewModal = function () {
  const modal = document.getElementById("profileReviewModal");
  if (!modal) return;

  setValText("revCandName", getVal("candName") || "—");
  setValText("revCandEmail", getVal("candEmail") || "—");
  setValText("revCandPhone", getVal("candPhone") || "—");
  setValText("revCandExp", (getVal("candExpSlider") || "0") + " Yrs");
  setValText("revCandLinkedin", getVal("candLinkedin") || "—");
  setValText("revCandGithub", getVal("candGithub") || getVal("candPortfolio") || "—");

  const rolesCont = document.getElementById("revRolesContainer");
  if (rolesCont) {
    rolesCont.innerHTML = (selectedRoles || []).map(r => `<span class="tag-pill active" style="font-size:12px;">${escapeHtml(r)}</span>`).join("") || "<span style='color:var(--text-muted); font-size:12px;'>No roles added</span>";
  }

  const locsCont = document.getElementById("revLocationsContainer");
  if (locsCont) {
    locsCont.innerHTML = (selectedLocations || []).map(l => `<span class="tag-pill active" style="font-size:12px;">${escapeHtml(l)}</span>`).join("") || "<span style='color:var(--text-muted); font-size:12px;'>No locations added</span>";
  }

  setValText("revExpSalary", (getVal("candExpectedSalary") || "—") + " LPA");
  setValText("revCurSalary", (getVal("candCurrentSalary") || "—") + " LPA");
  setValText("revMinSalary", (getVal("candMinSalary") || "—") + " LPA");
  setValText("revNotice", (getVal("candNotice") || "0") + " Days");
  setValText("revFilterExpRange", `${getVal("filterExpMinSlider") || 0} - ${getVal("filterExpMaxSlider") || 99} Yrs`);
  setValText("revIncludeFresher", getChecked("checkFresher") ? "Yes (0-2 Yrs)" : "No");
  setValText("revStrictExp", getChecked("checkStrictExp") ? "Yes" : "No");
  setValText("revPrioritizeRemote", getChecked("checkPrioritizeRemote") ? "Yes (Top Priority)" : "Standard");

  const skillsCont = document.getElementById("revSkillsContainer");
  if (skillsCont) {
    const skills = (currentExtractedSkills && currentExtractedSkills.length) ? currentExtractedSkills : (state.config?.candidate?.skills || []);
    skillsCont.innerHTML = skills.map(s => `<span class="tag-pill active" style="font-size:12px;">${escapeHtml(s)}</span>`).join("") || "<span style='color:var(--text-muted); font-size:12px;'>No skills detected</span>";
  }

  const resumeText = document.getElementById("resumeTextArea")?.value || "";
  setValText("revResumeSnippet", resumeText ? (resumeText.length > 800 ? resumeText.substring(0, 800) + "\n... [Full content saved]" : resumeText) : "No resume plain text saved.");
  setValText("revTextLength", resumeText ? `${resumeText.length} characters (Saved permanently)` : "0 characters");

  modal.style.display = "flex";
  modal.classList.add("open");
};

window.closeProfileReviewModal = function () {
  const modal = document.getElementById("profileReviewModal");
  if (modal) {
    modal.style.display = "none";
    modal.classList.remove("open");
  }
};




// Quota warning alert checker and handler

async function checkQuotaAlert() {

  try {

    const res = await fetch("/api/quota/alert");

    if (!res.ok) return;

    const data = await res.json();

    const banner = document.getElementById("quotaWarningBanner");

    if (!banner) return;



    if (data.alert && data.alert.is_active) {

      const textEl = document.getElementById("quotaWarningText");

      if (textEl && data.alert.message) textEl.textContent = data.alert.message;

      banner.style.display = "block";

    } else if (state.subscription && !state.subscription.isPro && (state.subscription.usedToday >= 10 || state.subscription.isQuotaExceeded)) {

      banner.style.display = "block";

    } else {

      banner.style.display = "none";

    }

  } catch (e) {

    console.debug("Quota alert error:", e);

  }

}



window.dismissQuotaWarning = async function () {

  const banner = document.getElementById("quotaWarningBanner");

  if (banner) banner.style.display = "none";

  try {

    await fetch("/api/quota/alert/dismiss", { method: "POST" });

  } catch (e) { }

};



// Auto-trigger Pro Plan modal immediately if navigated with ?checkout=pro or selected on landing

function handleImmediateProTrigger() {

  const isCheckoutPro = window.location.search.includes("checkout=pro") || sessionStorage.getItem("autoapply_selected_plan") === "pro";

  if (isCheckoutPro) {

    sessionStorage.removeItem("autoapply_selected_plan");

    openProUpgradeModal();

    showToast("Selected Pro Plan. Upgrade to unlock unlimited autonomous applications!", "info");

  }

}



if (document.readyState === "loading") {

  document.addEventListener("DOMContentLoaded", handleImmediateProTrigger);

} else {

  handleImmediateProTrigger();

}



