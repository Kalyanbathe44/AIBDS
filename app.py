import os
import sqlite3
from flask import Flask, g, jsonify, render_template, request

app = Flask(__name__)
DB_PATH = os.path.join(app.root_path, "crud.db")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(error):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT 'General',
            status TEXT NOT NULL DEFAULT 'Pending',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    conn.close()


@app.route("/")
def index():
    return render_template("index.html")


# READ all items
@app.get("/api/items")
def get_items():
    db = get_db()
    rows = db.execute("SELECT * FROM items ORDER BY id DESC").fetchall()
    return jsonify([dict(row) for row in rows])


# READ single item by ID
@app.get("/api/items/<int:item_id>")
def get_item(item_id):
    db = get_db()
    row = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        return jsonify({"error": "Item not found"}), 404
    return jsonify(dict(row))


# CREATE new item
@app.post("/api/items")
def create_item():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    category = (data.get("category") or "General").strip() or "General"
    status = data.get("status") or "Pending"

    if not title:
        return jsonify({"error": "Title is required"}), 400

    db = get_db()
    cursor = db.execute(
        "INSERT INTO items (title, category, status) VALUES (?, ?, ?)",
        (title, category, status),
    )
    db.commit()

    row = db.execute("SELECT * FROM items WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return jsonify(dict(row)), 201


# UPDATE existing item
@app.put("/api/items/<int:item_id>")
def update_item(item_id):
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    category = (data.get("category") or "General").strip() or "General"
    status = data.get("status") or "Pending"

    if not title:
        return jsonify({"error": "Title is required"}), 400

    db = get_db()
    cursor = db.execute(
        "UPDATE items SET title = ?, category = ?, status = ? WHERE id = ?",
        (title, category, status, item_id),
    )
    db.commit()

    if cursor.rowcount == 0:
        return jsonify({"error": "Item not found"}), 404

    row = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    return jsonify(dict(row))


# DELETE item
@app.delete("/api/items/<int:item_id>")
def delete_item(item_id):
    db = get_db()
    cursor = db.execute("DELETE FROM items WHERE id = ?", (item_id,))
    db.commit()

    if cursor.rowcount == 0:
        return jsonify({"error": "Item not found"}), 404

    return jsonify({"deleted": True, "id": item_id})


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)