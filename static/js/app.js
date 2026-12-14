const $ = (id) => document.getElementById(id);
const dialog = $("issueDialog");
let currentIssues = [];

async function api(url, options = {}) {
  const response = await fetch(url, {
    headers: {"Content-Type": "application/json"},
    ...options
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Something went wrong.");
  return data;
}
function message(text, error = false) {
  $("message").textContent = text;
  $("message").classList.toggle("error", error);
}
function escapeHtml(value = "") {
  return String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
function renderIssues(issues) {
  currentIssues = issues;
  document.querySelectorAll(".column").forEach(column => {
    const status = column.dataset.status;
    const items = issues.filter(issue => issue.status === status);
    column.querySelector(".count").textContent = items.length;
    const cards = column.querySelector(".cards");
    cards.innerHTML = items.length ? items.map(issue => `
      <article class="issue">
        <div class="issue-top"><span class="issue-id">#${issue.id}</span><span class="kind">${escapeHtml(issue.kind)}</span></div>
        <h3>${escapeHtml(issue.title)}</h3>
        ${issue.description ? `<p>${escapeHtml(issue.description)}</p>` : ""}
        <div class="issue-meta"><span>${escapeHtml(issue.assignee || "Unassigned")}</span><span class="priority ${issue.priority}">${issue.priority}</span></div>
        <div class="issue-actions">
          <button data-edit="${issue.id}">Edit</button>
          <button data-delete="${issue.id}">Delete</button>
          <select class="move-select" data-move="${issue.id}" aria-label="Move issue">
            ${["BACKLOG","IN_PROGRESS","REVIEW","DONE"].map(s => `<option value="${s}" ${s===issue.status?"selected":""}>${s.replace("_"," ")}</option>`).join("")}
          </select>
        </div>
      </article>`).join("") : `<div class="empty">Nothing here yet.</div>`;
  });
}
async function loadIssues() {
  try {
    const data = await api(`/api/issues?sort=${encodeURIComponent($("sortSelect").value)}`);
    renderIssues(data.issues);
    await loadDsa();
  } catch (error) { message(error.message, true); }
}
async function loadDsa() {
  const data = await api("/api/dsa");
  $("queueValue").textContent = data.queue.length ? data.queue.map(id => `#${id}`).join(" → ") : "Queue is empty";
  $("stackValue").textContent = data.stack.length ? data.stack[0].description : "No recent actions";
}
function openNew() {
  $("issueForm").reset(); $("issueId").value = ""; $("dialogTitle").textContent = "Create an issue";
  $("priority").value = "MEDIUM"; $("status").value = "BACKLOG"; dialog.showModal();
}
function openEdit(issue) {
  $("issueId").value = issue.id; $("title").value = issue.title;
  $("description").value = issue.description; $("kind").value = issue.kind;
  $("priority").value = issue.priority; $("assignee").value = issue.assignee;
  $("status").value = issue.status; $("dialogTitle").textContent = `Edit issue #${issue.id}`;
  dialog.showModal();
}
$("addBtn").addEventListener("click", openNew);
$("closeDialog").addEventListener("click", () => dialog.close());
$("issueForm").addEventListener("submit", async event => {
  event.preventDefault();
  const id = $("issueId").value;
  const payload = {
    title: $("title").value, description: $("description").value,
    kind: $("kind").value, priority: $("priority").value,
    assignee: $("assignee").value, status: $("status").value
  };
  try {
    await api(id ? `/api/issues/${id}` : "/api/issues", {
      method: id ? "PATCH" : "POST", body: JSON.stringify(payload)
    });
    dialog.close(); message(id ? "Issue updated." : "Issue created."); await loadIssues();
  } catch (error) { message(error.message, true); }
});
$("board").addEventListener("click", async event => {
  const editId = event.target.dataset.edit, deleteId = event.target.dataset.delete;
  if (editId) openEdit(currentIssues.find(item => item.id === Number(editId)));
  if (deleteId && confirm(`Delete issue #${deleteId}?`)) {
    try { await api(`/api/issues/${deleteId}`, {method:"DELETE"}); message("Issue deleted."); await loadIssues(); }
    catch (error) { message(error.message, true); }
  }
});
$("board").addEventListener("change", async event => {
  const id = event.target.dataset.move;
  if (!id) return;
  try { await api(`/api/issues/${id}`, {method:"PATCH", body:JSON.stringify({status:event.target.value})}); message(`Issue #${id} moved.`); await loadIssues(); }
  catch (error) { message(error.message, true); }
});
$("sortSelect").addEventListener("change", loadIssues);
async function runSearch() {
  const q = $("searchInput").value.trim();
  if (!q) { message("Enter a title or task ID to search.", true); return; }
  try {
    const data = await api(`/api/search?q=${encodeURIComponent(q)}&method=${$("searchMethod").value}`);
    renderIssues(data.results);
    message(`${data.results.length} result(s) using ${data.method} search.`);
  } catch (error) { message(error.message, true); }
}
$("searchBtn").addEventListener("click", runSearch);
$("searchInput").addEventListener("keydown", e => { if (e.key === "Enter") runSearch(); });
$("searchInput").addEventListener("input", e => { if (!e.target.value.trim()) loadIssues(); });
$("processQueue").addEventListener("click", async () => {
  try { const result = await api("/api/dsa/queue/pop", {method:"POST"}); message(`Processed task #${result.processed_id} from the queue.`); await loadIssues(); }
  catch (error) { message(error.message, true); }
});
$("popStack").addEventListener("click", async () => {
  try { const result = await api("/api/dsa/stack/pop", {method:"POST"}); message(`Removed latest action: ${result.removed_action.description}`); await loadDsa(); }
  catch (error) { message(error.message, true); }
});
loadIssues();
