// ============================================================
// FORSAKEN AI — API Client (JavaScript)
// ============================================================

const API_BASE = 'http://localhost:5000/api';

class ForsakenAPI {
  constructor() {
    this.base = API_BASE;
  }

  async request(endpoint, options = {}) {
    const url = `${this.base}${endpoint}`;
    const defaults = {
      headers: { 'Content-Type': 'application/json' },
    };
    const config = { ...defaults, ...options };
    if (config.body && typeof config.body === 'object' && !(config.body instanceof FormData)) {
      config.body = JSON.stringify(config.body);
    }
    if (config.body instanceof FormData) {
      delete config.headers['Content-Type'];
    }
    const response = await fetch(url, config);
    if (!response.ok) {
      const err = await response.json().catch(() => ({ error: 'Unknown error' }));
      throw new Error(err.error || `HTTP ${response.status}`);
    }
    return response.json();
  }

  // ─── Image Generation ───────────────────────────────────
  async generateImage({ prompt, style, size, quality, negative_prompt }) {
    return this.request('/image/generate', {
      method: 'POST',
      body: { prompt, style, size, quality, negative_prompt },
    });
  }

  // ─── Background Removal ─────────────────────────────────
  async removeBackground(file) {
    const fd = new FormData();
    fd.append('image', file);
    return this.request('/image/remove-bg', { method: 'POST', body: fd });
  }

  // ─── Image Enhancement ──────────────────────────────────
  async enhanceImage(file, options = {}) {
    const fd = new FormData();
    fd.append('image', file);
    Object.entries(options).forEach(([k, v]) => fd.append(k, v));
    return this.request('/image/enhance', { method: 'POST', body: fd });
  }

  // ─── Style Transfer ─────────────────────────────────────
  async styleTransfer(file, style, strength) {
    const fd = new FormData();
    fd.append('image', file);
    fd.append('style', style);
    fd.append('strength', strength);
    return this.request('/image/style-transfer', { method: 'POST', body: fd });
  }

  // ─── Image Edit ─────────────────────────────────────────
  async editImage(file, instruction) {
    const fd = new FormData();
    fd.append('image', file);
    fd.append('instruction', instruction);
    return this.request('/image/edit', { method: 'POST', body: fd });
  }

  // ─── Portrait Generation ────────────────────────────────
  async generatePortrait({ prompt, style, gender, age }) {
    return this.request('/image/portrait', {
      method: 'POST',
      body: { prompt, style, gender, age },
    });
  }

  // ─── Logo Generation ────────────────────────────────────
  async generateLogo({ name, style, colors, slogan }) {
    return this.request('/image/logo', {
      method: 'POST',
      body: { name, style, colors, slogan },
    });
  }

  // ─── Video Generation ───────────────────────────────────
  async generateVideo({ prompt, duration, fps, style, aspect_ratio }) {
    return this.request('/video/generate', {
      method: 'POST',
      body: { prompt, duration, fps, style, aspect_ratio },
    });
  }

  // ─── Image to Video ─────────────────────────────────────
  async imageToVideo(file, options = {}) {
    const fd = new FormData();
    fd.append('image', file);
    Object.entries(options).forEach(([k, v]) => fd.append(k, v));
    return this.request('/video/from-image', { method: 'POST', body: fd });
  }

  // ─── Animation Generation ───────────────────────────────
  async generateAnimation({ prompt, frames, style, loop }) {
    return this.request('/animation/generate', {
      method: 'POST',
      body: { prompt, frames, style, loop },
    });
  }

  // ─── GIF Creator ────────────────────────────────────────
  async createGIF(files, options = {}) {
    const fd = new FormData();
    files.forEach((f) => fd.append('images', f));
    Object.entries(options).forEach(([k, v]) => fd.append(k, v));
    return this.request('/animation/gif', { method: 'POST', body: fd });
  }

  // ─── Health Check ───────────────────────────────────────
  async health() {
    return this.request('/health');
  }
}

// ─── Utilities ───────────────────────────────────────────────

function showToast(message, type = 'info', duration = 4000) {
  const container = document.getElementById('toast-container') || (() => {
    const c = document.createElement('div');
    c.id = 'toast-container';
    c.className = 'toast-container';
    document.body.appendChild(c);
    return c;
  })();

  const icons = { success: '✅', error: '❌', info: 'ℹ️', warning: '⚠️' };
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.innerHTML = `
    <span style="font-size:1.2rem">${icons[type]}</span>
    <span style="font-size:0.9rem;flex:1">${message}</span>
    <button onclick="this.parentElement.remove()" style="background:none;border:none;color:#fff;cursor:pointer;opacity:0.5;font-size:1rem">✕</button>
  `;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), duration);
}

function showLoading(containerId, message = 'Processing...') {
  const el = document.getElementById(containerId);
  if (!el) return;
  el.innerHTML = `
    <div style="display:flex;flex-direction:column;align-items:center;gap:20px;padding:60px">
      <div class="spinner"></div>
      <p style="color:var(--text-secondary);font-size:0.9rem">${message}</p>
      <div class="processing-dots" style="display:flex;gap:8px">
        <span></span><span></span><span></span>
      </div>
    </div>
  `;
}

function showResult(containerId, type, src, filename) {
  const el = document.getElementById(containerId);
  if (!el) return;
  if (type === 'image') {
    el.innerHTML = `
      <div style="position:relative">
        <img src="${src}" alt="Result" style="max-width:100%;border-radius:12px">
        <div style="display:flex;gap:10px;margin-top:16px;justify-content:center">
          <a href="${src}" download="${filename || 'forsaken-result.png'}" class="btn btn-primary btn-sm">
            ⬇️ Download
          </a>
          <button onclick="navigator.clipboard.writeText('${src}');showToast('Link copied!','success')" class="btn btn-secondary btn-sm">
            📋 Copy Link
          </button>
        </div>
      </div>
    `;
  } else if (type === 'video') {
    el.innerHTML = `
      <div>
        <video src="${src}" controls style="max-width:100%;border-radius:12px"></video>
        <div style="display:flex;gap:10px;margin-top:16px;justify-content:center">
          <a href="${src}" download="${filename || 'forsaken-video.mp4'}" class="btn btn-primary btn-sm">⬇️ Download</a>
        </div>
      </div>
    `;
  }
}

function setupUploadZone(zoneId, inputId, callback) {
  const zone = document.getElementById(zoneId);
  const input = document.getElementById(inputId);
  if (!zone || !input) return;

  zone.addEventListener('click', () => input.click());

  zone.addEventListener('dragover', (e) => {
    e.preventDefault();
    zone.classList.add('dragover');
  });

  zone.addEventListener('dragleave', () => zone.classList.remove('dragover'));

  zone.addEventListener('drop', (e) => {
    e.preventDefault();
    zone.classList.remove('dragover');
    const file = e.dataTransfer.files[0];
    if (file) callback(file);
  });

  input.addEventListener('change', () => {
    if (input.files[0]) callback(input.files[0]);
  });
}

function previewFile(file, previewId) {
  const preview = document.getElementById(previewId);
  if (!preview) return;
  const reader = new FileReader();
  reader.onload = (e) => {
    if (file.type.startsWith('image/')) {
      preview.innerHTML = `<img src="${e.target.result}" style="max-width:100%;max-height:250px;border-radius:8px;object-fit:contain">`;
    }
  };
  reader.readAsDataURL(file);
}

function setupScrollReveal() {
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('visible');
        }
      });
    },
    { threshold: 0.1, rootMargin: '0px 0px -50px 0px' }
  );

  document.querySelectorAll('.reveal, .reveal-left, .reveal-right, .reveal-scale')
    .forEach((el) => observer.observe(el));
}

function setupTiltCards() {
  document.querySelectorAll('.tilt-card').forEach((card) => {
    card.addEventListener('mousemove', (e) => {
      const rect = card.getBoundingClientRect();
      const cx = rect.left + rect.width / 2;
      const cy = rect.top + rect.height / 2;
      const dx = (e.clientX - cx) / (rect.width / 2);
      const dy = (e.clientY - cy) / (rect.height / 2);
      card.style.transform = `perspective(1000px) rotateX(${-dy * 6}deg) rotateY(${dx * 6}deg)`;
    });
    card.addEventListener('mouseleave', () => {
      card.style.transform = 'perspective(1000px) rotateX(0deg) rotateY(0deg)';
    });
  });
}

function setupNavbar() {
  const navbar = document.querySelector('.navbar');
  if (!navbar) return;
  const onScroll = () => {
    navbar.classList.toggle('scrolled', window.scrollY > 40);
  };
  window.addEventListener('scroll', onScroll);
  onScroll();
}

function setupFAQ() {
  document.querySelectorAll('.faq-question').forEach((q) => {
    q.addEventListener('click', () => {
      const item = q.closest('.faq-item');
      const wasOpen = item.classList.contains('open');
      document.querySelectorAll('.faq-item').forEach((i) => i.classList.remove('open'));
      if (!wasOpen) item.classList.add('open');
    });
  });
}

function setupTabs() {
  document.querySelectorAll('.tab-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const group = btn.closest('[data-tabs]');
      if (!group) return;
      const target = btn.dataset.tab;
      group.querySelectorAll('.tab-btn').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      group.querySelectorAll('.tab-panel').forEach((p) => {
        p.style.display = p.dataset.panel === target ? 'block' : 'none';
      });
    });
  });
}

function animateCounters() {
  document.querySelectorAll('[data-count]').forEach((el) => {
    const target = parseInt(el.dataset.count);
    const suffix = el.dataset.suffix || '';
    let current = 0;
    const step = Math.ceil(target / 60);
    const interval = setInterval(() => {
      current = Math.min(current + step, target);
      el.textContent = current.toLocaleString() + suffix;
      if (current >= target) clearInterval(interval);
    }, 16);
  });
}

function setupRippleButtons() {
  document.querySelectorAll('.btn').forEach((btn) => {
    btn.addEventListener('click', (e) => {
      const rect = btn.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      const ripple = document.createElement('span');
      ripple.className = 'ripple-effect';
      ripple.style.cssText = `left:${x}px;top:${y}px;width:10px;height:10px;margin-left:-5px;margin-top:-5px`;
      btn.appendChild(ripple);
      setTimeout(() => ripple.remove(), 700);
    });
  });
}

function typewriterEffect(el, texts, speed = 80) {
  if (!el) return;
  let textIndex = 0;
  let charIndex = 0;
  let isDeleting = false;

  function type() {
    const text = texts[textIndex];
    el.textContent = text.slice(0, charIndex);

    if (!isDeleting && charIndex === text.length) {
      isDeleting = true;
      setTimeout(type, 2000);
      return;
    }
    if (isDeleting && charIndex === 0) {
      isDeleting = false;
      textIndex = (textIndex + 1) % texts.length;
    }
    charIndex += isDeleting ? -1 : 1;
    setTimeout(type, isDeleting ? speed / 2 : speed);
  }
  type();
}

// ─── Initialize ─────────────────────────────────────────────
window.addEventListener('DOMContentLoaded', () => {
  setupNavbar();
  setupScrollReveal();
  setupTiltCards();
  setupFAQ();
  setupTabs();
  setupRippleButtons();
});

// ─── Exports ────────────────────────────────────────────────
window.ForsakenAPI = ForsakenAPI;
window.showToast = showToast;
window.showLoading = showLoading;
window.showResult = showResult;
window.setupUploadZone = setupUploadZone;
window.previewFile = previewFile;
window.typewriterEffect = typewriterEffect;
window.animateCounters = animateCounters;
