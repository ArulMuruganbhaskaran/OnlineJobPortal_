/* ─────────────────────────────────────────────────────────────────────────
   Online Job Portal – main.js
   Handles: flash auto-dismiss, navbar scroll, mobile sidebar drawer,
             salary formatter, skills preview, stat counters, animations.
───────────────────────────────────────────────────────────────────────── */

document.addEventListener('DOMContentLoaded', () => {

  /* ── Auto-dismiss flash messages ──────────────────────────────────── */
  document.querySelectorAll('.flash-container .alert').forEach(el => {
    setTimeout(() => {
      el.classList.remove('show');
      setTimeout(() => el.remove(), 350);
    }, 4500);
  });

  /* ── Navbar: add shadow on scroll ─────────────────────────────────── */
  const navbar = document.getElementById('mainNav');
  if (navbar) {
    window.addEventListener('scroll', () => {
      navbar.classList.toggle('scrolled', window.scrollY > 10);
    }, { passive: true });
  }

  /* ── Mobile Sidebar Drawer ──────────────────────────────────────────── */
  const sidebar = document.querySelector('.dash-sidebar');
  const toggleBtn = document.getElementById('sidebarToggle');

  // Create backdrop
  let backdrop = document.querySelector('.sidebar-backdrop');
  if (!backdrop && sidebar) {
    backdrop = document.createElement('div');
    backdrop.className = 'sidebar-backdrop';
    document.body.appendChild(backdrop);
  }

  function openSidebar() {
    sidebar?.classList.add('sidebar-open');
    backdrop?.classList.add('active');
    document.body.style.overflow = 'hidden';
  }

  function closeSidebar() {
    sidebar?.classList.remove('sidebar-open');
    backdrop?.classList.remove('active');
    document.body.style.overflow = '';
  }

  toggleBtn?.addEventListener('click', () => {
    if (sidebar?.classList.contains('sidebar-open')) {
      closeSidebar();
    } else {
      openSidebar();
    }
  });

  backdrop?.addEventListener('click', closeSidebar);

  // Close on sidebar link click (mobile)
  if (sidebar) {
    sidebar.querySelectorAll('.sidebar-link').forEach(link => {
      link.addEventListener('click', () => {
        if (window.innerWidth < 992) closeSidebar();
      });
    });
  }

  // Close on resize to desktop
  window.addEventListener('resize', () => {
    if (window.innerWidth >= 992) closeSidebar();
  });

  /* ── Animate stat counter numbers ──────────────────────────────────── */
  const statVals = document.querySelectorAll('.stat-val');
  statVals.forEach(el => {
    const target = parseInt(el.textContent, 10);
    if (!isNaN(target) && target > 0) {
      el.textContent = '0';
      let current = 0;
      const step = Math.max(1, Math.ceil(target / 40));
      const timer = setInterval(() => {
        current = Math.min(current + step, target);
        el.textContent = current;
        if (current >= target) clearInterval(timer);
      }, 28);
    }
  });

  /* ── Salary range preview (post_job) ───────────────────────────────── */
  const salaryMin = document.querySelector('[name="salary_min"]');
  const salaryMax = document.querySelector('[name="salary_max"]');
  const salaryPreview = document.getElementById('salary-preview');

  function updateSalaryPreview() {
    if (!salaryPreview) return;
    const min = parseInt(salaryMin?.value || 0);
    const max = parseInt(salaryMax?.value || 0);
    if (min > 0 || max > 0) {
      const fmt = n => '₹' + n.toLocaleString('en-IN');
      salaryPreview.textContent = (min > 0 ? fmt(min) : '₹0') + ' – ' + (max > 0 ? fmt(max) : '₹0') + ' /mo';
      salaryPreview.parentElement?.classList.remove('d-none');
    } else {
      salaryPreview.textContent = 'Not specified';
    }
  }
  salaryMin?.addEventListener('input', updateSalaryPreview);
  salaryMax?.addEventListener('input', updateSalaryPreview);
  updateSalaryPreview();

  /* ── Skills live preview (profile page) ─────────────────────────────── */
  const skillsInput = document.querySelector('[name="skills"]');
  const skillsPreview = document.getElementById('skills-preview');
  if (skillsInput && skillsPreview) {
    function renderSkills() {
      const tags = skillsInput.value
        .split(',')
        .map(s => s.trim())
        .filter(Boolean)
        .map(s => `<span class="badge bg-light text-dark border me-1 mb-1" style="font-size:.8rem">${s}</span>`)
        .join('');
      skillsPreview.innerHTML = tags || '<span class="text-muted small">Type skills above…</span>';
    }
    skillsInput.addEventListener('input', renderSkills);
    renderSkills();
  }

  /* ── Profile completeness indicator ────────────────────────────────── */
  const completenessBar = document.querySelector('.profile-completeness-fill');
  if (completenessBar) {
    const pct = parseInt(completenessBar.dataset.pct || '0');
    setTimeout(() => { completenessBar.style.width = pct + '%'; }, 300);
  }

  /* ── Confirm dialogs (data-confirm attribute) ───────────────────────── */
  document.querySelectorAll('[data-confirm]').forEach(el => {
    el.addEventListener('click', e => {
      if (!confirm(el.dataset.confirm)) e.preventDefault();
    });
  });

  /* ── Smooth scroll-reveal for cards ─────────────────────────────────── */
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.style.opacity = '1';
          entry.target.style.transform = 'translateY(0)';
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.05 });

    document.querySelectorAll('.job-card, .how-card, .category-card').forEach(card => {
      card.style.opacity = '0';
      card.style.transform = 'translateY(20px)';
      card.style.transition = 'opacity .45s ease, transform .45s ease';
      observer.observe(card);
    });
  }

  /* ── Tooltips (Bootstrap) ───────────────────────────────────────────── */
  if (typeof bootstrap !== 'undefined') {
    document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(el => {
      new bootstrap.Tooltip(el, { trigger: 'hover' });
    });
  }

  /* ── Auto-select text on demo credential click ──────────────────────── */
  // (fillCred is defined inline in login.html)

  /* ── File upload zone: sync DataTransfer to input ───────────────────── */
  const dropZone = document.getElementById('dropZone');
  if (dropZone) {
    dropZone.addEventListener('dragover', e => {
      e.preventDefault();
      dropZone.classList.add('drag-over');
    });
    dropZone.addEventListener('dragleave', () => dropZone.classList.remove('drag-over'));
    dropZone.addEventListener('drop', e => {
      e.preventDefault();
      dropZone.classList.remove('drag-over');
      const fi = document.getElementById('resumeFile');
      if (fi && e.dataTransfer.files.length) {
        // Modern approach for setting files
        const dt = new DataTransfer();
        dt.items.add(e.dataTransfer.files[0]);
        fi.files = dt.files;
        if (typeof showFile === 'function') showFile(fi);
      }
    });
  }

  /* ── Table row highlight on hover ──────────────────────────────────── */
  document.querySelectorAll('table.table-hover tbody tr').forEach(row => {
    row.style.cursor = 'default';
  });

});
