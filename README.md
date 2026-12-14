# Flowstate – Kanban Task & Bug Tracker (Python DSA Edition)

A Flask-based Kanban board with a dark green interface and demonstrable DSA operations.

## Features
- Create, edit, delete and move tasks/bugs across four Kanban columns.
- Set priority and assignee.
- Linear search by title or ID.
- Binary search by numeric task ID (the function sorts IDs before searching).
- Sorting by priority, title or ID.
- FIFO pending-task queue.
- LIFO recent-action stack.
- JSON file persistence in `data.json` (created automatically).

## Requirements
- Python 3.9 or newer
- pip

## Run on Windows
1. Extract the ZIP.
2. Open the extracted `Flowstate-Python` folder.
3. Open Command Prompt in that folder.
4. Create a virtual environment (recommended):

   ```bat
   py -m venv .venv
   .venv\Scripts\activate
   ```

5. Install dependencies:

   ```bat
   py -m pip install -r requirements.txt
   ```

6. Start the server:

   ```bat
   py app.py
   ```

7. Open **http://127.0.0.1:5000** in Chrome.

Stop the server with `Ctrl + C`.

## Project structure
```text
Flowstate-Python/
├── app.py
├── requirements.txt
├── README.md
├── data.json             # created automatically after first change
├── templates/
│   └── index.html
└── static/
    ├── css/style.css
    └── js/app.js
```

## DSA concepts
- **Linear Search:** checks each issue for a matching title or ID; O(n).
- **Binary Search:** searches a sorted list of issue IDs; O(log n) after sorting.
- **Sorting:** Python sorting by priority, title or ID.
- **Queue:** backlog task IDs are enqueued and processed FIFO.
- **Stack:** recent actions are pushed and popped LIFO.

## Notes
- This is a learning/demo project. The Flask development server is intended for local development, not production deployment.
- The app stores its current data in a local JSON file. For a multi-user production deployment, use a database and a production WSGI server.
- The Google Fonts import requires internet access; the app otherwise works with system fonts.
