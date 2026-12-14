from flask import Flask, render_template, request, jsonify
from pathlib import Path
import json
from datetime import datetime

app = Flask(__name__)
DATA_FILE = Path(__file__).with_name("data.json")

COLUMNS = ["BACKLOG", "IN_PROGRESS", "REVIEW", "DONE"]
PRIORITIES = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]

def load_data():
    if not DATA_FILE.exists():
        return {"issues": [], "next_id": 1, "action_stack": [], "pending_queue": []}
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        data.setdefault("issues", [])
        data.setdefault("next_id", 1)
        data.setdefault("action_stack", [])
        data.setdefault("pending_queue", [])
        return data
    except (json.JSONDecodeError, OSError):
        return {"issues": [], "next_id": 1, "action_stack": [], "pending_queue": []}

def save_data(data):
    DATA_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

def record_action(data, description):
    # Stack: newest action is placed at the end (LIFO).
    data["action_stack"].append({
        "description": description,
        "time": datetime.now().strftime("%H:%M:%S")
    })
    data["action_stack"] = data["action_stack"][-20:]

def linear_search(issues, query):
    """Return all issues whose title or ID contains the query."""
    q = str(query).strip().lower()
    if not q:
        return []
    return [issue for issue in issues
            if q in issue["title"].lower() or q in str(issue["id"])]

def binary_search_by_id(issues, target):
    """Binary search an ID in an ID-sorted list. Returns issue or None."""
    ordered = sorted(issues, key=lambda item: item["id"])
    low, high = 0, len(ordered) - 1
    while low <= high:
        mid = (low + high) // 2
        current = ordered[mid]["id"]
        if current == target:
            return ordered[mid]
        if current < target:
            low = mid + 1
        else:
            high = mid - 1
    return None

def sort_issues(issues, key="priority"):
    priority_rank = {name: index for index, name in enumerate(PRIORITIES)}
    if key == "title":
        return sorted(issues, key=lambda item: item["title"].lower())
    if key == "id":
        return sorted(issues, key=lambda item: item["id"])
    return sorted(issues, key=lambda item: priority_rank.get(item["priority"], 1))

@app.get("/")
def index():
    return render_template("index.html")

@app.get("/api/issues")
def get_issues():
    data = load_data()
    issues = data["issues"]
    sort_by = request.args.get("sort", "id")
    return jsonify({"issues": sort_issues(issues, sort_by), "columns": COLUMNS})

@app.post("/api/issues")
def create_issue():
    payload = request.get_json(silent=True) or {}
    title = str(payload.get("title", "")).strip()
    if not title:
        return jsonify({"error": "Task title is required."}), 400
    data = load_data()
    issue = {
        "id": data["next_id"],
        "title": title[:100],
        "description": str(payload.get("description", "")).strip()[:500],
        "kind": "BUG" if payload.get("kind") == "BUG" else "TASK",
        "priority": payload.get("priority") if payload.get("priority") in PRIORITIES else "MEDIUM",
        "assignee": str(payload.get("assignee", "")).strip()[:60],
        "status": payload.get("status") if payload.get("status") in COLUMNS else "BACKLOG",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M")
    }
    data["next_id"] += 1
    data["issues"].append(issue)
    record_action(data, f"Created {issue['kind'].lower()} #{issue['id']}")
    # Queue: newly created backlog items enter the pending FIFO queue.
    if issue["status"] == "BACKLOG":
        data["pending_queue"].append(issue["id"])
    save_data(data)
    return jsonify(issue), 201

@app.patch("/api/issues/<int:issue_id>")
def update_issue(issue_id):
    payload = request.get_json(silent=True) or {}
    data = load_data()
    issue = binary_search_by_id(data["issues"], issue_id)
    if issue is None:
        return jsonify({"error": "Issue not found."}), 404
    if "title" in payload:
        title = str(payload["title"]).strip()
        if not title:
            return jsonify({"error": "Task title cannot be empty."}), 400
        issue["title"] = title[:100]
    if "description" in payload:
        issue["description"] = str(payload["description"]).strip()[:500]
    if "assignee" in payload:
        issue["assignee"] = str(payload["assignee"]).strip()[:60]
    if payload.get("priority") in PRIORITIES:
        issue["priority"] = payload["priority"]
    if payload.get("status") in COLUMNS:
        issue["status"] = payload["status"]
        if issue_id in data["pending_queue"] and issue["status"] != "BACKLOG":
            data["pending_queue"].remove(issue_id)
        elif issue["status"] == "BACKLOG" and issue_id not in data["pending_queue"]:
            data["pending_queue"].append(issue_id)
    record_action(data, f"Updated issue #{issue_id}")
    save_data(data)
    return jsonify(issue)

@app.delete("/api/issues/<int:issue_id>")
def delete_issue(issue_id):
    data = load_data()
    before = len(data["issues"])
    data["issues"] = [item for item in data["issues"] if item["id"] != issue_id]
    if len(data["issues"]) == before:
        return jsonify({"error": "Issue not found."}), 404
    data["pending_queue"] = [item for item in data["pending_queue"] if item != issue_id]
    record_action(data, f"Deleted issue #{issue_id}")
    save_data(data)
    return jsonify({"message": "Issue deleted."})

@app.get("/api/search")
def search():
    data = load_data()
    query = request.args.get("q", "")
    method = request.args.get("method", "linear")
    if method == "binary":
        try:
            found = binary_search_by_id(data["issues"], int(query))
            results = [found] if found else []
        except ValueError:
            return jsonify({"error": "Binary search requires a numeric task ID."}), 400
    else:
        results = linear_search(data["issues"], query)
    return jsonify({"results": results, "method": method})

@app.get("/api/dsa")
def dsa_status():
    data = load_data()
    return jsonify({
        "queue": data["pending_queue"],
        "stack": list(reversed(data["action_stack"])),
        "queue_front": data["pending_queue"][0] if data["pending_queue"] else None,
        "stack_top": data["action_stack"][-1] if data["action_stack"] else None
    })

@app.post("/api/dsa/queue/pop")
def queue_pop():
    data = load_data()
    if not data["pending_queue"]:
        return jsonify({"error": "The pending-task queue is empty."}), 400
    issue_id = data["pending_queue"].pop(0)  # FIFO
    record_action(data, f"Processed queue item #{issue_id}")
    save_data(data)
    return jsonify({"processed_id": issue_id, "queue": data["pending_queue"]})

@app.post("/api/dsa/stack/pop")
def stack_pop():
    data = load_data()
    if not data["action_stack"]:
        return jsonify({"error": "The action stack is empty."}), 400
    action = data["action_stack"].pop()  # LIFO
    save_data(data)
    return jsonify({"removed_action": action, "stack": list(reversed(data["action_stack"]))})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
