#!/usr/bin/env python3
"""智教云 · 智慧教育管理展示系统（零第三方依赖）。

运行：
    python app.py
访问：
    http://127.0.0.1:8000

实现内容：
- 管理员：学生 / 教师 / 课程基础数据管理（增删改查）
- 学生：个人首页、选课中心、我的课表、成绩与通过率
- 教师：教学概览、我的课程、学生名单与成绩录入
后端使用 Python 标准库 http.server，数据全部落在 SQLite 中（参数化 SQL）。
"""

from __future__ import annotations

import argparse
import json
import math
import re
import secrets
import sqlite3
import sys
import threading
import time
import traceback
from datetime import datetime
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import database as db

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
COOKIE_NAME = "smart_edu_session"
SESSION_TTL = 8 * 60 * 60  # 8 小时
MAX_BODY_BYTES = 1024 * 1024

PHONE_RE = re.compile(r"^1[3-9]\d{9}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
CODE_RE = re.compile(r"^[A-Za-z0-9_-]{2,20}$")

MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".ico": "image/x-icon",
    ".webp": "image/webp",
    ".txt": "text/plain; charset=utf-8",
}


class ApiError(Exception):
    def __init__(self, status: int, message: str, field: str | None = None):
        super().__init__(message)
        self.status = status
        self.message = message
        self.field = field


# ---------------------------------------------------------------------------
# 登录会话（内存保存，重启服务后需重新登录）
# ---------------------------------------------------------------------------

SESSIONS: dict[str, dict] = {}
SESSION_LOCK = threading.Lock()


def _new_session(user: sqlite3.Row) -> tuple[str, dict]:
    token = secrets.token_urlsafe(32)
    session = {
        "user_id": user["id"],
        "username": user["username"],
        "display_name": user["display_name"],
        "role": user["role"],
        "profile_id": user["profile_id"],
        "expires_at": time.time() + SESSION_TTL,
    }
    with SESSION_LOCK:
        SESSIONS[token] = session
    return token, session


def _lookup_session(token: str | None) -> dict | None:
    if not token:
        return None
    with SESSION_LOCK:
        session = SESSIONS.get(token)
        if session and session["expires_at"] > time.time():
            return dict(session)
        SESSIONS.pop(token, None)
    return None


def _drop_session(token: str | None) -> None:
    if token:
        with SESSION_LOCK:
            SESSIONS.pop(token, None)


# ---------------------------------------------------------------------------
# 数据校验（服务端是最后一道门，不能只依赖前端校验）
# ---------------------------------------------------------------------------


def _text(payload: dict, key: str, label: str, *, required: bool = True, max_len: int = 80, min_len: int = 0) -> str:
    value = payload.get(key, "")
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ApiError(400, f"{label}格式不正确", key)
    value = value.strip()
    if required and not value:
        raise ApiError(400, f"请填写{label}", key)
    if len(value) < min_len:
        raise ApiError(400, f"{label}至少需要 {min_len} 个字符", key)
    if len(value) > max_len:
        raise ApiError(400, f"{label}不能超过 {max_len} 个字符", key)
    return value


def _code(payload: dict, key: str, label: str) -> str:
    value = _text(payload, key, label, max_len=20).upper()
    if not CODE_RE.fullmatch(value):
        raise ApiError(400, f"{label}只能包含字母、数字、下划线和短横线（2–20 位）", key)
    return value


def _choice(payload: dict, key: str, label: str, choices: list[str]) -> str:
    value = _text(payload, key, label, max_len=80)
    if value not in choices:
        raise ApiError(400, f"请选择有效的{label}", key)
    return value


def _optional_phone(payload: dict, key: str = "phone") -> str:
    value = _text(payload, key, "手机号", required=False, max_len=20)
    if value and not PHONE_RE.fullmatch(value):
        raise ApiError(400, "请输入 11 位手机号", key)
    return value


def _optional_email(payload: dict, key: str = "email") -> str:
    value = _text(payload, key, "邮箱", required=False, max_len=100)
    if value and not EMAIL_RE.fullmatch(value):
        raise ApiError(400, "邮箱格式不正确", key)
    return value


def _integer(payload: dict, key: str, label: str, minimum: int, maximum: int) -> int:
    raw = payload.get(key)
    if isinstance(raw, bool) or raw is None or raw == "":
        raise ApiError(400, f"请填写{label}", key)
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ApiError(400, f"{label}必须是整数", key) from None
    if str(raw).strip() not in {str(value), f"{value}.0"} and not isinstance(raw, (int, float)):
        raise ApiError(400, f"{label}必须是整数", key)
    if value < minimum or value > maximum:
        raise ApiError(400, f"{label}需在 {minimum}–{maximum} 之间", key)
    return value


def _number(payload: dict, key: str, label: str, minimum: float, maximum: float) -> float:
    raw = payload.get(key)
    if isinstance(raw, bool) or raw is None or raw == "":
        raise ApiError(400, f"请填写{label}", key)
    try:
        value = float(raw)
    except (TypeError, ValueError):
        raise ApiError(400, f"{label}必须是数字", key) from None
    if not math.isfinite(value) or value < minimum or value > maximum:
        raise ApiError(400, f"{label}需在 {minimum:g}–{maximum:g} 之间", key)
    if abs(value * 2 - round(value * 2)) > 1e-9:
        raise ApiError(400, f"{label}须为 0.5 的倍数", key)
    return round(value, 1)


def _score_value(raw: object) -> float | None:
    """成绩：允许空值或 0–100 的数字，保留一位小数。"""
    if raw is None:
        return None
    if isinstance(raw, str):
        raw = raw.strip()
        if raw == "":
            return None
    if isinstance(raw, bool):
        raise ApiError(400, "成绩必须是 0–100 的数字")
    try:
        value = float(raw)
    except (TypeError, ValueError):
        raise ApiError(400, "成绩必须是 0–100 的数字") from None
    if not math.isfinite(value) or value < 0 or value > 100:
        raise ApiError(400, "成绩需在 0–100 之间")
    return round(value, 1)


def validate_student(payload: dict) -> dict:
    return {
        "student_no": _code(payload, "student_no", "学号"),
        "name": _text(payload, "name", "姓名", max_len=30),
        "gender": _choice(payload, "gender", "性别", db.GENDERS),
        "major": _choice(payload, "major", "专业", db.MAJORS),
        "grade": _choice(payload, "grade", "年级", db.GRADES),
        "class_name": _text(payload, "class_name", "班级", max_len=40),
        "phone": _optional_phone(payload),
        "email": _optional_email(payload),
    }


def validate_teacher(payload: dict) -> dict:
    return {
        "teacher_no": _code(payload, "teacher_no", "工号"),
        "name": _text(payload, "name", "姓名", max_len=30),
        "gender": _choice(payload, "gender", "性别", db.GENDERS),
        "title": _choice(payload, "title", "职称", db.TITLES),
        "department": _choice(payload, "department", "所属院系", db.DEPARTMENTS),
        "phone": _optional_phone(payload),
        "email": _optional_email(payload),
    }


def validate_course(payload: dict) -> dict:
    start_period = _integer(payload, "start_period", "上课节次", 1, 10)
    if start_period not in db.PERIOD_STARTS:
        raise ApiError(400, "上课节次只能选择第 1-2、3-4、5-6、7-8 或 9-10 节", "start_period")
    return {
        "course_code": _code(payload, "course_code", "课程编号"),
        "name": _text(payload, "name", "课程名称", max_len=60),
        "category": _choice(payload, "category", "课程类别", db.CATEGORIES),
        "credits": _number(payload, "credits", "学分", 0.5, 12),
        "hours": _integer(payload, "hours", "学时", 8, 300),
        "department": _choice(payload, "department", "开课院系", db.DEPARTMENTS),
        "teacher_id": _integer(payload, "teacher_id", "任课教师", 1, 2_000_000_000),
        "semester": _choice(payload, "semester", "开课学期", db.SEMESTERS),
        "capacity": _integer(payload, "capacity", "课容量", 1, 500),
        "weekday": _integer(payload, "weekday", "上课星期", 1, 7),
        "start_period": start_period,
        "classroom": _text(payload, "classroom", "上课教室", max_len=40),
        "description": _text(payload, "description", "课程简介", required=False, max_len=500),
    }


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------------------
# API 实现
# ---------------------------------------------------------------------------


class AppHandler(BaseHTTPRequestHandler):
    server_version = "SmartEdu/1.0"
    protocol_version = "HTTP/1.1"

    # ---------------------------- HTTP 入口 ----------------------------

    def do_GET(self) -> None:  # noqa: N802
        self._dispatch("GET")

    def do_POST(self) -> None:  # noqa: N802
        self._dispatch("POST")

    def do_PUT(self) -> None:  # noqa: N802
        self._dispatch("PUT")

    def do_DELETE(self) -> None:  # noqa: N802
        self._dispatch("DELETE")

    def _dispatch(self, method: str) -> None:
        try:
            parsed = urlsplit(self.path)
            path = parsed.path
            if path.startswith("/api/"):
                self._api(method, path, parse_qs(parsed.query))
            elif method == "GET":
                self._serve_static(path)
            else:
                self._send_json(405, {"message": "不支持的请求方法"})
        except ApiError as exc:
            payload = {"message": exc.message}
            if exc.field:
                payload["field"] = exc.field
            self._send_json(exc.status, payload)
        except sqlite3.IntegrityError as exc:
            # 正常情况下前置校验会拦住重复数据，这里是数据库层的兜底。
            self.log_error("IntegrityError: %s", exc)
            self._send_json(409, {"message": "数据冲突或不符合约束，请检查编号是否重复"})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:  # pragma: no cover - 防御性兜底
            traceback.print_exc()
            try:
                self._send_json(500, {"message": "服务器开小差了，请稍后再试"})
            except OSError:
                pass

    # ---------------------------- 通用响应 ----------------------------

    def _send_bytes(self, status: int, data: bytes, content_type: str, headers: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; font-src 'self' data:; connect-src 'self'; "
            "base-uri 'self'; form-action 'self'; frame-ancestors 'none'",
        )
        if headers:
            for key, value in headers.items():
                self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            try:
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def _send_json(self, status: int, payload: dict, headers: dict | None = None) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        merged = {"Cache-Control": "no-store"}
        if headers:
            merged.update(headers)
        self._send_bytes(status, data, "application/json; charset=utf-8", merged)

    def _read_json(self) -> dict:
        raw_length = self.headers.get("Content-Length", "0")
        try:
            length = int(raw_length)
        except ValueError:
            length = 0
        if length > MAX_BODY_BYTES:
            raise ApiError(413, "提交的内容过大")
        data = self.rfile.read(length) if length > 0 else b""
        if not data:
            return {}
        try:
            parsed = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ApiError(400, "请求内容不是合法的 JSON") from None
        if not isinstance(parsed, dict):
            raise ApiError(400, "请求内容格式不正确")
        return parsed

    # ---------------------------- 静态文件 ----------------------------

    def _serve_static(self, path: str) -> None:
        if path in ("/", "/index.html"):
            candidate = STATIC_DIR / "index.html"
        elif path == "/favicon.ico":
            # 没有单独准备 favicon 时返回 204，避免 404 噪音。
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        else:
            # 没有使用路径路由，所有页面都走 index.html 的 hash 路由。
            relative = path[len("/static/"):] if path.startswith("/static/") else path.lstrip("/")
            candidate = (STATIC_DIR / relative).resolve()
            if not candidate.is_relative_to(STATIC_DIR.resolve()) or not candidate.is_file():
                candidate = STATIC_DIR / "index.html"
        if not candidate.is_file():
            self._send_json(404, {"message": "页面不存在"})
            return
        content_type = MIME_TYPES.get(candidate.suffix.lower(), "application/octet-stream")
        data = candidate.read_bytes()
        self._send_bytes(200, data, content_type, {"Cache-Control": "no-cache"})

    # ---------------------------- 认证 ----------------------------

    def _token(self) -> str | None:
        raw = self.headers.get("Cookie", "")
        if not raw:
            return None
        cookie = SimpleCookie()
        try:
            cookie.load(raw)
        except Exception:
            return None
        morsel = cookie.get(COOKIE_NAME)
        return morsel.value if morsel else None

    def _session(self, required: bool = True) -> dict | None:
        session = _lookup_session(self._token())
        if not session and required:
            raise ApiError(401, "登录已过期，请重新登录")
        return session

    @staticmethod
    def _public_user(session: dict) -> dict:
        return {
            "id": session["user_id"],
            "username": session["username"],
            "display_name": session["display_name"],
            "role": session["role"],
            "profile_id": session["profile_id"],
        }

    @staticmethod
    def _require_role(session: dict, *roles: str) -> None:
        if session.get("role") not in roles:
            raise ApiError(403, "当前登录身份无权访问该功能")

    def _api(self, method: str, path: str, query: dict) -> None:
        # 无需登录的接口
        if method == "GET" and path == "/api/me":
            session = self._session(required=False)
            self._send_json(200, {"user": self._public_user(session) if session else None})
            return
        if method == "POST" and path == "/api/login":
            self._login()
            return
        if method == "POST" and path == "/api/logout":
            _drop_session(self._token())
            self._send_json(
                200,
                {"message": "已退出登录"},
                {"Set-Cookie": f"{COOKIE_NAME}=; Max-Age=0; Path=/; HttpOnly; SameSite=Lax"},
            )
            return

        # 以下接口都需要登录
        session = self._session(required=True)

        if path.startswith("/api/student/"):
            self._require_role(session, "student")
            self._student_api(session, method, path, query)
            return
        if path.startswith("/api/teacher/"):
            self._require_role(session, "teacher")
            self._teacher_api(session, method, path, query)
            return

        self._require_role(session, "admin")
        if path == "/api/options" and method == "GET":
            self._options()
            return
        if path == "/api/stats" and method == "GET":
            self._stats()
            return

        resource, item_id = self._parse_resource(path)
        if resource is None:
            raise ApiError(404, "接口不存在")
        collection = f"/api/{resource}"
        if path == collection and method == "GET":
            self._list(resource, query)
            return
        if path == collection and method == "POST":
            self._create(resource, self._read_json())
            return
        if item_id is not None:
            if method == "GET":
                self._get_item(resource, item_id)
                return
            if method == "PUT":
                self._update(resource, item_id, self._read_json())
                return
            if method == "DELETE":
                self._delete(resource, item_id)
                return
        raise ApiError(405, "不支持的请求方法")

    @staticmethod
    def _parse_resource(path: str) -> tuple[str | None, int | None]:
        parts = [part for part in path.split("/") if part]
        if len(parts) < 2 or parts[0] != "api":
            return None, None
        resource = parts[1]
        if resource not in {"students", "teachers", "courses"}:
            return None, None
        if len(parts) == 2:
            return resource, None
        if len(parts) == 3 and parts[2].isdigit():
            return resource, int(parts[2])
        raise ApiError(404, "接口不存在")

    def _login(self) -> None:
        payload = self._read_json()
        username = str(payload.get("username", "")).strip()
        password = str(payload.get("password", ""))
        role = str(payload.get("role", "")).strip()
        if not username or not password:
            raise ApiError(400, "请输入账号和密码")
        if role and role not in {"admin", "student", "teacher"}:
            raise ApiError(400, "登录身份不正确")
        conn = db.get_connection()
        try:
            user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        finally:
            conn.close()
        if (
            user is None
            or not db.verify_password(user["password_hash"], password)
            or (role and user["role"] != role)
        ):
            # 稍作停顿，降低暴力猜密码的效率（仅本地演示环境）。
            time.sleep(0.25)
            raise ApiError(401, "账号或密码不正确，或身份选择不匹配")
        token, session = _new_session(user)
        self._send_json(
            200,
            {"message": "登录成功", "user": self._public_user(session)},
            {"Set-Cookie": f"{COOKIE_NAME}={token}; Max-Age={SESSION_TTL}; Path=/; HttpOnly; SameSite=Lax"},
        )

    # ---------------------------- 学生端 API ----------------------------

    @staticmethod
    def _student_profile(conn: sqlite3.Connection, student_id: int) -> dict:
        row = conn.execute(
            """
            SELECT id, student_no, name, gender, major, grade, class_name, phone, email
            FROM students WHERE id = ?
            """,
            (student_id,),
        ).fetchone()
        if not row:
            raise ApiError(404, "学生档案不存在或已被删除")
        return dict(row)

    @staticmethod
    def _student_enrolled_courses(conn: sqlite3.Connection, student_id: int) -> list[dict]:
        rows = conn.execute(
            """
            SELECT c.id AS course_id, c.course_code, c.name, c.category, c.credits, c.hours, c.department,
                   c.semester, c.capacity, c.weekday, c.start_period, c.classroom, c.description,
                   t.name AS teacher_name, t.title AS teacher_title, t.teacher_no AS teacher_no,
                   e.score, e.selected_at, e.updated_at AS grade_updated_at,
                   (SELECT COUNT(*) FROM enrollments x WHERE x.course_id = c.id) AS enrolled_count,
                   (SELECT COUNT(*) FROM enrollments x WHERE x.course_id = c.id AND x.score IS NOT NULL) AS graded_count,
                   (SELECT AVG(CASE WHEN x.score >= 60 THEN 100.0 WHEN x.score < 60 THEN 0.0 END)
                      FROM enrollments x WHERE x.course_id = c.id AND x.score IS NOT NULL) AS pass_rate,
                   (SELECT AVG(x.score) FROM enrollments x WHERE x.course_id = c.id AND x.score IS NOT NULL) AS avg_score
            FROM enrollments e
            JOIN courses c ON c.id = e.course_id
            JOIN teachers t ON t.id = c.teacher_id
            WHERE e.student_id = ?
            ORDER BY c.weekday, c.start_period, c.course_code
            """,
            (student_id,),
        ).fetchall()
        courses: list[dict] = []
        for row in rows:
            item = dict(row)
            item["schedule_label"] = db.format_schedule(item["weekday"], item["start_period"], item["classroom"])
            item["pass_rate"] = round(float(item["pass_rate"]), 1) if item["pass_rate"] is not None else None
            item["avg_score"] = round(float(item["avg_score"]), 1) if item["avg_score"] is not None else None
            if item["score"] is None:
                item["grade_status"] = "pending"
            elif item["score"] >= 60:
                item["grade_status"] = "pass"
            else:
                item["grade_status"] = "fail"
            courses.append(item)
        return courses

    @staticmethod
    def _student_stats(courses: list[dict]) -> dict:
        graded = [item for item in courses if item["score"] is not None]
        passed = [item for item in graded if item["score"] >= 60]
        graded_credits = sum(float(item["credits"]) for item in graded)
        passed_credits = sum(float(item["credits"]) for item in passed)
        enrolled_credits = sum(float(item["credits"]) for item in courses)
        average_score = None
        if graded_credits:
            average_score = round(
                sum(float(item["score"]) * float(item["credits"]) for item in graded) / graded_credits,
                1,
            )
        return {
            "enrolled_count": len(courses),
            "enrolled_credits": round(enrolled_credits, 1),
            "graded_count": len(graded),
            "pending_count": len(courses) - len(graded),
            "passed_count": len(passed),
            "failed_count": len(graded) - len(passed),
            "graded_credits": round(graded_credits, 1),
            "passed_credits": round(passed_credits, 1),
            "average_score": average_score,
            "pass_rate": round(len(passed) / len(graded) * 100, 1) if graded else None,
        }

    @staticmethod
    def _student_catalog_rows(
        conn: sqlite3.Connection, student_id: int, where_sql: str, params: tuple
    ) -> list[dict]:
        occupied_rows = conn.execute(
            """
            SELECT c.name, c.course_code, c.weekday, c.start_period
            FROM enrollments e JOIN courses c ON c.id = e.course_id
            WHERE e.student_id = ?
            """,
            (student_id,),
        ).fetchall()
        occupied = {(row["weekday"], row["start_period"]): row["name"] for row in occupied_rows}
        rows = conn.execute(
            f"""
            SELECT c.id, c.course_code, c.name, c.category, c.credits, c.hours, c.department, c.semester,
                   c.capacity, c.weekday, c.start_period, c.classroom, c.description,
                   t.name AS teacher_name, t.title AS teacher_title,
                   (SELECT COUNT(*) FROM enrollments x WHERE x.course_id = c.id) AS enrolled_count,
                   (SELECT COUNT(*) FROM enrollments x WHERE x.course_id = c.id AND x.score IS NOT NULL) AS graded_count,
                   (SELECT AVG(CASE WHEN x.score >= 60 THEN 100.0 WHEN x.score < 60 THEN 0.0 END)
                      FROM enrollments x WHERE x.course_id = c.id AND x.score IS NOT NULL) AS pass_rate,
                   (SELECT AVG(x.score) FROM enrollments x WHERE x.course_id = c.id AND x.score IS NOT NULL) AS avg_score,
                   (SELECT AVG(r.rating) FROM course_reviews r WHERE r.course_id = c.id) AS avg_rating,
                   (SELECT COUNT(*) FROM course_reviews r WHERE r.course_id = c.id) AS review_count,
                   (SELECT r.content FROM course_reviews r WHERE r.course_id = c.id
                      ORDER BY r.updated_at DESC, r.id DESC LIMIT 1) AS review_preview,
                   EXISTS(SELECT 1 FROM enrollments x WHERE x.course_id = c.id AND x.student_id = ?) AS is_enrolled,
                   (SELECT x.score FROM enrollments x WHERE x.course_id = c.id AND x.student_id = ?) AS my_score
            FROM courses c JOIN teachers t ON t.id = c.teacher_id
            WHERE {where_sql}
            ORDER BY c.id ASC
            """,
            (student_id, student_id, *params),
        ).fetchall()
        result: list[dict] = []
        for row in rows:
            item = dict(row)
            item["is_enrolled"] = bool(item["is_enrolled"])
            item["schedule_label"] = db.format_schedule(item["weekday"], item["start_period"], item["classroom"])
            item["remaining"] = max(0, int(item["capacity"]) - int(item["enrolled_count"]))
            item["pass_rate"] = round(float(item["pass_rate"]), 1) if item["pass_rate"] is not None else None
            item["avg_score"] = round(float(item["avg_score"]), 1) if item["avg_score"] is not None else None
            item["avg_rating"] = round(float(item["avg_rating"]), 1) if item["avg_rating"] is not None else None
            preview = item["review_preview"] or ""
            item["review_preview"] = (preview[:48].rstrip() + "…") if len(preview) > 48 else preview
            conflict = None if item["is_enrolled"] else occupied.get((item["weekday"], item["start_period"]))
            item["conflict_course"] = conflict
            if item["is_enrolled"]:
                item["enroll_reason"] = "已选"
            elif item["remaining"] <= 0:
                item["enroll_reason"] = "已满"
            elif conflict:
                item["enroll_reason"] = "时间冲突"
            else:
                item["enroll_reason"] = ""
            item["can_enroll"] = item["enroll_reason"] == ""
            result.append(item)
        return result

    def _student_api(self, session: dict, method: str, path: str, query: dict) -> None:
        student_id = int(session["profile_id"])
        if method == "GET" and path == "/api/student/overview":
            conn = db.get_connection()
            try:
                profile = self._student_profile(conn, student_id)
                courses = self._student_enrolled_courses(conn, student_id)
                stats = self._student_stats(courses)
                catalog = self._student_catalog_rows(conn, student_id, "1=1", ())
                available = sum(1 for item in catalog if item["can_enroll"])
                full = sum(1 for item in catalog if item["remaining"] <= 0 and not item["is_enrolled"])
            finally:
                conn.close()
            self._send_json(
                200,
                {
                    "profile": profile,
                    "stats": stats,
                    "courses": courses,
                    "catalog_summary": {
                        "total": len(catalog),
                        "available": available,
                        "full": full,
                        "enrolled": sum(1 for item in catalog if item["is_enrolled"]),
                    },
                },
            )
            return

        if method == "GET" and path == "/api/student/courses":
            q = self._q(query, "q")[:100]
            category = self._q(query, "category")
            page, page_size = self._pagination(query, 6)
            where, params = ["1=1"], []
            if q:
                like = f"%{q}%"
                where.append("(c.course_code LIKE ? OR c.name LIKE ? OR t.name LIKE ? OR c.description LIKE ?)")
                params.extend([like] * 4)
            if category:
                where.append("c.category = ?")
                params.append(category)
            conn = db.get_connection()
            try:
                self._student_profile(conn, student_id)
                rows = self._student_catalog_rows(conn, student_id, " AND ".join(where), tuple(params))
            finally:
                conn.close()
            total = len(rows)
            pages = max(1, math.ceil(total / page_size))
            page = min(page, pages)
            items = rows[(page - 1) * page_size: page * page_size]
            summary = {
                "total": total,
                "available": sum(1 for item in rows if item["can_enroll"]),
                "enrolled": sum(1 for item in rows if item["is_enrolled"]),
                "full": sum(1 for item in rows if item["remaining"] <= 0 and not item["is_enrolled"]),
            }
            self._send_json(
                200,
                {
                    "items": items,
                    "total": total,
                    "page": page,
                    "pages": pages,
                    "page_size": page_size,
                    "summary": summary,
                },
            )
            return

        if method == "GET" and path == "/api/student/schedule":
            conn = db.get_connection()
            try:
                profile = self._student_profile(conn, student_id)
                courses = self._student_enrolled_courses(conn, student_id)
            finally:
                conn.close()
            self._send_json(200, {"profile": profile, "courses": courses})
            return

        if method == "GET" and path == "/api/student/grades":
            conn = db.get_connection()
            try:
                profile = self._student_profile(conn, student_id)
                courses = self._student_enrolled_courses(conn, student_id)
            finally:
                conn.close()
            stats = self._student_stats(courses)
            items = sorted(courses, key=lambda item: (item["score"] is None, item["course_code"]))
            self._send_json(200, {"profile": profile, "summary": stats, "items": items})
            return

        match = re.fullmatch(r"/api/student/courses/(\d+)/(enroll|drop)", path)
        if match and method == "POST":
            self._read_json()  # 消费请求体，避免 keep-alive 连接里残留的 JSON 污染下一个请求
            course_id = int(match.group(1))
            action = match.group(2)
            self._student_change_enrollment(student_id, course_id, action)
            return
        match = re.fullmatch(r"/api/student/courses/(\d+)/reviews", path)
        if match and method in {"GET", "POST"}:
            course_id = int(match.group(1))
            if method == "GET":
                self._student_course_reviews(student_id, course_id)
            else:
                self._student_save_review(student_id, course_id)
            return
        match = re.fullmatch(r"/api/student/courses/(\d+)/reviews/mine", path)
        if match and method == "DELETE":
            self._student_delete_review(student_id, int(match.group(1)))
            return
        raise ApiError(404, "接口不存在")

    def _student_change_enrollment(self, student_id: int, course_id: int, action: str) -> None:
        conn = db.get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE")
            student = conn.execute("SELECT id FROM students WHERE id = ?", (student_id,)).fetchone()
            if not student:
                raise ApiError(404, "学生档案不存在或已被删除")
            course = conn.execute(
                "SELECT id, course_code, name, weekday, start_period, capacity FROM courses WHERE id = ?",
                (course_id,),
            ).fetchone()
            if not course:
                raise ApiError(404, "课程不存在或已被删除")

            existing = conn.execute(
                "SELECT id, score FROM enrollments WHERE student_id = ? AND course_id = ?",
                (student_id, course_id),
            ).fetchone()
            if action == "enroll":
                if existing:
                    raise ApiError(409, "你已经选过这门课程，不需要重复选课")
                enrolled_count = conn.execute(
                    "SELECT COUNT(*) FROM enrollments WHERE course_id = ?", (course_id,)
                ).fetchone()[0]
                if enrolled_count >= course["capacity"]:
                    raise ApiError(409, f"《{course['name']}》名额已满，暂时无法选课")
                conflict = conn.execute(
                    """
                    SELECT c.name, c.weekday, c.start_period
                    FROM enrollments e JOIN courses c ON c.id = e.course_id
                    WHERE e.student_id = ? AND c.weekday = ? AND c.start_period = ?
                    LIMIT 1
                    """,
                    (student_id, course["weekday"], course["start_period"]),
                ).fetchone()
                if conflict:
                    slot = db.format_schedule(course["weekday"], course["start_period"])
                    raise ApiError(409, f"与已选课程《{conflict['name']}》上课时间冲突（{slot}）")
                now = _now()
                conn.execute(
                    "INSERT INTO enrollments (student_id, course_id, selected_at, updated_at) VALUES (?, ?, ?, ?)",
                    (student_id, course_id, now, now),
                )
                message = f"选课成功：《{course['name']}》已加入你的课表"
            else:
                if not existing:
                    raise ApiError(409, "你还没有选这门课程")
                if existing["score"] is not None:
                    raise ApiError(409, "这门课程已经出了成绩，不能退课")
                conn.execute(
                    "DELETE FROM enrollments WHERE student_id = ? AND course_id = ?", (student_id, course_id)
                )
                message = f"已退选：《{course['name']}》已从你的课表中移除"
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        self._send_json(200, {"message": message})

    @staticmethod
    def _review_author_name(name: str) -> str:
        return (name[:1] or "同学") + "同学"

    def _student_course_reviews(self, student_id: int, course_id: int) -> None:
        conn = db.get_connection()
        try:
            self._student_profile(conn, student_id)
            course_row = conn.execute(
                """
                SELECT c.id, c.course_code, c.name, c.category, c.credits, c.semester, c.weekday, c.start_period,
                       c.classroom, t.name AS teacher_name, t.title AS teacher_title
                FROM courses c JOIN teachers t ON t.id = c.teacher_id
                WHERE c.id = ?
                """,
                (course_id,),
            ).fetchone()
            if not course_row:
                raise ApiError(404, "课程不存在或已被删除")
            course = dict(course_row)
            course["schedule_label"] = db.format_schedule(
                course["weekday"], course["start_period"], course["classroom"]
            )
            enrolled = conn.execute(
                "SELECT 1 FROM enrollments WHERE student_id = ? AND course_id = ?",
                (student_id, course_id),
            ).fetchone() is not None
            rows = [dict(row) for row in conn.execute(
                """
                SELECT r.id, r.rating, r.content, r.created_at, r.updated_at,
                       s.id AS student_id, s.name, s.major, s.grade
                FROM course_reviews r JOIN students s ON s.id = r.student_id
                WHERE r.course_id = ?
                ORDER BY r.updated_at DESC, r.id DESC
                """,
                (course_id,),
            ).fetchall()]
        finally:
            conn.close()
        reviews: list[dict] = []
        my_review = None
        for row in rows:
            item = dict(row)
            mine = int(item["student_id"]) == int(student_id)
            item["is_mine"] = mine
            item["author_name"] = self._review_author_name(item["name"])
            item.pop("name", None)
            item.pop("student_id", None)
            reviews.append(item)
            if mine:
                my_review = item
        average = round(sum(item["rating"] for item in reviews) / len(reviews), 1) if reviews else None
        self._send_json(
            200,
            {
                "course": course,
                "summary": {"avg_rating": average, "count": len(reviews)},
                "reviews": reviews,
                "can_review": enrolled,
                "my_review": my_review,
            },
        )

    def _student_save_review(self, student_id: int, course_id: int) -> None:
        payload = self._read_json()
        rating = _integer(payload, "rating", "评分", 1, 5)
        content = _text(payload, "content", "评价内容", max_len=300, min_len=2)
        conn = db.get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE")
            self._student_profile(conn, student_id)
            course = conn.execute("SELECT id, name FROM courses WHERE id = ?", (course_id,)).fetchone()
            if not course:
                raise ApiError(404, "课程不存在或已被删除")
            enrolled = conn.execute(
                "SELECT 1 FROM enrollments WHERE student_id = ? AND course_id = ?",
                (student_id, course_id),
            ).fetchone()
            if not enrolled:
                raise ApiError(403, "只有选了这门课的同学才能发布评价")
            now = _now()
            existing = conn.execute(
                "SELECT id FROM course_reviews WHERE student_id = ? AND course_id = ?",
                (student_id, course_id),
            ).fetchone()
            if existing:
                conn.execute(
                    "UPDATE course_reviews SET rating = ?, content = ?, updated_at = ? WHERE id = ?",
                    (rating, content, now, existing["id"]),
                )
                message = "评价已更新"
            else:
                conn.execute(
                    "INSERT INTO course_reviews (course_id, student_id, rating, content, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (course_id, student_id, rating, content, now, now),
                )
                message = "评价已发布"
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        self._send_json(200, {"message": message})

    def _student_delete_review(self, student_id: int, course_id: int) -> None:
        conn = db.get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE")
            self._student_profile(conn, student_id)
            existing = conn.execute(
                "SELECT id FROM course_reviews WHERE student_id = ? AND course_id = ?",
                (student_id, course_id),
            ).fetchone()
            if not existing:
                raise ApiError(404, "你还没有评价过这门课程")
            conn.execute("DELETE FROM course_reviews WHERE id = ?", (existing["id"],))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        self._send_json(200, {"message": "评价已删除"})

    # ---------------------------- 教师端 API ----------------------------

    @staticmethod
    def _teacher_profile(conn: sqlite3.Connection, teacher_id: int) -> dict:
        row = conn.execute(
            """
            SELECT id, teacher_no, name, gender, title, department, phone, email
            FROM teachers WHERE id = ?
            """,
            (teacher_id,),
        ).fetchone()
        if not row:
            raise ApiError(404, "教师档案不存在或已被删除")
        return dict(row)

    @staticmethod
    def _teacher_course_rows(conn: sqlite3.Connection, teacher_id: int) -> list[dict]:
        rows = conn.execute(
            """
            SELECT c.id, c.course_code, c.name, c.category, c.credits, c.hours, c.department, c.semester,
                   c.capacity, c.weekday, c.start_period, c.classroom, c.description,
                   (SELECT COUNT(*) FROM enrollments e WHERE e.course_id = c.id) AS enrolled_count,
                   (SELECT COUNT(*) FROM enrollments e WHERE e.course_id = c.id AND e.score IS NOT NULL) AS graded_count,
                   (SELECT AVG(e.score) FROM enrollments e WHERE e.course_id = c.id AND e.score IS NOT NULL) AS avg_score,
                   (SELECT AVG(CASE WHEN e.score >= 60 THEN 100.0 WHEN e.score < 60 THEN 0.0 END)
                      FROM enrollments e WHERE e.course_id = c.id AND e.score IS NOT NULL) AS pass_rate
            FROM courses c
            WHERE c.teacher_id = ?
            ORDER BY c.weekday, c.start_period, c.course_code
            """,
            (teacher_id,),
        ).fetchall()
        courses: list[dict] = []
        for row in rows:
            item = dict(row)
            item["schedule_label"] = db.format_schedule(item["weekday"], item["start_period"], item["classroom"])
            item["avg_score"] = round(float(item["avg_score"]), 1) if item["avg_score"] is not None else None
            item["pass_rate"] = round(float(item["pass_rate"]), 1) if item["pass_rate"] is not None else None
            item["remaining"] = max(0, int(item["capacity"]) - int(item["enrolled_count"]))
            courses.append(item)
        return courses

    def _teacher_api(self, session: dict, method: str, path: str, query: dict) -> None:
        teacher_id = int(session["profile_id"])
        if method == "GET" and path in {"/api/teacher/overview", "/api/teacher/courses"}:
            conn = db.get_connection()
            try:
                profile = self._teacher_profile(conn, teacher_id)
                courses = self._teacher_course_rows(conn, teacher_id)
                distinct_students = conn.execute(
                    """
                    SELECT COUNT(DISTINCT e.student_id)
                    FROM enrollments e JOIN courses c ON c.id = e.course_id
                    WHERE c.teacher_id = ?
                    """,
                    (teacher_id,),
                ).fetchone()[0]
                aggregate = conn.execute(
                    """
                    SELECT COUNT(*) AS graded_count,
                           SUM(CASE WHEN e.score >= 60 THEN 1 ELSE 0 END) AS passed_count,
                           AVG(e.score) AS avg_score,
                           AVG(CASE WHEN e.score >= 60 THEN 100.0 WHEN e.score < 60 THEN 0.0 END) AS pass_rate
                    FROM enrollments e JOIN courses c ON c.id = e.course_id
                    WHERE c.teacher_id = ? AND e.score IS NOT NULL
                    """,
                    (teacher_id,),
                ).fetchone()
                total_enrolled = sum(int(item["enrolled_count"]) for item in courses)
                graded_count = int(aggregate["graded_count"] or 0)
                stats = {
                    "course_count": len(courses),
                    "student_count": int(distinct_students),
                    "total_enrolled": total_enrolled,
                    "graded_count": graded_count,
                    "pending_count": total_enrolled - graded_count,
                    "passed_count": int(aggregate["passed_count"] or 0),
                    "average_score": round(float(aggregate["avg_score"]), 1) if aggregate["avg_score"] is not None else None,
                    "pass_rate": round(float(aggregate["pass_rate"]), 1) if aggregate["pass_rate"] is not None else None,
                }
            finally:
                conn.close()
            if path == "/api/teacher/courses":
                self._send_json(200, {"items": courses})
            else:
                self._send_json(200, {"profile": profile, "stats": stats, "courses": courses})
            return

        match = re.fullmatch(r"/api/teacher/courses/(\d+)/students", path)
        if match and method == "GET":
            self._teacher_course_students(teacher_id, int(match.group(1)))
            return

        match = re.fullmatch(r"/api/teacher/courses/(\d+)/grades", path)
        if match and method == "PUT":
            self._teacher_update_grades(teacher_id, int(match.group(1)))
            return
        raise ApiError(404, "接口不存在")

    def _teacher_own_course(self, conn: sqlite3.Connection, teacher_id: int, course_id: int) -> sqlite3.Row:
        course = conn.execute(
            """
            SELECT id, course_code, name, category, credits, hours, department, semester, capacity,
                   weekday, start_period, classroom, description
            FROM courses WHERE id = ? AND teacher_id = ?
            """,
            (course_id, teacher_id),
        ).fetchone()
        if not course:
            raise ApiError(404, "未找到该课程，或这门课程不是由你主讲")
        return course

    def _teacher_course_students(self, teacher_id: int, course_id: int) -> None:
        conn = db.get_connection()
        try:
            self._teacher_profile(conn, teacher_id)
            course = dict(self._teacher_own_course(conn, teacher_id, course_id))
            course["schedule_label"] = db.format_schedule(
                course["weekday"], course["start_period"], course["classroom"]
            )
            rows = conn.execute(
                """
                SELECT e.id AS enrollment_id, s.id AS student_id, s.student_no, s.name, s.gender,
                       s.major, s.grade, s.class_name, e.score
                FROM enrollments e JOIN students s ON s.id = e.student_id
                WHERE e.course_id = ?
                ORDER BY s.student_no
                """,
                (course_id,),
            ).fetchall()
        finally:
            conn.close()
        self._send_json(200, {"course": course, "students": [dict(row) for row in rows]})

    def _teacher_update_grades(self, teacher_id: int, course_id: int) -> None:
        payload = self._read_json()
        grades = payload.get("grades")
        if not isinstance(grades, list) or not grades:
            raise ApiError(400, "请提交需要保存的成绩列表")
        if len(grades) > 1000:
            raise ApiError(400, "一次提交的成绩数量过多")
        conn = db.get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE")
            self._teacher_profile(conn, teacher_id)
            self._teacher_own_course(conn, teacher_id, course_id)
            valid_rows = conn.execute(
                "SELECT student_id FROM enrollments WHERE course_id = ?", (course_id,)
            ).fetchall()
            valid_ids = {int(row["student_id"]) for row in valid_rows}
            updates: list[tuple[float | None, str, int, int]] = []
            seen: set[int] = set()
            for index, entry in enumerate(grades):
                if not isinstance(entry, dict):
                    raise ApiError(400, f"第 {index + 1} 条成绩格式不正确")
                student_id = _integer(entry, "student_id", "学生", 1, 2_000_000_000)
                if student_id not in valid_ids:
                    raise ApiError(400, "成绩名单中包含不属于这门课程的学生")
                if student_id in seen:
                    raise ApiError(400, "成绩名单中存在重复的学生")
                seen.add(student_id)
                try:
                    score = _score_value(entry.get("score"))
                except ApiError as exc:
                    raise ApiError(400, f"第 {index + 1} 条成绩不合法：{exc.message}") from None
                updates.append((score, _now(), student_id, course_id))
            conn.executemany(
                "UPDATE enrollments SET score = ?, updated_at = ? WHERE student_id = ? AND course_id = ?",
                updates,
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        self._send_json(200, {"message": f"成绩已保存，共更新 {len(updates)} 条记录", "updated": len(updates)})

    # ---------------------------- 元数据与统计 ----------------------------

    def _options(self) -> None:
        conn = db.get_connection()
        try:
            teachers = conn.execute(
                "SELECT id, name, title, department FROM teachers ORDER BY name COLLATE NOCASE"
            ).fetchall()
        finally:
            conn.close()
        self._send_json(
            200,
            {
                "majors": db.MAJORS,
                "grades": db.GRADES,
                "titles": db.TITLES,
                "departments": db.DEPARTMENTS,
                "categories": db.CATEGORIES,
                "semesters": db.SEMESTERS,
                "genders": db.GENDERS,
                "default_semester": db.DEFAULT_SEMESTER,
                "weekdays": db.WEEKDAYS,
                "periods": [
                    {"value": value, "label": db.PERIOD_LABELS[value]} for value in db.PERIOD_STARTS
                ],
                "teachers": [dict(row) for row in teachers],
            },
        )

    def _stats(self) -> None:
        conn = db.get_connection()
        try:
            total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
            total_teachers = conn.execute("SELECT COUNT(*) FROM teachers").fetchone()[0]
            total_courses = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
            major_count = conn.execute("SELECT COUNT(DISTINCT major) FROM students").fetchone()[0]
            senior_teachers = conn.execute(
                "SELECT COUNT(*) FROM teachers WHERE title IN ('教授', '副教授')"
            ).fetchone()[0]
            total_credits = conn.execute("SELECT COALESCE(SUM(credits), 0) FROM courses").fetchone()[0]
            department_count = conn.execute(
                """
                SELECT COUNT(*) FROM (
                    SELECT department FROM teachers
                    UNION
                    SELECT department FROM courses
                )
                """
            ).fetchone()[0]

            grade_rows = conn.execute(
                "SELECT grade, COUNT(*) AS count FROM students GROUP BY grade"
            ).fetchall()
            grade_counts = {row["grade"]: row["count"] for row in grade_rows}
            students_by_grade = [
                {"label": grade, "count": grade_counts[grade]}
                for grade in db.GRADES
                if grade_counts.get(grade, 0) > 0
            ]

            category_rows = conn.execute(
                "SELECT category, COUNT(*) AS count FROM courses GROUP BY category"
            ).fetchall()
            category_counts = {row["category"]: row["count"] for row in category_rows}
            course_categories = [
                {"label": category, "count": category_counts[category]}
                for category in db.CATEGORIES
                if category_counts.get(category, 0) > 0
            ]

            department_rows = conn.execute(
                "SELECT department, COUNT(*) AS count FROM courses GROUP BY department ORDER BY count DESC, department"
            ).fetchall()
            course_by_department = [dict(row) for row in department_rows]

            recent_rows = conn.execute(
                """
                SELECT c.id, c.course_code, c.name, c.category, c.credits, c.updated_at,
                       t.name AS teacher_name, t.title AS teacher_title
                FROM courses c
                JOIN teachers t ON t.id = c.teacher_id
                ORDER BY c.updated_at DESC, c.id DESC
                LIMIT 5
                """
            ).fetchall()

            times = []
            for table in ("students", "teachers", "courses"):
                row = conn.execute(f"SELECT MAX(updated_at) AS t FROM {table}").fetchone()
                if row and row["t"]:
                    times.append(row["t"])
            last_updated = max(times) if times else None
        finally:
            conn.close()

        self._send_json(
            200,
            {
                "totals": {
                    "students": total_students,
                    "teachers": total_teachers,
                    "courses": total_courses,
                    "majors": major_count,
                    "senior_teachers": senior_teachers,
                    "total_credits": round(float(total_credits), 1),
                    "departments": department_count,
                },
                "students_by_grade": students_by_grade,
                "course_categories": course_categories,
                "course_by_department": course_by_department,
                "recent_courses": [dict(row) for row in recent_rows],
                "last_updated": last_updated,
                "generated_at": _now(),
            },
        )

    # ---------------------------- 列表查询 ----------------------------

    @staticmethod
    def _q(query: dict, key: str, default: str = "") -> str:
        return (query.get(key, [default])[0] or "").strip()

    def _pagination(self, query: dict, page_size: int = 8) -> tuple[int, int]:
        try:
            page = int(self._q(query, "page", "1") or "1")
        except ValueError:
            page = 1
        return max(1, page), page_size

    @staticmethod
    def _page_payload(items: list[dict], total: int, page: int, page_size: int) -> dict:
        pages = max(1, math.ceil(total / page_size))
        page = min(page, pages)
        return {"items": items, "total": total, "page": page, "pages": pages, "page_size": page_size}

    def _list(self, resource: str, query: dict) -> None:
        q = self._q(query, "q")[:100]
        page, page_size = self._pagination(query)
        conn = db.get_connection()
        try:
            if resource == "students":
                where, params = ["1=1"], []
                if q:
                    like = f"%{q}%"
                    where.append("(student_no LIKE ? OR name LIKE ? OR major LIKE ? OR class_name LIKE ?)")
                    params.extend([like] * 4)
                major = self._q(query, "major")
                grade = self._q(query, "grade")
                if major:
                    where.append("major = ?")
                    params.append(major)
                if grade:
                    where.append("grade = ?")
                    params.append(grade)
                clause = " AND ".join(where)
                total = conn.execute(f"SELECT COUNT(*) FROM students WHERE {clause}", params).fetchone()[0]
                pages = max(1, math.ceil(total / page_size))
                page = min(page, pages)
                rows = conn.execute(
                    f"SELECT * FROM students WHERE {clause} ORDER BY id DESC LIMIT ? OFFSET ?",
                    params + [page_size, (page - 1) * page_size],
                ).fetchall()
                payload = self._page_payload([dict(row) for row in rows], total, page, page_size)
                self._send_json(200, payload)
                return

            if resource == "teachers":
                where, params = ["1=1"], []
                if q:
                    like = f"%{q}%"
                    where.append("(t.teacher_no LIKE ? OR t.name LIKE ? OR t.title LIKE ? OR t.department LIKE ?)")
                    params.extend([like] * 4)
                department = self._q(query, "department")
                if department:
                    where.append("t.department = ?")
                    params.append(department)
                clause = " AND ".join(where)
                total = conn.execute(f"SELECT COUNT(*) FROM teachers t WHERE {clause}", params).fetchone()[0]
                pages = max(1, math.ceil(total / page_size))
                page = min(page, pages)
                rows = conn.execute(
                    f"""
                    SELECT t.*,
                           (SELECT COUNT(*) FROM courses c WHERE c.teacher_id = t.id) AS course_count
                    FROM teachers t
                    WHERE {clause}
                    ORDER BY t.id DESC
                    LIMIT ? OFFSET ?
                    """,
                    params + [page_size, (page - 1) * page_size],
                ).fetchall()
                payload = self._page_payload([dict(row) for row in rows], total, page, page_size)
                self._send_json(200, payload)
                return

            # courses
            where, params = ["1=1"], []
            if q:
                like = f"%{q}%"
                where.append("(c.course_code LIKE ? OR c.name LIKE ? OR t.name LIKE ? OR c.description LIKE ?)")
                params.extend([like] * 4)
            category = self._q(query, "category")
            department = self._q(query, "department")
            semester = self._q(query, "semester")
            if category:
                where.append("c.category = ?")
                params.append(category)
            if department:
                where.append("c.department = ?")
                params.append(department)
            if semester:
                where.append("c.semester = ?")
                params.append(semester)
            clause = " AND ".join(where)
            total = conn.execute(
                f"SELECT COUNT(*) FROM courses c JOIN teachers t ON t.id = c.teacher_id WHERE {clause}",
                params,
            ).fetchone()[0]
            pages = max(1, math.ceil(total / page_size))
            page = min(page, pages)
            rows = conn.execute(
                f"""
                SELECT c.*, t.name AS teacher_name, t.title AS teacher_title, t.teacher_no AS teacher_no,
                       (SELECT COUNT(*) FROM enrollments e WHERE e.course_id = c.id) AS enrolled_count
                FROM courses c
                JOIN teachers t ON t.id = c.teacher_id
                WHERE {clause}
                ORDER BY c.id DESC
                LIMIT ? OFFSET ?
                """,
                params + [page_size, (page - 1) * page_size],
            ).fetchall()
            course_items = []
            for row in rows:
                item = dict(row)
                item["schedule_label"] = db.format_schedule(item["weekday"], item["start_period"], item["classroom"])
                item["remaining"] = max(0, int(item["capacity"]) - int(item["enrolled_count"]))
                course_items.append(item)
            payload = self._page_payload(course_items, total, page, page_size)
            self._send_json(200, payload)
        finally:
            conn.close()

    # ---------------------------- 单条读取 ----------------------------

    @staticmethod
    def _fetch_item(conn: sqlite3.Connection, resource: str, item_id: int) -> dict | None:
        if resource == "students":
            row = conn.execute("SELECT * FROM students WHERE id = ?", (item_id,)).fetchone()
            return dict(row) if row else None
        if resource == "teachers":
            row = conn.execute(
                """
                SELECT t.*, (SELECT COUNT(*) FROM courses c WHERE c.teacher_id = t.id) AS course_count
                FROM teachers t WHERE t.id = ?
                """,
                (item_id,),
            ).fetchone()
            return dict(row) if row else None
        row = conn.execute(
            """
            SELECT c.*, t.name AS teacher_name, t.title AS teacher_title, t.teacher_no AS teacher_no,
                   (SELECT COUNT(*) FROM enrollments e WHERE e.course_id = c.id) AS enrolled_count
            FROM courses c JOIN teachers t ON t.id = c.teacher_id
            WHERE c.id = ?
            """,
            (item_id,),
        ).fetchone()
        if not row:
            return None
        item = dict(row)
        item["schedule_label"] = db.format_schedule(item["weekday"], item["start_period"], item["classroom"])
        item["remaining"] = max(0, int(item["capacity"]) - int(item["enrolled_count"]))
        return item

    def _get_item(self, resource: str, item_id: int) -> None:
        conn = db.get_connection()
        try:
            item = self._fetch_item(conn, resource, item_id)
        finally:
            conn.close()
        if not item:
            raise ApiError(404, "记录不存在或已被删除")
        self._send_json(200, {"item": item})

    # ---------------------------- 新增 ----------------------------

    @staticmethod
    def _ensure_unique(
        conn: sqlite3.Connection, table: str, column: str, value: str, label: str, exclude_id: int | None = None
    ) -> None:
        sql = f"SELECT id FROM {table} WHERE {column} = ?"
        params: list = [value]
        if exclude_id is not None:
            sql += " AND id <> ?"
            params.append(exclude_id)
        row = conn.execute(sql, params).fetchone()
        if row:
            raise ApiError(409, f"{label}已存在，请更换后重试", column)

    def _create(self, resource: str, payload: dict) -> None:
        conn = db.get_connection()
        try:
            if resource == "students":
                data = validate_student(payload)
                self._ensure_unique(conn, "students", "student_no", data["student_no"], "学号")
                columns = ", ".join(data)
                placeholders = ", ".join("?" for _ in data)
                cur = conn.execute(
                    f"INSERT INTO students ({columns}) VALUES ({placeholders})", list(data.values())
                )
                new_id = cur.lastrowid
                self._ensure_unique(conn, "users", "username", data["student_no"], "学号")
                conn.execute(
                    "INSERT INTO users (username, password_hash, display_name, role, profile_id) VALUES (?, ?, ?, 'student', ?)",
                    (data["student_no"], db.hash_password(db.DEFAULT_MEMBER_PASSWORD), data["name"], new_id),
                )
            elif resource == "teachers":
                data = validate_teacher(payload)
                self._ensure_unique(conn, "teachers", "teacher_no", data["teacher_no"], "工号")
                columns = ", ".join(data)
                placeholders = ", ".join("?" for _ in data)
                cur = conn.execute(
                    f"INSERT INTO teachers ({columns}) VALUES ({placeholders})", list(data.values())
                )
                new_id = cur.lastrowid
                self._ensure_unique(conn, "users", "username", data["teacher_no"], "工号")
                conn.execute(
                    "INSERT INTO users (username, password_hash, display_name, role, profile_id) VALUES (?, ?, ?, 'teacher', ?)",
                    (data["teacher_no"], db.hash_password(db.DEFAULT_MEMBER_PASSWORD), data["name"], new_id),
                )
            else:
                data = validate_course(payload)
                self._ensure_unique(conn, "courses", "course_code", data["course_code"], "课程编号")
                if not conn.execute("SELECT id FROM teachers WHERE id = ?", (data["teacher_id"],)).fetchone():
                    raise ApiError(400, "所选任课教师不存在，请刷新后重试", "teacher_id")
                columns = ", ".join(data)
                placeholders = ", ".join("?" for _ in data)
                cur = conn.execute(
                    f"INSERT INTO courses ({columns}) VALUES ({placeholders})", list(data.values())
                )
                new_id = cur.lastrowid
            conn.commit()
            item = self._fetch_item(conn, resource, int(new_id))
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        self._send_json(201, {"message": "新增成功", "item": item})

    # ---------------------------- 修改 ----------------------------

    def _update(self, resource: str, item_id: int, payload: dict) -> None:
        conn = db.get_connection()
        try:
            if not self._fetch_item(conn, resource, item_id):
                raise ApiError(404, "记录不存在或已被删除")
            if resource == "students":
                data = validate_student(payload)
                self._ensure_unique(conn, "students", "student_no", data["student_no"], "学号", item_id)
            elif resource == "teachers":
                data = validate_teacher(payload)
                self._ensure_unique(conn, "teachers", "teacher_no", data["teacher_no"], "工号", item_id)
            else:
                data = validate_course(payload)
                self._ensure_unique(conn, "courses", "course_code", data["course_code"], "课程编号", item_id)
                if not conn.execute("SELECT id FROM teachers WHERE id = ?", (data["teacher_id"],)).fetchone():
                    raise ApiError(400, "所选任课教师不存在，请刷新后重试", "teacher_id")

            assignments = ", ".join(f"{column} = ?" for column in data)
            table = resource
            updated = dict(data)
            updated["updated_at"] = _now()
            assignments += ", updated_at = ?"
            cur = conn.execute(
                f"UPDATE {table} SET {assignments} WHERE id = ?",
                list(data.values()) + [updated["updated_at"], item_id],
            )
            if cur.rowcount == 0:
                raise ApiError(404, "记录不存在或已被删除")
            if resource in {"students", "teachers"}:
                role = "student" if resource == "students" else "teacher"
                login_name = data["student_no"] if resource == "students" else data["teacher_no"]
                account = conn.execute(
                    "SELECT id FROM users WHERE role = ? AND profile_id = ?", (role, item_id)
                ).fetchone()
                if account:
                    conn.execute(
                        "UPDATE users SET username = ?, display_name = ? WHERE id = ?",
                        (login_name, data["name"], account["id"]),
                    )
                else:
                    conn.execute(
                        "INSERT INTO users (username, password_hash, display_name, role, profile_id) VALUES (?, ?, ?, ?, ?)",
                        (login_name, db.hash_password(db.DEFAULT_MEMBER_PASSWORD), data["name"], role, item_id),
                    )
            conn.commit()
            item = self._fetch_item(conn, resource, item_id)
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        self._send_json(200, {"message": "保存成功", "item": item})

    # ---------------------------- 删除 ----------------------------

    def _delete(self, resource: str, item_id: int) -> None:
        conn = db.get_connection()
        try:
            if not self._fetch_item(conn, resource, item_id):
                raise ApiError(404, "记录不存在或已被删除")
            if resource == "teachers":
                course_count = conn.execute(
                    "SELECT COUNT(*) FROM courses WHERE teacher_id = ?", (item_id,)
                ).fetchone()[0]
                if course_count:
                    raise ApiError(
                        409,
                        f"该教师名下还有 {course_count} 门课程，请先在课程管理中更换任课教师，再删除教师。",
                    )
            if resource == "students":
                conn.execute("DELETE FROM users WHERE role = 'student' AND profile_id = ?", (item_id,))
            elif resource == "teachers":
                conn.execute("DELETE FROM users WHERE role = 'teacher' AND profile_id = ?", (item_id,))
            conn.execute(f"DELETE FROM {resource} WHERE id = ?", (item_id,))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        self._send_json(200, {"message": "删除成功"})

    # ---------------------------- 日志 ----------------------------

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), format % args))


class AppServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main() -> None:
    parser = argparse.ArgumentParser(description="智教云 · 智慧教育管理展示系统")
    parser.add_argument("--host", default="127.0.0.1", help="监听地址（默认 127.0.0.1，仅本机可访问）")
    parser.add_argument("--port", type=int, default=8000, help="监听端口（默认 8000）")
    args = parser.parse_args()

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

    created = db.init_db()
    server = AppServer((args.host, args.port), AppHandler)
    print("=" * 52)
    print("智教云 · 智慧教育管理展示系统")
    print(f"访问地址：http://{args.host}:{args.port}")
    print("演示账号：")
    print(f"  学生：{db.DEMO_STUDENT_NO}    密码：{db.DEFAULT_MEMBER_PASSWORD}")
    print(f"  教师：{db.DEMO_TEACHER_NO}    密码：{db.DEFAULT_MEMBER_PASSWORD}")
    print("  管理员：admin    密码：admin123")
    print(f"数据库文件：{db.DB_PATH}")
    print("已初始化演示数据。" if created else "数据库已存在，沿用已有数据。")
    print("按 Ctrl+C 停止服务。")
    print("=" * 52)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n正在停止服务……")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
