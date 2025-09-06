from flask import Flask, request, redirect, url_for, render_template_string, flash
import sqlite3
import datetime as dt

DB = "blog.db"
app = Flask(__name__)
app.secret_key = "dev-key"  # for flash messages


def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


BASE = """
<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>Mini Blog</title>
  <style>
    body{font-family: system-ui, Arial; max-width: 840px; margin: 2rem auto; padding: 0 1rem;}
    header{display:flex; justify-content:space-between; align-items:center;}
    a.button, button{padding: .5rem .8rem; border: 1px solid #ccc; background:#f8f8f8; cursor:pointer;}
    form{margin:1rem 0;}
    input[type=text], textarea{width:100%; padding:.6rem;}
    .post{border:1px solid #eee; padding:1rem; margin:.6rem 0;}
    .muted{color:#666; font-size:.9rem}
  </style>
</head>
<body>
<header>
  <h1><a href="{{ url_for('index') }}">Mini Blog</a></h1>
  <a class="button" href="{{ url_for('create') }}">+ New Post</a>
</header>
{% with messages = get_flashed_messages() %}
  {% if messages %}
    <ul>
      {% for m in messages %}<li>{{ m }}</li>{% endfor %}
    </ul>
  {% endif %}
{% endwith %}
<hr>
{{ body|safe }}
</body>
</html>
"""


@app.route("/")
def index():
    with get_db() as con:
        rows = con.execute("SELECT id, title, content, created_at FROM posts ORDER BY id DESC").fetchall()
    body = ["<div class='post'>\n" \
            f"  <h3><a href='{url_for('detail', post_id=r['id'])}'>{r['title']}</a></h3>" \
            f"  <div class='muted'>Posted {r['created_at']}</div>" \
            f"  <p>{(r['content'][:220] + ('…' if len(r['content'])>220 else ''))}</p>" \
            "</div>" for r in rows]
    return render_template_string(BASE, body="\n".join(body))


@app.route("/create", methods=["GET", "POST"])
def create():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        if not title or not content:
            flash("Title and content required")
        else:
            with get_db() as con:
                con.execute(
                    "INSERT INTO posts (title, content, created_at) VALUES (?, ?, ?)",
                    (title, content, dt.datetime.now().strftime("%Y-%m-%d %H:%M")),
                )
            flash("Post created!")
            return redirect(url_for("index"))

    form = """
    <h2>New Post</h2>
    <form method="post">
      <input type="text" name="title" placeholder="Title" required>
      <textarea name="content" rows="8" placeholder="Write your post…" required></textarea>
      <button type="submit">Publish</button>
      <a class="button" href="{{ url_for('index') }}">Cancel</a>
    </form>
    """
    return render_template_string(BASE, body=form)


@app.route("/post/<int:post_id>")
def detail(post_id):
    with get_db() as con:
        row = con.execute("SELECT id, title, content, created_at FROM posts WHERE id=?", (post_id,)).fetchone()
    if not row:
        return render_template_string(BASE, body="<p>Post not found.</p>")

    body = f"""
    <article class='post'>
      <h2>{row['title']}</h2>
      <div class='muted'>Posted {row['created_at']}</div>
      <p>{row['content']}</p>
      <form method='post' action='{url_for('delete', post_id=row['id'])}' onsubmit='return confirm("Delete this post?")'>
        <a class='button' href='{url_for('edit', post_id=row['id'])}'>Edit</a>
        <button type='submit'>Delete</button>
      </form>
    </article>
    """
    return render_template_string(BASE, body=body)


@app.route("/post/<int:post_id>/edit", methods=["GET", "POST"])
def edit(post_id):
    with get_db() as con:
        row = con.execute("SELECT id, title, content FROM posts WHERE id=?", (post_id,)).fetchone()
    if not row:
        return render_template_string(BASE, body="<p>Post not found.</p>")

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        if not title or not content:
            flash("Both fields required")
        else:
            with get_db() as con:
                con.execute("UPDATE posts SET title=?, content=? WHERE id=?", (title, content, post_id))
            flash("Post updated!")
            return redirect(url_for("detail", post_id=post_id))

    form = f"""
    <h2>Edit Post</h2>
    <form method="post">
      <input type="text" name="title" value="{row['title']}" required>
      <textarea name="content" rows="8" required>{row['content']}</textarea>
      <button type="submit">Save</button>
      <a class="button" href="{url_for('detail', post_id=post_id)}">Cancel</a>
    </form>
    """
    return render_template_string(BASE, body=form)


@app.route("/post/<int:post_id>", methods=["POST"])
def delete(post_id):
    with get_db() as con:
        con.execute("DELETE FROM posts WHERE id=?", (post_id,))
    flash("Post deleted")
    return redirect(url_for("index"))


# 🚀 Entry point
if __name__ == "__main__":
    init_db()   # create table if not exists
    app.run(debug=True)

