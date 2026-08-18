/* main.js — theme toggle, reveal animations, small UX helpers */

(function () {
  "use strict";

  /* ---------- Dark mode ---------- */
  const root = document.documentElement;
  const THEME_KEY = "ipo-tracker-theme";

  function applyTheme(theme) {
    if (theme === "dark") {
      root.setAttribute("data-theme", "dark");
    } else {
      root.removeAttribute("data-theme");
    }
    document.querySelectorAll(".theme-icon").forEach((el) => {
      el.className = "theme-icon bi " + (theme === "dark" ? "bi-sun" : "bi-moon-stars");
    });
  }

  const stored = sessionStorage.getItem(THEME_KEY);
  if (stored) applyTheme(stored);

  document.addEventListener("click", (e) => {
    const toggle = e.target.closest(".theme-toggle");
    if (!toggle) return;
    const current = root.getAttribute("data-theme") === "dark" ? "dark" : "light";
    const next = current === "dark" ? "light" : "dark";
    applyTheme(next);
    sessionStorage.setItem(THEME_KEY, next);
  });

  /* ---------- Reveal-on-scroll ---------- */
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("fade-in-up");
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.1 }
  );
  document.querySelectorAll(".reveal").forEach((el) => observer.observe(el));

  /* ---------- Bootstrap tooltips ---------- */
  if (window.bootstrap) {
    document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach((el) => {
      new bootstrap.Tooltip(el);
    });
  }

  /* ---------- Auto-dismiss flash alerts ---------- */
  document.querySelectorAll(".alert-auto-dismiss").forEach((alertEl) => {
    setTimeout(() => {
      if (window.bootstrap) {
        const alert = bootstrap.Alert.getOrCreateInstance(alertEl);
        alert.close();
      }
    }, 4500);
  });

  /* ---------- Compare checkbox limiter (max 4) ---------- */
  const compareForm = document.getElementById("compare-select-form");
  if (compareForm) {
    const checkboxes = compareForm.querySelectorAll('input[type="checkbox"]');
    checkboxes.forEach((cb) => {
      cb.addEventListener("change", () => {
        const checked = compareForm.querySelectorAll('input[type="checkbox"]:checked');
        if (checked.length > 4) {
          cb.checked = false;
          alert("You can compare up to 4 IPOs at a time.");
        }
      });
    });
  }
  /* ---------- Filter form loading skeleton ---------- */
  const filterForm = document.querySelector('form[method="get"]');
  const skeleton = document.getElementById("ipoResultsSkeleton");
  if (filterForm && skeleton && filterForm.querySelector('select[name="sector"]')) {
    filterForm.addEventListener("submit", () => {
      skeleton.classList.remove("d-none");
      const submitBtn = filterForm.querySelector('button[type="submit"]');
      if (submitBtn) submitBtn.classList.add("btn-loading");
    });
  }

  /* ---------- Toast notifications ----------
     Usage: window.showToast('Bookmarked!', 'success' | 'danger' | 'info')
     Also auto-fires one toast per flashed Flask message (data-flash-toast on body). */
  window.showToast = function (message, variant) {
    variant = variant || "info";
    const container = document.getElementById("toastContainer");
    if (!container) return;

    const iconMap = { success: "bi-check-circle-fill", danger: "bi-exclamation-triangle-fill", info: "bi-info-circle-fill" };
    const el = document.createElement("div");
    el.className = "toast showing";
    el.setAttribute("role", "alert");
    el.innerHTML =
      '<div class="d-flex align-items-center gap-2 p-2">' +
      '<span class="toast-icon toast-icon-' + variant + '"><i class="bi ' + (iconMap[variant] || iconMap.info) + '"></i></span>' +
      '<div class="flex-grow-1 small">' + message + "</div>" +
      '<button type="button" class="btn-close btn-close-sm ms-1" data-bs-dismiss="toast"></button>' +
      "</div>";
    container.appendChild(el);

    if (window.bootstrap) {
      const toast = new bootstrap.Toast(el, { delay: 4000 });
      toast.show();
      el.addEventListener("hidden.bs.toast", () => el.remove());
    } else {
      setTimeout(() => el.remove(), 4000);
    }
  };

  /* ---------- Animated counters (data-counter="1234") ----------
     Counts up from 0 once the element scrolls into view. */
  const counterEls = document.querySelectorAll("[data-counter]");
  if (counterEls.length) {
    const counterObserver = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          const el = entry.target;
          counterObserver.unobserve(el);
          const target = parseFloat(el.getAttribute("data-counter"));
          const decimals = el.getAttribute("data-decimals") ? parseInt(el.getAttribute("data-decimals"), 10) : 0;
          const suffix = el.getAttribute("data-suffix") || "";
          const duration = 900;
          const start = performance.now();
          el.classList.add("counting");

          function tick(now) {
            const progress = Math.min((now - start) / duration, 1);
            const eased = 1 - Math.pow(1 - progress, 3);
            const value = target * eased;
            el.textContent = value.toFixed(decimals) + suffix;
            if (progress < 1) requestAnimationFrame(tick);
            else el.textContent = target.toFixed(decimals) + suffix;
          }
          requestAnimationFrame(tick);
        });
      },
      { threshold: 0.4 }
    );
    counterEls.forEach((el) => counterObserver.observe(el));
  }

  /* ---------- Bookmark button micro-animation ---------- */
  document.querySelectorAll(".bookmark-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      btn.classList.add("bookmark-pop");
      setTimeout(() => btn.classList.remove("bookmark-pop"), 400);
    });
  });
  /* ---------- Flash messages -> toasts ---------- */
  const flashData = document.getElementById("flash-messages-data");
  if (flashData) {
    try {
      const messages = JSON.parse(flashData.textContent);
      messages.forEach(([category, message]) => {
        const variant = category === "danger" ? "danger" : category === "success" ? "success" : "info";
        window.showToast ? window.showToast(message, variant) : null;
      });
    } catch (e) { /* no-op */ }
  }

})();
