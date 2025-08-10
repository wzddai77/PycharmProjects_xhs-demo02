from flask import Blueprint, render_template, redirect, url_for, flash, session, request
from functools import wraps
import pymysql
from .db import get_conn

bp = Blueprint("main", __name__)

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("uid"):
            flash("请先登录。", "error")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped

@bp.route("/", methods=["GET"])
def home():
    return redirect(url_for("auth.register"))

@bp.route("/me", methods=["GET"])
@login_required
def me():
    display = session.get("nickname") or session.get("username")
    posts = []
    try:
        with get_conn().cursor(pymysql.cursors.DictCursor) as cur:
            cur.execute("""
                SELECT id, content, created_at
                FROM posts
                WHERE user_id=%s
                ORDER BY created_at DESC
                LIMIT 100
            """, (session.get("uid"),))
            posts = cur.fetchall()
    except Exception as e:
        flash(f"读取帖子失败：{e}", "error")

    return render_template(
        "me.html",
        display_name=display,
        username=session.get("username"),
        nickname=session.get("nickname"),
        posts=posts
    )

@bp.route("/post", methods=["POST"])
@login_required
def create_post():
    content = (request.form.get("content") or "").strip()
    if not content:
        flash("内容不能为空。", "error")
        return redirect(url_for("main.me"))
    if len(content) > 2000:
        flash("内容过长（最多2000字）。", "error")
        return redirect(url_for("main.me"))

    try:
        with get_conn().cursor() as cur:
            cur.execute("INSERT INTO posts (user_id, content) VALUES (%s,%s)", (session["uid"], content))
        flash("发布成功！", "success")
    except Exception as e:
        flash(f"发布失败：{e}", "error")
    return redirect(url_for("main.me"))

@bp.route("/post/<int:post_id>/delete", methods=["POST"])
@login_required
def delete_post(post_id: int):
    try:
        with get_conn().cursor() as cur:
            cur.execute("DELETE FROM posts WHERE id=%s AND user_id=%s", (post_id, session["uid"]))
            if cur.rowcount:
                flash("已删除。", "success")
            else:
                flash("删除失败：不存在或无权限。", "error")
    except Exception as e:
        flash(f"删除失败：{e}", "error")
    return redirect(url_for("main.me"))
