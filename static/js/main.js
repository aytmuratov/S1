// AI Study Planner - main JavaScript

// Apply the saved theme on load
(function applyTheme() {
  const saved = document.body.getAttribute('data-theme');
  if (saved) {
    toggleThemeDom(saved);
  }
})();

function toggleThemeDom(theme) {
  document.body.setAttribute('data-theme', theme);
  const btn = document.getElementById('themeBtn');
  if (btn) {
    btn.textContent = theme === 'dark' ? '☀️' : '🌙';
  }
}

function toggleTheme() {
  const current = document.body.getAttribute('data-theme') || 'dark';
  const next = current === 'dark' ? 'light' : 'dark';
  const url = document.body.getAttribute('data-theme-url');
  toggleThemeDom(next);
  if (url) {
    fetch(url + next, { method: 'GET' }).catch(() => {});
  } else {
    location.reload();
  }
}

// ---------- Modal helpers ----------
function openModal(id) {
  document.getElementById(id).classList.add('open');
  document.body.style.overflow = 'hidden';
}

function closeModal(id) {
  document.getElementById(id).classList.remove('open');
  document.body.style.overflow = '';
}

function closeAllModals() {
  document.querySelectorAll('.modal').forEach((m) => m.classList.remove('open'));
  document.body.style.overflow = '';
}

document.addEventListener('click', function (e) {
  if (e.target.classList && e.target.classList.contains('modal')) {
    e.target.classList.remove('open');
    document.body.style.overflow = '';
  }
});

// ---------- Auto-hide flash messages ----------
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('.flash').forEach(function (el) {
    setTimeout(function () {
      el.style.opacity = '0';
      el.style.transition = 'opacity 0.5s';
      setTimeout(function () { el.remove(); }, 500);
    }, 3800);
  });
  // Show current date helper where needed
  const todayEl = document.getElementById('todayDisplay');
  if (todayEl) {
    todayEl.textContent = new Date().toLocaleDateString(undefined, { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });
  }
});

// ---------- Confirm before dangerous actions ----------
document.addEventListener('click', function (e) {
  const link = e.target.closest('[data-confirm]');
  if (link) {
    if (!confirm(link.getAttribute('data-confirm') || 'Are you sure?')) {
      e.preventDefault();
    }
  }
});

// ---------- Chart.js global defaults (loaded optionally) ----------
window.studyPlanner = {
  openModal,
  closeModal,
  closeAllModals,
  toggleTheme,
};

// Canvas-confetti available? Provide a small celebration helper.
function celebrate() {
  if (window.confetti) {
    confetti({ particleCount: 120, spread: 70, origin: { y: 0.6 } });
  }
}
