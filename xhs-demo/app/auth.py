from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
import pymysql
import re
from datetime import datetime
from .db import get_conn

bp = Blueprint("auth", __name__)

def valid_email(email: str) -> bool:
    return re.match(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$", email or "") is not None

def valid_phone(phone: str) -> bool:
    return re.match(r"^[0-9+\-\s]{6,20}$", phone or "") is not None

@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html", now=datetime.now().date().isoformat())

    # POST
    f = request.form
    username = (f.get("username") or "").strip()
    nickname = (f.get("nickname") or "").strip() or None
    phone = (f.get("phone") or "").strip() or None
    email = (f.get("email") or "").strip() or None
    gender = f.get("gender") or "other"
    birthday = (f.get("birthday") or "").strip() or None
    password = f.get("password") or ""
    confirm = f.get("confirm") or ""
    agree = 1 if f.get("agree") == "1" else 0

    # 校验
    if not username:
        flash("用户名必填。", "error"); return redirect(url_for("auth.register"))
    if len(username) > 32:
        flash("用户名过长。", "error"); return redirect(url_for("auth.register"))
    if password != confirm:
        flash("两次输入的密码不一致。", "error"); return redirect(url_for("auth.register"))
    if len(password) < 6:
        flash("密码至少 6 位。", "error"); return redirect(url_for("auth.register"))
    if email and not valid_email(email):
        flash("邮箱格式不正确。", "error"); return redirect(url_for("auth.register"))
    if phone and not valid_phone(phone):
        flash("手机号格式不正确。", "error"); return redirect(url_for("auth.register"))
    if birthday:
        try:
            datetime.strptime(birthday, "%Y-%m-%d")
        except ValueError:
            flash("生日日期格式不正确。", "error"); return redirect(url_for("auth.register"))
    if agree != 1:
        flash("请勾选并同意用户协议及隐私政策。", "error"); return redirect(url_for("auth.register"))

    pwd_hash = generate_password_hash(password)

    try:
        with get_conn().cursor() as cur:
            cur.execute("""
                INSERT INTO users (username, nickname, phone, email, gender, birthday, password_hash, agree_tos)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
            """, (username, nickname, phone, email, gender, birthday, pwd_hash, agree))
        flash("注册成功！现在可以登录了。", "success")
        return redirect(url_for("auth.login"))
    except pymysql.err.IntegrityError as e:
        msg = str(e)
        if "uk_phone" in msg:
            flash("该手机号已被注册。", "error")
        elif "uk_email" in msg:
            flash("该邮箱已被注册。", "error")
        elif "uk_username" in msg:
            flash("该用户名已被占用。", "error")
        else:
            flash("用户名/手机号/邮箱可能已存在。", "error")
        return redirect(url_for("auth.register"))
    except Exception as e:
        flash(f"服务器错误：{e}", "error")
        return redirect(url_for("auth.register"))

@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    identifier = (request.form.get("identifier") or "").strip()
    password = request.form.get("password") or ""
    if not identifier or not password:
        flash("请输入账号和密码。", "error"); return redirect(url_for("auth.login"))

    try:
        with get_conn().cursor(pymysql.cursors.DictCursor) as cur:
            cur.execute("""
                SELECT id, username, nickname, email, phone, password_hash, created_at
                FROM users
                WHERE username=%s OR email=%s OR phone=%s
                LIMIT 1
            """, (identifier, identifier, identifier))
            row = cur.fetchone()
    except Exception as e:
        flash(f"服务器错误：{e}", "error")
        return redirect(url_for("auth.login"))

    if not row:
        flash("账号不存在。", "error"); return redirect(url_for("auth.login"))
    if not check_password_hash(row["password_hash"], password):
        flash("密码不正确。", "error"); return redirect(url_for("auth.login"))

    # 登录成功
    session["uid"] = row["id"]
    session["username"] = row["username"]
    session["nickname"] = row["nickname"]
    flash("登录成功！", "success")
    next_url = request.args.get("next") or url_for("main.me")
    return redirect(next_url)

@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("您已退出登录。", "success")
    return redirect(url_for("auth.login"))
