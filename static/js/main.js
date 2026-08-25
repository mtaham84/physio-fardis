/**
 * main.js — vanilla, no framework, deferred load (see Phase 0 §17 budget).
 * Every behavior here maps to a purpose named in Phase 0 §20 (Core UX
 * Principles) — nothing here is decorative-only.
 */
(function () {
  "use strict";

  /* ---------- Sticky header condense on scroll (compositor-only) ---------- */
  var header = document.querySelector(".c-header");
  if (header) {
    var lastCondensed = false;
    window.addEventListener(
      "scroll",
      function () {
        var shouldCondense = window.scrollY > 24;
        if (shouldCondense !== lastCondensed) {
          header.classList.toggle("is-condensed", shouldCondense);
          lastCondensed = shouldCondense;
        }
      },
      { passive: true }
    );
  }

  /* ---------- Mobile nav toggle ---------- */
  var menuToggle = document.querySelector(".c-header__menu-toggle");
  var mobileNav = document.querySelector(".c-nav--mobile");
  if (menuToggle && mobileNav) {
    menuToggle.addEventListener("click", function () {
      var isOpen = mobileNav.classList.toggle("is-open");
      menuToggle.setAttribute("aria-expanded", isOpen ? "true" : "false");
    });
  }

  /* ---------- Service card expand (progressive reveal) ----------
     Only one panel open at a time — reduces cognitive load (Phase 0 §20)
     rather than letting the page grow indefinitely tall. */
  var triggers = document.querySelectorAll("[data-service-trigger]");
  triggers.forEach(function (trigger) {
    trigger.addEventListener("click", function () {
      var targetId = trigger.getAttribute("data-service-trigger");
      var panel = document.getElementById(targetId);
      var card = trigger.closest(".c-service-card");
      if (!panel) return;

      var isCurrentlyOpen = panel.classList.contains("is-open");

      document.querySelectorAll(".c-service-detail.is-open").forEach(function (openPanel) {
        if (openPanel !== panel) {
          openPanel.classList.remove("is-open");
          var openCard = document.querySelector('[data-service-trigger][aria-controls="' + openPanel.id + '"]');
          if (openCard) {
            openCard.setAttribute("aria-expanded", "false");
            openCard.closest(".c-service-card").classList.remove("is-open");
          }
        }
      });

      panel.classList.toggle("is-open", !isCurrentlyOpen);
      trigger.setAttribute("aria-expanded", (!isCurrentlyOpen).toString());
      if (card) card.classList.toggle("is-open", !isCurrentlyOpen);

      if (!isCurrentlyOpen) {
        // "start" (not "nearest") so opening a panel always scrolls
        // precisely to it, rather than sometimes doing nothing if the
        // browser judges it "close enough" to already be visible.
        panel.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    });
  });

  /* ---------- Scroll-triggered fade-in ---------- */
  var fadeEls = document.querySelectorAll(".u-fade-in");
  if ("IntersectionObserver" in window && fadeEls.length) {
    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.15 }
    );
    fadeEls.forEach(function (el) { observer.observe(el); });
  } else {
    fadeEls.forEach(function (el) { el.classList.add("is-visible"); });
  }

  /* ---------- Video: reveal + play, visible transcript toggle ---------- */
  document.querySelectorAll("[data-video-play]").forEach(function (playBtn) {
    playBtn.addEventListener("click", function () {
      var wrapper = playBtn.closest(".c-video");
      var embedUrl = wrapper.getAttribute("data-embed-url");
      var videoUrl = wrapper.getAttribute("data-video-url");

      if (embedUrl) {
        wrapper.innerHTML =
          '<iframe src="' + embedUrl + '" title="Clinic video" ' +
          'allow="autoplay; encrypted-media" allowfullscreen loading="lazy" ' +
          'style="width:100%;height:100%;border:0;"></iframe>';
      } else if (videoUrl) {
        // Self-hosted video file (VideoMedia.video_file) — this branch
        // was missing entirely before, so clicking play on an uploaded
        // (non-embed) video silently did nothing.
        wrapper.innerHTML =
          '<video src="' + videoUrl + '" controls autoplay playsinline ' +
          'style="width:100%;height:100%;object-fit:cover;"></video>';
      }
    });
  });

  document.querySelectorAll("[data-transcript-toggle]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var panel = document.getElementById(btn.getAttribute("data-transcript-toggle"));
      if (!panel) return;
      var isOpen = panel.classList.toggle("is-open");
      btn.setAttribute("aria-expanded", isOpen ? "true" : "false");
      btn.textContent = isOpen ? btn.dataset.labelClose : btn.dataset.labelOpen;
    });
  });
})();
