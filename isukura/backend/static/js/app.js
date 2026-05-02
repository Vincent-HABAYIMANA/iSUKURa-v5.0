/* iSUKURa — Core JS v2 */

// ── THEME ────────────────────────────────────────────────────
const THEME_KEY = 'isukura_theme';
function applyTheme(t) {
  document.documentElement.setAttribute('data-theme', t);
  localStorage.setItem(THEME_KEY, t);
  const btn = document.getElementById('dmToggle');
  if (btn) btn.textContent = t === 'dark' ? '☀️' : '🌙';
}
function toggleTheme() {
  const cur = document.documentElement.getAttribute('data-theme') || 'light';
  applyTheme(cur === 'dark' ? 'light' : 'dark');
}
(function initTheme() {
  const saved = localStorage.getItem(THEME_KEY) || 'light';
  document.documentElement.setAttribute('data-theme', saved);
  // Update button after DOM loads
  document.addEventListener('DOMContentLoaded', () => {
    const btn = document.getElementById('dmToggle');
    if (btn) btn.textContent = saved === 'dark' ? '☀️' : '🌙';
  });
})();

// ── API CLIENT ────────────────────────────────────────────────
const API = {
  _csrf() {
    const v = document.cookie.match('(^|;) ?csrftoken=([^;]*)');
    return v ? v[2] : '';
  },
  async _req(method, url, data) {
    const opts = {
      method,
      credentials: 'same-origin',
      headers: { 'X-CSRFToken': this._csrf() }
    };
    if (data !== undefined) {
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(data);
    }
    const r = await fetch(url, opts);
    let json = {};
    try { json = await r.json(); } catch(e) {}
    if (!r.ok) throw json;
    return json;
  },
  get(url)           { return this._req('GET', url, undefined); },
  post(url, data)    { return this._req('POST', url, data); },
  patch(url, data)   { return this._req('PATCH', url, data); },
  put(url, data)     { return this._req('PUT', url, data); },
  delete(url, data)  { return this._req('DELETE', url, data); },
};

// ── FORMATTERS ─────────────────────────────────────────────────
function formatDate(s) {
  if (!s) return '—';
  return new Date(s).toLocaleString('en-RW', {
    day: 'numeric', month: 'short', year: 'numeric',
    hour: '2-digit', minute: '2-digit'
  });
}
function formatShort(s) {
  if (!s) return '—';
  return new Date(s).toLocaleDateString('en-RW', {
    day: 'numeric', month: 'short', year: 'numeric'
  });
}
function timeAgo(s) {
  if (!s) return '';
  const diff = Date.now() - new Date(s).getTime();
  const m = Math.floor(diff / 60000);
  if (m < 1) return 'just now';
  if (m < 60) return m + 'm ago';
  const h = Math.floor(m / 60);
  if (h < 24) return h + 'h ago';
  return Math.floor(h / 24) + 'd ago';
}

// ── UI HELPERS ─────────────────────────────────────────────────
function badge(status) {
  const L = {
    pending: 'Pending', assigned: 'Assigned', in_progress: 'In Progress',
    completed: 'Completed', cancelled: 'Cancelled'
  };
  return `<span class="badge badge-${status}">${L[status] || status}</span>`;
}

function urgBadge(u) {
  const M = {
    normal:    ['#d1fae5', '#065f46', 'Normal'],
    urgent:    ['#fef3c7', '#92400e', 'Urgent'],
    emergency: ['#fee2e2', '#991b1b', '🚨 Emergency']
  };
  const [bg, c, l] = M[u] || ['#f3f4f6', '#374151', u];
  return `<span style="background:${bg};color:${c};padding:3px 10px;border-radius:999px;font-size:12px;font-weight:700">${l}</span>`;
}

function wasteIcon(t) {
  return { general:'🗑️', recyclable:'♻️', organic:'🌿', hazardous:'⚠️', electronic:'💻', bulky:'📦' }[t] || '🗑️';
}

function cap(s) {
  if (!s) return '';
  return s.charAt(0).toUpperCase() + s.slice(1).replace(/_/g, ' ');
}

function errMsg(e) {
  if (!e) return 'An error occurred.';
  if (typeof e === 'string') return e;
  if (e.error) return e.error;
  if (e.detail) return e.detail;
  const vals = Object.values(e).flat();
  return vals.length ? vals.join(' ') : 'An error occurred.';
}

function showMsg(elOrId, msg, type = 'error') {
  const el = typeof elOrId === 'string' ? document.getElementById(elOrId) : elOrId;
  if (!el) return;
  el.className = `alert-msg alert-${type}`;
  el.textContent = msg;
  el.style.display = 'block';
  clearTimeout(el._timer);
  el._timer = setTimeout(() => { if (el) el.style.display = 'none'; }, 7000);
}

function setBtn(btnOrId, loading) {
  const btn = typeof btnOrId === 'string' ? document.getElementById(btnOrId) : btnOrId;
  if (!btn) return;
  btn.disabled = loading;
  if (loading) {
    btn.__orig = btn.innerHTML;
    btn.innerHTML = '<span class="spin"></span>';
  } else {
    btn.innerHTML = btn.__orig || btn.innerHTML;
  }
}

function openModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.add('open');
}
function closeModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.remove('open');
}

// Close modal when clicking overlay background
document.addEventListener('click', e => {
  if (e.target.classList.contains('modal-overlay')) {
    e.target.classList.remove('open');
  }
});

// ── NOTIFICATIONS ─────────────────────────────────────────────
async function loadNotifications() {
  try {
    const alerts = await API.get('/api/alerts/');
    const unread = alerts.filter(a => !a.is_read).length;
    document.querySelectorAll('.bell-count').forEach(el => {
      el.textContent = unread || '';
      el.classList.toggle('vis', unread > 0);
    });
    const list = document.querySelector('.notif-list');
    if (!list) return;
    if (!alerts.length) {
      list.innerHTML = '<div class="empty-state"><div class="ei">🔔</div><p>No notifications yet</p></div>';
    } else {
      list.innerHTML = alerts.map(a => `
        <div class="notif-item ${a.is_read ? '' : 'unread'}">
          <div class="notif-title">${a.title}</div>
          <div class="notif-msg">${a.message}</div>
          <div class="notif-time">${timeAgo(a.created_at)}</div>
        </div>`).join('');
    }
  } catch (e) { /* silent */ }
}

function toggleNotif() {
  const p = document.getElementById('notifPanel');
  if (!p) return;
  const opening = !p.classList.contains('open');
  p.classList.toggle('open');
  if (opening) {
    loadNotifications();
    API.post('/api/alerts/read/', {}).catch(() => {});
  }
}

async function logout() {
  try { await API.post('/api/auth/logout/', {}); } catch (e) {}
  location.href = '/login/';
}

// ── BOOT ──────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  loadNotifications();
});
setInterval(loadNotifications, 30000);
