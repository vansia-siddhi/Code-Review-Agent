let lastReport = null;
let selectedLang = 'python';

const DIM_ICONS = { bugs: '🐛', security: '🔒', performance: '⚡', style: '✨', best_practices: '📐' };
const SEV_ICON = { critical: '🔴', high: '🟠', medium: '🟡', low: '🔵', none: '✅' };
const VERDICT_META = {
  needs_changes: { icon: '🔴', text: 'Needs Changes', sub: 'Critical or high severity issues found' },
  minor_revisions: { icon: '🟡', text: 'Minor Revisions', sub: 'Some medium severity issues to address' },
  looks_good: { icon: '✅', text: 'Looks Good', sub: 'No major issues found' },
};

function setLang(lang) {
  selectedLang = lang;
  document.querySelectorAll('.lang-tab').forEach(t => t.classList.toggle('active', t.dataset.lang === lang));
}

async function loadSample() {
  try {
    const r = await fetch('/api/sample');
    const data = await r.json();
    document.getElementById('codeInput').value = data.code;
    setLang('python');
  } catch (e) {
    showError('Could not load sample code.');
  }
}

function resetForm() {
  document.getElementById('feedSection').classList.remove('show');
  document.getElementById('errorBox').classList.remove('show');
  document.getElementById('verdictCard').classList.remove('show');
}

function showError(msg) {
  const box = document.getElementById('errorBox');
  box.innerHTML = '<span style="font-size:18px">⚠️</span><span>' + msg + '</span>';
  box.classList.add('show');
  document.getElementById('statusDot').classList.remove('running');
  document.getElementById('runBtn').disabled = false;
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

function createDimCard(key, label) {
  const grid = document.getElementById('dimsGrid');
  const card = document.createElement('div');
  card.className = 'dim-card';
  card.id = 'dim-' + key;
  card.innerHTML = `
    <div class="dim-header">
      <div class="dim-label">${DIM_ICONS[key] || '🔎'} ${escapeHtml(label)}</div>
      <div class="dim-sev sev-pending" id="dim-sev-${key}">Checking...</div>
    </div>
    <div id="dim-issues-${key}"></div>
  `;
  grid.appendChild(card);
}

function updateDimResult(key, severity, issues) {
  const sevEl = document.getElementById('dim-sev-' + key);
  sevEl.className = 'dim-sev sev-' + severity;
  sevEl.textContent = (SEV_ICON[severity] || '') + ' ' + severity;

  const issuesEl = document.getElementById('dim-issues-' + key);
  if (!issues || !issues.length) {
    issuesEl.innerHTML = '<div class="issue-item" style="border-top:none;color:var(--success)">No issues found ✓</div>';
  } else {
    issuesEl.innerHTML = issues.map(iss => `
      <div class="issue-item">
        <span class="issue-loc">${escapeHtml(iss.line_hint || '?')}</span> ${escapeHtml(iss.issue)}
        <div class="issue-fix">💡 ${escapeHtml(iss.suggestion)}</div>
      </div>
    `).join('');
  }
}

async function runReview() {
  const code = document.getElementById('codeInput').value.trim();
  if (!code) { showError('Please paste some code to review.'); return; }

  resetForm();
  document.getElementById('feedSection').classList.add('show');
  document.getElementById('feedTitle').textContent = 'Agent reviewing...';
  document.getElementById('statusDot').classList.add('running');
  document.getElementById('runBtn').disabled = true;
  document.getElementById('dimsGrid').innerHTML = '';

  try {
    const resp = await fetch('/api/review', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code, language: selectedLang })
    });

    if (!resp.ok) {
      const err = await resp.json();
      throw new Error(err.error || 'Server error');
    }

    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const events = buffer.split('\n\n');
      buffer = events.pop();
      for (const evt of events) {
        if (evt.startsWith('data: ')) {
          handleEvent(JSON.parse(evt.slice(6)));
        }
      }
    }
  } catch (e) {
    showError(e.message);
    document.getElementById('runBtn').disabled = false;
  }
}

function handleEvent(data) {
  switch (data.type) {
    case 'checking':
      createDimCard(data.key, data.label);
      break;
    case 'dimension_result':
      updateDimResult(data.key, data.severity, data.issues);
      break;
    case 'error':
      showError(data.message);
      break;
    case 'done':
      document.getElementById('feedTitle').textContent = 'Review complete ✓';
      document.getElementById('statusDot').classList.remove('running');
      document.getElementById('runBtn').disabled = false;
      lastReport = data;
      showVerdict(data.verdict);
      break;
  }
}

function showVerdict(verdict) {
  const meta = VERDICT_META[verdict.verdict] || VERDICT_META.looks_good;
  document.getElementById('verdictIcon').textContent = meta.icon;
  document.getElementById('verdictText').textContent = meta.text;
  document.getElementById('verdictSub').textContent = meta.sub;

  document.getElementById('verdictStats').innerHTML = `
    <div class="vstat"><div class="vstat-num">${verdict.total_issues}</div><div class="vstat-label">Total Issues</div></div>
    <div class="vstat"><div class="vstat-num">${verdict.max_severity}</div><div class="vstat-label">Highest Severity</div></div>
  `;
  document.getElementById('verdictCard').classList.add('show');
  document.getElementById('verdictCard').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function downloadReport() {
  if (!lastReport) return;
  const blob = new Blob([JSON.stringify(lastReport, null, 2)], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'code_review_report.json';
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
}

async function checkHealth() {
  try {
    const r = await fetch('/api/health');
    const data = await r.json();
    if (!data.api_key_set) document.getElementById('setupAlert').classList.add('show');
  } catch (e) {}
}

checkHealth();
