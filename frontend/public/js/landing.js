/**

 * AutoApply AI - Public SaaS Landing Page Controller

 * Handles interactive product demonstrations, FAQ accordions, tutorial tabs, and plan selection.

 */



document.addEventListener("DOMContentLoaded", () => {

  initTutorialTabs();

  initFaqAccordion();

  initHeroPreviewSimulation();

  initPlanSelectors();

});



// Tutorial Tabs Controller

function initTutorialTabs() {

  const tabs = document.querySelectorAll(".tut-tab-btn");

  const contents = document.querySelectorAll(".tut-content-card");



  tabs.forEach(tab => {

    tab.addEventListener("click", () => {

      tabs.forEach(t => t.classList.remove("active"));

      contents.forEach(c => c.classList.remove("active"));



      tab.classList.add("active");

      const targetId = tab.getAttribute("data-target");

      const targetContent = document.getElementById(targetId);

      if (targetContent) {

        targetContent.classList.add("active");

      }

    });

  });

}



// FAQ Accordion

function initFaqAccordion() {

  const faqItems = document.querySelectorAll(".faq-item");

  faqItems.forEach(item => {

    const question = item.querySelector(".faq-question");

    if (question) {

      question.addEventListener("click", () => {

        const isOpen = item.classList.contains("open");

        // Close others

        faqItems.forEach(i => i.classList.remove("open"));

        if (!isOpen) {

          item.classList.add("open");

        }

      });

    }

  });

}



// Plan Selector & Account Creation Router

let currentAuthMode = "signup"; // "signup" or "signin"

let currentAuthPlan = "free";   // "free" or "pro"



function initPlanSelectors() {
  window.startApplyingFlow = async function() {
    try {
      const res = await fetch("/api/auth/me");
      if (res.ok) {
        const data = await res.json();
        if (data.authenticated && data.user) {
          window.location.href = "/";
          return;
        }
      }
    } catch (e) {}
    openAuthModal("signup", "free");
  };

  window.selectPlanAndProceed = function(planId) {
    openAuthModal("signup", planId);
  };



  window.openAuthModal = function(mode = "signup", planId = "free") {

    currentAuthMode = mode;

    currentAuthPlan = planId || "free";

    const modal = document.getElementById("authModal");

    if (!modal) return;

    modal.style.display = "flex";

    updateAuthModalUI();

  };



  window.closeAuthModal = function() {

    const modal = document.getElementById("authModal");

    if (modal) modal.style.display = "none";

    const errAlert = document.getElementById("authErrorAlert");

    if (errAlert) errAlert.style.display = "none";

  };



  window.switchAuthMode = function(mode) {

    currentAuthMode = mode;

    updateAuthModalUI();

  };



  window.toggleAuthMode = function() {

    currentAuthMode = currentAuthMode === "signup" ? "signin" : "signup";

    updateAuthModalUI();

  };



  window.handleAuthSubmit = async function(e) {

    e.preventDefault();

    const errAlert = document.getElementById("authErrorAlert");

    if (errAlert) errAlert.style.display = "none";



    const submitBtn = document.getElementById("authSubmitBtn");

    const originalText = submitBtn ? submitBtn.textContent : "";

    if (submitBtn) {

      submitBtn.disabled = true;

      submitBtn.textContent = "Processing...";

    }



    const email = (document.getElementById("authEmail")?.value || "").trim();

    const password = (document.getElementById("authPassword")?.value || "").trim();

    const name = (document.getElementById("authFullName")?.value || "").trim();



    try {

      const endpoint = currentAuthMode === "signup" ? "/api/auth/register" : "/api/auth/login";

      const payload = {

        email,

        password,

        plan: currentAuthPlan

      };

      if (currentAuthMode === "signup") {

        payload.name = name;

      }



      const res = await fetch(endpoint, {

        method: "POST",

        headers: { "Content-Type": "application/json" },

        body: JSON.stringify(payload)

      });

      const data = await res.json();



      if (!res.ok || !data.success) {

        throw new Error(data.detail || data.message || "Authentication failed.");

      }



      // Success redirect

      if (data.redirect) {
        window.location.href = data.redirect;
      } else if (currentAuthPlan === "pro" && data.requiresPayment) {
        window.location.href = "/checkout?plan=pro";
      } else {
        window.location.href = "/";
      }



    } catch (err) {

      if (errAlert) {

        errAlert.textContent = err.message;

        errAlert.style.display = "block";

      }

    } finally {

      if (submitBtn) {

        submitBtn.disabled = false;

        submitBtn.textContent = originalText;

      }

    }

  };



  function updateAuthModalUI() {

    const titleEl = document.getElementById("authModalTitle");

    const groupName = document.getElementById("groupFullName");

    const nameInput = document.getElementById("authFullName");

    const tabRegister = document.getElementById("tabBtnRegister");

    const tabLogin = document.getElementById("tabBtnLogin");

    const submitBtn = document.getElementById("authSubmitBtn");

    const hintEl = document.getElementById("authToggleHint");

    const toggleBtn = document.getElementById("authToggleBtn");

    const planBadge = document.getElementById("authPlanBadgeContainer");

    const planText = document.getElementById("authPlanBadgeText");

    const priceTag = document.getElementById("authPlanPriceTag");

    const errAlert = document.getElementById("authErrorAlert");

    if (errAlert) errAlert.style.display = "none";



    const isPro = currentAuthPlan === "pro";



    if (planBadge && planText && priceTag) {

      if (currentAuthMode === "signup") {

        planBadge.style.display = "flex";

        if (isPro) {

          planText.textContent = "Selected: ⚡ Pro Plan (Unlimited Applications & Hourly Daemon)";

          priceTag.textContent = "₹1.00 TEST";

          priceTag.style.background = "linear-gradient(135deg, #6366f1, #a855f7)";

        } else {

          planText.textContent = "Selected: 🆓 Free Plan (10 applications/day)";

          priceTag.textContent = "FREE";

          priceTag.style.background = "#22c55e";

        }

      } else {

        // In sign-in mode, plan is auto-retrieved from account

        planBadge.style.display = "none";

      }

    }



    if (currentAuthMode === "signup") {

      if (titleEl) titleEl.textContent = isPro ? "Create Account & Unlock Pro" : "Create Your Free Account";

      if (groupName) groupName.style.display = "block";

      if (nameInput) nameInput.required = true;

      if (tabRegister) {

        tabRegister.style.borderBottom = "2px solid var(--brand-primary)";

        tabRegister.style.color = "#fff";

      }

      if (tabLogin) {

        tabLogin.style.borderBottom = "2px solid transparent";

        tabLogin.style.color = "var(--text-muted)";

      }

      if (submitBtn) {

        submitBtn.textContent = isPro ? "Create Account & Proceed to Payment (₹1) ➔" : "Create Account & Start Free ➔";

      }

      if (hintEl) hintEl.textContent = "Already have an account?";

      if (toggleBtn) toggleBtn.textContent = "Sign In";

    } else {

      if (titleEl) titleEl.textContent = "Sign In to AutoApply AI";

      if (groupName) groupName.style.display = "none";

      if (nameInput) nameInput.required = false;

      if (tabRegister) {

        tabRegister.style.borderBottom = "2px solid transparent";

        tabRegister.style.color = "var(--text-muted)";

      }

      if (tabLogin) {

        tabLogin.style.borderBottom = "2px solid var(--brand-primary)";

        tabLogin.style.color = "#fff";

      }

      if (submitBtn) {

        submitBtn.textContent = "Sign In to Dashboard ➔";

      }

      if (hintEl) hintEl.textContent = "Don't have an account yet?";

      if (toggleBtn) toggleBtn.textContent = "Create Account";

    }

  }



  // Check URL query parameters for auto-opening modal

  if (window.location.search.includes("auth=signup")) {

    const plan = window.location.search.includes("plan=pro") ? "pro" : "free";

    openAuthModal("signup", plan);

  } else if (window.location.search.includes("auth=login") || window.location.search.includes("auth=signin")) {

    openAuthModal("signin");

  }



  window.scrollToSection = function(sectionId) {

    const el = document.getElementById(sectionId);

    if (el) {

      el.scrollIntoView({ behavior: "smooth" });

    }

  };

}



// Hero Interactive Live Simulation

function initHeroPreviewSimulation() {

  const scoreBadge = document.getElementById("heroScoreBadge");

  const consoleLog = document.getElementById("heroConsoleLog");

  if (!scoreBadge || !consoleLog) return;



  const mockLogs = [

    { text: "[OK] Verified session restored for Naukri.com", type: "p-log-success" },

    { text: "[AI] Analyzing job specs with Groq Qwen-3.8-27b...", type: "p-log-info" },

    { text: "[FIT] Score: 94/100 -> Senior AI/ML Engineer (Bengaluru)", type: "p-log-success" },

    { text: "[QA] Auto-answered screening question: 'Experience with PyTorch & LLMs: 2.5 Yrs'", type: "p-log" },

    { text: "[SUBMIT] Application dispatched with stealth human delay (4.2s)", type: "p-log-success" }

  ];



  let logIndex = 0;

  setInterval(() => {

    if (logIndex < mockLogs.length) {

      const log = mockLogs[logIndex];

      const div = document.createElement("div");

      div.className = log.type;

      div.textContent = log.text;

      consoleLog.appendChild(div);

      consoleLog.scrollTop = consoleLog.scrollHeight;

      logIndex++;

    } else {

      // Loop with clear

      setTimeout(() => {

        consoleLog.innerHTML = '<div class="p-log-info">[ENGINE] Monitoring 6 platform queues (Naukri, LinkedIn, Indeed, Shine, Foundit, Instahyre)...</div>';

        logIndex = 0;

      }, 4000);

    }

  }, 2200);

}

