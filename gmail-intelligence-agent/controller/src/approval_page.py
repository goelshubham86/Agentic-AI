"""HTML for the recommendation approval screen."""

APPROVAL_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Gmail approval screen</title>
  <style>
    :root {
      --bg: #eef3f8;
      --card: #ffffff;
      --text: #1f2933;
      --muted: #5f6b76;
      --line: #d9e2ec;
      --blue: #1a73e8;
      --blue-soft: #e8f0fe;
      --green: #137333;
      --green-soft: #e6f4ea;
      --red: #c5221f;
      --red-soft: #fce8e6;
      --amber: #b06000;
      --amber-soft: #fef7e0;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Segoe UI", Arial, Helvetica, sans-serif;
      color: var(--text);
      background: linear-gradient(180deg, #f7fbff 0%, var(--bg) 220px);
    }
    .wrap { max-width: 1180px; margin: 0 auto; padding: 24px; }
    h1 { margin: 0 0 6px; font-size: 28px; }
    h2 { margin: 0; font-size: 18px; }
    .muted { color: var(--muted); }
    .card {
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 14px;
      padding: 18px;
      margin: 16px 0;
      box-shadow: 0 8px 24px rgba(31, 41, 51, 0.05);
    }
    .topbar { display: flex; justify-content: space-between; gap: 16px; align-items: flex-start; flex-wrap: wrap; }
    .badge {
      display: inline-block;
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      background: var(--amber-soft);
      color: var(--amber);
    }
    .tabs { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
    .tabs button, .pager button, .ghost, .primary, .danger, .success {
      border: 1px solid var(--line);
      background: #fff;
      border-radius: 10px;
      padding: 8px 12px;
      cursor: pointer;
    }
    .tabs button.active { background: var(--blue); color: #fff; border-color: var(--blue); }
    .help { margin-top: 12px; padding: 12px 14px; border-radius: 10px; background: var(--blue-soft); }
    .toolbar, .pager { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    .toolbar { justify-content: space-between; margin-bottom: 12px; }
    .success { background: var(--green); color: #fff; border-color: var(--green); }
    .danger { background: var(--red); color: #fff; border-color: var(--red); }
    table { width: 100%; border-collapse: collapse; }
    th, td { text-align: left; padding: 12px 8px; border-bottom: 1px solid var(--line); vertical-align: top; }
    tbody tr { transition: background 0.15s ease; }
    tbody tr:hover { background: #f8fbff; }
    tbody tr.selected { background: var(--blue-soft); }
    button { margin-right: 6px; }
    input[type=password], select {
      padding: 8px 10px;
      border: 1px solid var(--line);
      border-radius: 8px;
    }
    .action-select { min-width: 130px; }
    .action-picks { display: flex; flex-direction: column; gap: 4px; min-width: 130px; }
    .action-picks label { font-size: 13px; color: var(--text); }
    input[type=password] { width: 260px; }
    .error { color: var(--red); }
    .check-col { width: 36px; }
    .chip {
      display: inline-block;
      padding: 3px 8px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      text-transform: lowercase;
      background: #eef2f6;
    }
    .chip.unsubscribe, .chip.trash { background: var(--red-soft); color: var(--red); }
    .chip.archive { background: var(--amber-soft); color: var(--amber); }
    .chip.keep, .chip.approve { background: var(--green-soft); color: var(--green); }
    .chip.review, .chip.reject { background: #eef2f6; color: var(--muted); }
    .toast {
      position: fixed;
      right: 20px;
      bottom: 20px;
      background: #1f2933;
      color: #fff;
      padding: 10px 14px;
      border-radius: 10px;
      display: none;
    }
    a { color: var(--blue); }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="topbar">
      <div>
        <h1>Gmail approval screen</h1>
        <p class="muted">Review recommendations, then approve or reject. Decisions are stored for later cleanup.</p>
      </div>
      <span class="badge">Dry run: mailbox stays unchanged</span>
    </div>

    <div id="login" class="card">
      <label>Approval password<br><input id="password" type="password"></label>
      <p><button class="primary" onclick="login()">Open screen</button></p>
      <p id="login-error" class="error"></p>
    </div>

    <div id="app" style="display:none">
      <div class="card">
        <div class="tabs">
          <button class="active" onclick="loadKind('intelligence', this)">Intelligence</button>
          <button onclick="loadKind('subscription', this)">Subscriptions</button>
          <button onclick="loadKind('storage', this)">Storage</button>
          <label class="muted"><input id="show-all" type="checkbox" onchange="reloadAll()"> Show Keep and Review items</label>
        </div>
        <div id="help" class="help"></div>
      </div>

      <div class="card">
        <div class="toolbar">
          <div>
            <h2>Pending</h2>
            <div id="pending-status" class="muted"></div>
          </div>
          <div>
            <button class="success" onclick="decideSelected('approve')">Approve selected</button>
            <button class="danger" onclick="decideSelected('reject')">Reject selected</button>
          </div>
        </div>
        <p id="select-error" class="error"></p>
        <table>
          <thead>
            <tr>
              <th class="check-col"><input id="select-all" type="checkbox" onchange="toggleSelectAll(this.checked)" title="Select all"></th>
              <th>Action</th><th>Item</th><th>Recommended</th><th>Reason</th><th>Decision</th>
            </tr>
          </thead>
          <tbody id="pending-rows"></tbody>
        </table>
        <div class="pager" style="margin-top:12px">
          <label>Rows
            <select id="pending-size" onchange="changeSize('pending')">
              <option value="10">10</option>
              <option value="20" selected>20</option>
              <option value="30">30</option>
              <option value="50">50</option>
            </select>
          </label>
          <button onclick="changePage('pending', -1)">Previous</button>
          <span id="pending-page" class="muted"></span>
          <button onclick="changePage('pending', 1)">Next</button>
        </div>
      </div>

      <div class="card">
        <div class="toolbar">
          <div>
            <h2>Decided</h2>
            <div id="decided-status" class="muted"></div>
          </div>
        </div>
        <table>
          <thead>
            <tr><th>Item</th><th>Chosen action</th><th>Recommended</th><th>Reason</th><th>Decision</th></tr>
          </thead>
          <tbody id="decided-rows"></tbody>
        </table>
        <div class="pager" style="margin-top:12px">
          <label>Rows
            <select id="decided-size" onchange="changeSize('decided')">
              <option value="10">10</option>
              <option value="20" selected>20</option>
              <option value="30">30</option>
              <option value="50">50</option>
            </select>
          </label>
          <button onclick="changePage('decided', -1)">Previous</button>
          <span id="decided-page" class="muted"></span>
          <button onclick="changePage('decided', 1)">Next</button>
        </div>
      </div>
    </div>
  </div>
  <div id="toast" class="toast"></div>
  <script>
    let currentKind = 'intelligence';
    const pages = { pending: 1, decided: 1 };
    const helpText = {
      intelligence: 'Check one or more actions. Unsubscribe can be combined with archive or trash. Approve saves the checked actions. Reject records that the email should stay as it is. Right now both choices only save the decision.',
      subscription: 'Check the sender action you want, such as unsubscribe, keep, review, or ignore. Approve saves that choice. Reject records that you do not want the recommendation used. Right now both choices only save the decision.',
      storage: 'Check keep, archive, trash, or review. Approve saves the checked action. Reject records that the email should be kept. Right now both choices only save the decision.'
    };
    const actionOptions = {
      intelligence: ['keep', 'review', 'archive', 'trash', 'unsubscribe'],
      subscription: ['unsubscribe', 'keep', 'review', 'ignore'],
      storage: ['keep', 'archive', 'trash', 'review']
    };

    async function login() {
      const password = document.getElementById('password').value;
      const response = await fetch('/approvals/login', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({password})
      });
      if (!response.ok) {
        document.getElementById('login-error').textContent = 'Invalid password';
        return;
      }
      document.getElementById('login').style.display = 'none';
      document.getElementById('app').style.display = 'block';
      reloadAll();
    }
    function loadKind(kind, button) {
      currentKind = kind;
      pages.pending = 1;
      pages.decided = 1;
      document.querySelectorAll('.tabs button').forEach(el => el.classList.remove('active'));
      button.classList.add('active');
      reloadAll();
    }
    function selectedItems() {
      return Array.from(document.querySelectorAll('.row-select:checked')).map(el => ({
        id: el.value,
        actions: rowActions(el.value)
      }));
    }
    function rowActions(id) {
      return Array.from(document.querySelectorAll(`.action-pick[data-id="${CSS.escape(id)}"]:checked`)).map(el => el.value);
    }
    function defaultActions(item) {
      const recommended = String(item.action || 'review').toLowerCase();
      if (recommended.includes('unsub')) return ['unsubscribe'];
      if (recommended.includes('trash') || recommended.includes('delete')) return ['trash'];
      if (recommended.includes('archive')) return ['archive'];
      if ((actionOptions[currentKind] || []).includes(recommended)) return [recommended];
      return [recommended];
    }
    function actionPicker(item) {
      const selected = new Set(defaultActions(item));
      const options = Array.from(new Set([...(actionOptions[currentKind] || []), ...selected]));
      return `<div class="action-picks">${options.map(option => `
        <label><input class="action-pick" type="checkbox" data-id="${escapeHtml(item.id)}" value="${escapeHtml(option)}" ${selected.has(option) ? 'checked' : ''} onchange="syncActionPicks(this)"> ${escapeHtml(option)}</label>
      `).join('')}</div>`;
    }
    function syncActionPicks(changed) {
      const boxes = Array.from(document.querySelectorAll(`.action-pick[data-id="${CSS.escape(changed.dataset.id)}"]`));
      if (!changed.checked) return;
      const exclusive = ['keep', 'review', 'ignore'];
      boxes.forEach(box => {
        if (box === changed) return;
        if (exclusive.includes(changed.value) || exclusive.includes(box.value)) box.checked = false;
        if ((changed.value === 'archive' && box.value === 'trash') || (changed.value === 'trash' && box.value === 'archive')) box.checked = false;
      });
    }
    function toggleSelectAll(checked) {
      document.querySelectorAll('.row-select').forEach(el => {
        el.checked = checked;
        el.closest('tr').classList.toggle('selected', checked);
      });
    }
    function syncSelectAll() {
      const boxes = Array.from(document.querySelectorAll('.row-select'));
      const selectAll = document.getElementById('select-all');
      selectAll.checked = boxes.length > 0 && boxes.every(el => el.checked);
      selectAll.indeterminate = boxes.some(el => el.checked) && !selectAll.checked;
      boxes.forEach(el => el.closest('tr').classList.toggle('selected', el.checked));
    }
    function changeSize(section) {
      pages[section] = 1;
      reloadSection(section);
    }
    function changePage(section, delta) {
      pages[section] = Math.max(1, pages[section] + delta);
      reloadSection(section);
    }
    function showToast(message) {
      const toast = document.getElementById('toast');
      toast.textContent = message;
      toast.style.display = 'block';
      setTimeout(() => { toast.style.display = 'none'; }, 2200);
    }
    async function reloadAll() {
      document.getElementById('help').textContent = helpText[currentKind];
      await Promise.all([reloadSection('pending'), reloadSection('decided')]);
    }
    async function reloadSection(section) {
      const showAll = document.getElementById('show-all').checked;
      const size = document.getElementById(section + '-size').value;
      const response = await fetch(`/v1/approvals/items?kind=${currentKind}&all=${showAll}&status=${section}&page=${pages[section]}&page_size=${size}`);
      if (response.status === 401) {
        document.getElementById('app').style.display = 'none';
        document.getElementById('login').style.display = 'block';
        return;
      }
      const payload = await response.json();
      if (payload.page > payload.pages) {
        pages[section] = payload.pages;
        return reloadSection(section);
      }
      pages[section] = payload.page;
      const rows = payload.items || [];
      document.getElementById(section + '-status').textContent = `${payload.total} item(s)`;
      document.getElementById(section + '-page').textContent = `Page ${payload.page} of ${payload.pages}`;
      if (section === 'pending') {
        document.getElementById('select-error').textContent = '';
        document.getElementById('select-all').checked = false;
        document.getElementById('select-all').indeterminate = false;
        document.getElementById('pending-rows').innerHTML = rows.map(item => pendingRow(item)).join('')
          || '<tr><td colspan="6">No pending items.</td></tr>';
      } else {
        document.getElementById('decided-rows').innerHTML = rows.map(item => decidedRow(item)).join('')
          || '<tr><td colspan="5">No decided items yet.</td></tr>';
      }
    }
    function itemCell(item) {
      return `
        <strong>${escapeHtml(item.subject || item.sender || item.target_id)}</strong>
        <div class="muted">${escapeHtml(item.sender || '')}</div>
        ${item.gmail_link ? `<div><a href="${escapeHtml(item.gmail_link)}" target="_blank" rel="noopener">Open in Gmail</a></div>` : ''}
      `;
    }
    function pendingRow(item) {
      return `
        <tr>
          <td class="check-col"><input class="row-select" type="checkbox" value="${escapeHtml(item.id)}" onchange="syncSelectAll()"></td>
          <td>${actionPicker(item)}</td>
          <td>${itemCell(item)}</td>
          <td><span class="chip ${escapeHtml(item.action || '')}">${escapeHtml(item.action || '')}</span></td>
          <td>${escapeHtml(item.reason || '')}</td>
          <td>
            <button class="success" onclick="decide('${item.id}', 'approve')">Approve</button>
            <button class="danger" onclick="decide('${item.id}', 'reject')">Reject</button>
          </td>
        </tr>
      `;
    }
    function decidedRow(item) {
      return `
        <tr>
          <td>${itemCell(item)}</td>
          <td>${(item.chosen_actions || String(item.chosen_action || item.action || '').split(',')).map(action => `<span class="chip ${escapeHtml(String(action).trim())}">${escapeHtml(String(action).trim())}</span>`).join(' ')}</td>
          <td><span class="chip ${escapeHtml(item.action || '')}">${escapeHtml(item.action || '')}</span></td>
          <td>${escapeHtml(item.reason || '')}</td>
          <td><span class="chip ${escapeHtml(item.decision || '')}">${escapeHtml(item.decision || '')}</span></td>
        </tr>
      `;
    }
    async function decide(id, decision) {
      const actions = rowActions(id);
      if (decision === 'approve' && !actions.length) {
        document.getElementById('select-error').textContent = 'Check at least one action.';
        return;
      }
      await fetch('/v1/approvals/decide', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({id, decision, actions})
      });
      showToast(decision === 'approve' ? 'Approved and moved to Decided' : 'Rejected and moved to Decided');
      reloadAll();
    }
    async function decideSelected(decision) {
      const items = selectedItems();
      if (!items.length) {
        document.getElementById('select-error').textContent = 'Select at least one item.';
        return;
      }
      if (decision === 'approve' && items.some(item => !item.actions.length)) {
        document.getElementById('select-error').textContent = 'Check at least one action on each selected row.';
        return;
      }
      const response = await fetch('/v1/approvals/decide-bulk', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({items, decision})
      });
      if (!response.ok) {
        document.getElementById('select-error').textContent = 'Could not record the selected decisions.';
        return;
      }
      showToast(`${items.length} item(s) moved to Decided`);
      reloadAll();
    }
    function escapeHtml(value) {
      return String(value || '').replace(/[&<>"']/g, ch => ({
        '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
      }[ch]));
    }
    fetch('/v1/approvals/items?kind=intelligence&status=pending').then(response => {
      if (response.ok) {
        document.getElementById('login').style.display = 'none';
        document.getElementById('app').style.display = 'block';
        reloadAll();
      }
    });
  </script>
</body>
</html>
"""
