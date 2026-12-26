"""智教云三角色后端接口测试（标准库 unittest，无第三方依赖）。

运行：
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import http.cookiejar
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import app  # noqa: E402
import database as db  # noqa: E402


class QuietHandler(app.AppHandler):
    def log_message(self, format, *args):  # noqa: A002
        pass


class SmartEduApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._old_db_path = db.DB_PATH
        cls._temp_dir = tempfile.TemporaryDirectory()
        db.DB_PATH = Path(cls._temp_dir.name) / "test_smart_edu.db"
        app.SESSIONS.clear()
        cls.server = app.AppServer(("127.0.0.1", 0), QuietHandler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls._temp_dir.cleanup()
        db.DB_PATH = cls._old_db_path

    def setUp(self):
        db.init_db(force=True)
        app.SESSIONS.clear()

    # ---- 小工具 ----

    def new_client(self):
        jar = http.cookiejar.CookieJar()
        return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

    def request(self, opener, method, path, body=None, expected=None):
        data = None
        headers = {"Accept": "application/json"}
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        try:
            response = opener.open(req, timeout=10)
            status = response.status
            raw = response.read()
            content_type = response.headers.get("Content-Type", "")
            response.close()
        except urllib.error.HTTPError as error:
            status = error.code
            raw = error.read()
            content_type = error.headers.get("Content-Type", "")
            error.close()
        if expected is not None:
            self.assertEqual(status, expected, f"{method} {path} -> {status}: {raw[:300]!r}")
        if "application/json" in content_type:
            return status, json.loads(raw.decode("utf-8"))
        return status, raw

    def login(self, opener, username, password, role=None, expected=200):
        payload = {"username": username, "password": password}
        if role:
            payload["role"] = role
        _, data = self.request(opener, "POST", "/api/login", payload, expected)
        return data

    def admin(self):
        client = self.new_client()
        self.login(client, "admin", "admin123", "admin")
        return client

    def student(self, username="2024010101"):
        client = self.new_client()
        self.login(client, username, db.DEFAULT_MEMBER_PASSWORD, "student")
        return client

    def teacher(self, username="T1002"):
        client = self.new_client()
        self.login(client, username, db.DEFAULT_MEMBER_PASSWORD, "teacher")
        return client

    # ---- 统一登录与角色权限 ----

    def test_01_login_roles_and_access_control(self):
        status, raw = self.request(self.new_client(), "GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("智教云", raw.decode("utf-8"))
        self.assertIn("学生端", raw.decode("utf-8"))

        client = self.new_client()
        _, me = self.request(client, "GET", "/api/me", expected=200)
        self.assertIsNone(me["user"])
        self.request(client, "GET", "/api/students", expected=401)

        self.login(client, "admin", "wrong", "admin", expected=401)
        self.login(client, "2024010101", db.DEFAULT_MEMBER_PASSWORD, "teacher", expected=401)

        # 学生
        student = self.student()
        _, me = self.request(student, "GET", "/api/me", expected=200)
        self.assertEqual(me["user"]["role"], "student")
        self.assertEqual(me["user"]["display_name"], "吴俊熙")
        self.request(student, "GET", "/api/student/overview", expected=200)
        for forbidden in ("/api/stats", "/api/students", "/api/options", "/api/teacher/overview", "/api/teacher/courses"):
            self.request(student, "GET", forbidden, expected=403)
        self.request(student, "GET", "/api/teacher/courses/1/students", expected=403)

        # 教师
        teacher = self.teacher("T1002")
        _, me = self.request(teacher, "GET", "/api/me", expected=200)
        self.assertEqual(me["user"]["role"], "teacher")
        self.assertEqual(me["user"]["display_name"], "林秋月")
        self.request(teacher, "GET", "/api/teacher/overview", expected=200)
        for forbidden in ("/api/stats", "/api/students", "/api/options", "/api/student/overview", "/api/student/courses"):
            self.request(teacher, "GET", forbidden, expected=403)

        # 管理员
        admin = self.admin()
        self.request(admin, "GET", "/api/stats", expected=200)
        self.request(admin, "GET", "/api/students", expected=200)
        self.request(admin, "GET", "/api/student/overview", expected=403)
        self.request(admin, "GET", "/api/teacher/overview", expected=403)

        # 退出后会话失效
        self.request(student, "POST", "/api/logout", expected=200)
        self.request(student, "GET", "/api/student/overview", expected=401)

        # 静态文件目录穿越不会泄露后端源码
        status, raw = self.request(self.new_client(), "GET", "/static/../app.py")
        self.assertEqual(status, 200)
        self.assertNotIn("AppHandler", raw.decode("utf-8"))

    # ---- 初始数据与选项 ----

    def test_02_seed_data_stats_and_options(self):
        admin = self.admin()
        _, options = self.request(admin, "GET", "/api/options", expected=200)
        self.assertEqual(len(options["teachers"]), 12)
        self.assertEqual(len(options["weekdays"]), 7)
        self.assertEqual([item["value"] for item in options["periods"]], [1, 3, 5, 7, 9])
        self.assertEqual(options["default_semester"], "2026 秋")

        _, stats = self.request(admin, "GET", "/api/stats", expected=200)
        totals = stats["totals"]
        self.assertEqual((totals["students"], totals["teachers"], totals["courses"]), (24, 12, 15))
        self.assertEqual(totals["majors"], 7)
        self.assertEqual(totals["senior_teachers"], 9)
        self.assertEqual(totals["departments"], 5)
        self.assertEqual(totals["total_credits"], 47.5)
        grades = {item["label"]: item["count"] for item in stats["students_by_grade"]}
        self.assertEqual(grades, {"2023级": 7, "2024级": 8, "2025级": 5, "2026级": 4})
        categories = {item["label"]: item["count"] for item in stats["course_categories"]}
        self.assertEqual(categories, {"专业必修": 5, "专业选修": 4, "公共必修": 4, "通识选修": 2})

    # ---- 学生端查询 ----

    def test_03_student_overview_schedule_grades_and_catalogue(self):
        student = self.student()
        _, overview = self.request(student, "GET", "/api/student/overview", expected=200)
        self.assertEqual(overview["profile"]["student_no"], "2024010101")
        self.assertEqual(overview["profile"]["name"], "吴俊熙")
        stats = overview["stats"]
        self.assertEqual(stats["enrolled_count"], 7)
        self.assertEqual(stats["enrolled_credits"], 24.5)
        self.assertEqual(stats["graded_count"], 5)
        self.assertEqual(stats["passed_count"], 5)
        self.assertEqual(stats["passed_credits"], 19.5)
        self.assertEqual(stats["average_score"], 85.1)
        self.assertEqual(stats["pass_rate"], 100.0)
        self.assertEqual(stats["pending_count"], 2)
        self.assertEqual(len(overview["courses"]), 7)
        self.assertEqual(overview["catalog_summary"], {"total": 15, "available": 7, "full": 0, "enrolled": 7})

        _, schedule = self.request(student, "GET", "/api/student/schedule", expected=200)
        self.assertEqual(len(schedule["courses"]), 7)
        early = [course["name"] for course in schedule["courses"] if course["start_period"] == 1]
        self.assertEqual(sorted(early), ["大学英语", "高等数学（上）"])
        ma101 = next(course for course in schedule["courses"] if course["course_code"] == "MA101")
        self.assertIn("周二 第1-2节", ma101["schedule_label"])

        _, grades = self.request(student, "GET", "/api/student/grades", expected=200)
        self.assertEqual(grades["summary"]["average_score"], 85.1)
        self.assertEqual(len(grades["items"]), 7)
        by_code = {item["course_code"]: item for item in grades["items"]}
        self.assertEqual(by_code["CS101"]["score"], 85.0)
        self.assertEqual(by_code["CS101"]["grade_status"], "pass")
        self.assertEqual(by_code["CS205"]["score"], None)
        self.assertEqual(by_code["CS205"]["grade_status"], "pending")
        self.assertEqual(by_code["CS203"]["pass_rate"], 83.3)

        _, page1 = self.request(student, "GET", "/api/student/courses", expected=200)
        self.assertEqual((page1["total"], page1["pages"], len(page1["items"]), page1["page"]), (15, 3, 6, 1))
        self.assertEqual(page1["summary"], {"total": 15, "available": 7, "enrolled": 7, "full": 0})

        _, conflict = self.request(student, "GET", "/api/student/courses?q=CS305", expected=200)
        item = conflict["items"][0]
        self.assertEqual(item["conflict_course"], "计算机网络")
        self.assertEqual(item["enroll_reason"], "时间冲突")
        self.assertFalse(item["can_enroll"])
        _, enrolled = self.request(student, "GET", "/api/student/courses?q=CS101", expected=200)
        self.assertTrue(enrolled["items"][0]["is_enrolled"])
        _, evil = self.request(student, "GET", "/api/student/courses?q=" + urllib.parse.quote("' OR 1=1 --"), expected=200)
        self.assertEqual(evil["total"], 0)

    # ---- 学生选课 / 退课规则 ----

    def test_04_student_enroll_drop_rules(self):
        student = self.student()

        def course_id(client, code):
            _, data = self.request(client, "GET", "/api/student/courses?q=" + code, expected=200)
            return next(item["id"] for item in data["items"] if item["course_code"] == code)

        cs301 = course_id(student, "CS301")
        cs305 = course_id(student, "CS305")
        cs101 = course_id(student, "CS101")
        ec202 = course_id(student, "EC202")

        _, response = self.request(student, "POST", f"/api/student/courses/{cs305}/enroll", {}, 409)
        self.assertIn("计算机网络", response["message"])
        self.request(student, "POST", f"/api/student/courses/{cs101}/enroll", {}, 409)
        self.request(student, "POST", f"/api/student/courses/{cs101}/drop", {}, 409)
        self.request(student, "POST", "/api/student/courses/999999/enroll", {}, 404)

        _, response = self.request(student, "POST", f"/api/student/courses/{cs301}/enroll", {}, 200)
        self.assertIn("软件工程", response["message"])
        _, overview = self.request(student, "GET", "/api/student/overview", expected=200)
        self.assertEqual(overview["stats"]["enrolled_count"], 8)
        self.assertEqual(overview["stats"]["enrolled_credits"], 27.0)
        _, schedule = self.request(student, "GET", "/api/student/schedule", expected=200)
        self.assertEqual(len(schedule["courses"]), 8)
        self.request(student, "POST", f"/api/student/courses/{cs301}/enroll", {}, 409)

        _, response = self.request(student, "POST", f"/api/student/courses/{cs301}/drop", {}, 200)
        self.assertIn("已退选", response["message"])
        _, overview = self.request(student, "GET", "/api/student/overview", expected=200)
        self.assertEqual(overview["stats"]["enrolled_count"], 7)

        # EC202 容量 18 已被填满；另一位未选这门课的 2023 级同学不应还能选上
        another = self.student("2023010102")
        ec202_for_another = course_id(another, "EC202")
        _, response = self.request(another, "POST", f"/api/student/courses/{ec202_for_another}/enroll", {}, 409)
        self.assertIn("名额已满", response["message"])

    # ---- 教师端 ----

    def test_05_teacher_courses_roster_and_grade_controls(self):
        teacher = self.teacher("T1002")
        _, overview = self.request(teacher, "GET", "/api/teacher/overview", expected=200)
        self.assertEqual(overview["profile"]["name"], "林秋月")
        stats = overview["stats"]
        self.assertEqual((stats["course_count"], stats["student_count"], stats["total_enrolled"]), (2, 11, 17))
        self.assertEqual((stats["graded_count"], stats["pending_count"], stats["passed_count"]), (10, 7, 9))
        self.assertEqual(stats["average_score"], 80.2)
        self.assertEqual(stats["pass_rate"], 90.0)
        _, courses_data = self.request(teacher, "GET", "/api/teacher/courses", expected=200)
        self.assertEqual([item["course_code"] for item in courses_data["items"]], ["CS201", "CS203"])
        cs201_id = courses_data["items"][0]["id"]
        cs203_id = courses_data["items"][1]["id"]

        _, roster = self.request(teacher, "GET", f"/api/teacher/courses/{cs201_id}/students", expected=200)
        self.assertEqual(len(roster["students"]), 8)
        _, roster2 = self.request(teacher, "GET", f"/api/teacher/courses/{cs203_id}/students", expected=200)
        self.assertEqual(len(roster2["students"]), 9)
        # 不属于自己的课程不能查看名单或改成绩
        self.request(teacher, "GET", "/api/teacher/courses/1/students", expected=404)
        self.request(teacher, "PUT", "/api/teacher/courses/1/grades", {"grades": [{"student_id": 1, "score": 80}]}, 404)

        target = next(item for item in roster["students"] if item["student_no"] == "2024010101")
        original = target["score"]
        self.assertEqual(original, 91.0)
        _, response = self.request(teacher, "PUT", f"/api/teacher/courses/{cs201_id}/grades", {"grades": [{"student_id": target["student_id"], "score": 88.5}]}, 200)
        self.assertEqual(response["updated"], 1)
        _, after = self.request(teacher, "GET", f"/api/teacher/courses/{cs201_id}/students", expected=200)
        self.assertEqual(next(item for item in after["students"] if item["student_id"] == target["student_id"])["score"], 88.5)

        # 不合法的成绩不改变原值
        self.request(teacher, "PUT", f"/api/teacher/courses/{cs201_id}/grades", {"grades": [{"student_id": target["student_id"], "score": 120}]}, 400)
        self.request(teacher, "PUT", f"/api/teacher/courses/{cs201_id}/grades", {"grades": [{"student_id": 999999, "score": 80}]}, 400)
        self.request(teacher, "PUT", f"/api/teacher/courses/{cs201_id}/grades", {"grades": []}, 400)
        _, still = self.request(teacher, "GET", f"/api/teacher/courses/{cs201_id}/students", expected=200)
        self.assertEqual(next(item for item in still["students"] if item["student_id"] == target["student_id"])["score"], 88.5)

        # 空值 = 撤回到待出成绩；随后恢复原成绩
        _, response = self.request(teacher, "PUT", f"/api/teacher/courses/{cs201_id}/grades", {"grades": [{"student_id": target["student_id"], "score": ""}]}, 200)
        self.assertEqual(response["updated"], 1)
        _, blank = self.request(teacher, "GET", f"/api/teacher/courses/{cs201_id}/students", expected=200)
        self.assertIsNone(next(item for item in blank["students"] if item["student_id"] == target["student_id"])["score"])
        self.request(teacher, "PUT", f"/api/teacher/courses/{cs201_id}/grades", {"grades": [{"student_id": target["student_id"], "score": original}]}, 200)

    # ---- 管理员 CRUD 与账号同步 ----

    def test_06_admin_crud_and_account_sync(self):
        admin = self.admin()
        _, options = self.request(admin, "GET", "/api/options", expected=200)
        teacher_id = options["teachers"][0]["id"]

        # 新建学生 → 新学生可以用学号 + 默认密码登录
        student_payload = {
            "student_no": "2026990101", "name": "接口测试学生", "gender": "女", "major": "软件工程",
            "grade": "2026级", "class_name": "软工2601班", "phone": "13800009999", "email": "api.student@example.edu.cn",
        }
        _, created = self.request(admin, "POST", "/api/students", student_payload, 201)
        new_student_id = created["item"]["id"]
        login_student = self.student("2026990101")
        _, me = self.request(login_student, "GET", "/api/me", expected=200)
        self.assertEqual(me["user"]["display_name"], "接口测试学生")

        # 修改学号与姓名 → 新学号可登录，旧学号不行
        updated = dict(student_payload, student_no="2026990102", name="接口测试学生改")
        self.request(admin, "PUT", f"/api/students/{new_student_id}", updated, 200)
        self.login(self.new_client(), "2026990101", db.DEFAULT_MEMBER_PASSWORD, "student", expected=401)
        new_login = self.student("2026990102")
        _, me = self.request(new_login, "GET", "/api/me", expected=200)
        self.assertEqual(me["user"]["display_name"], "接口测试学生改")
        self.request(admin, "POST", "/api/students", updated, 409)

        # 新学生先选一门课，再被管理员删除：选课记录与登录账号一并清理
        _, code_data = self.request(new_login, "GET", "/api/student/courses?q=CS301", expected=200)
        cs301_id = code_data["items"][0]["id"]
        self.request(new_login, "POST", f"/api/student/courses/{cs301_id}/enroll", {}, 200)
        self.request(admin, "DELETE", f"/api/students/{new_student_id}", expected=200)
        self.request(new_login, "GET", "/api/student/overview", expected=404)
        self.login(self.new_client(), "2026990102", db.DEFAULT_MEMBER_PASSWORD, "student", expected=401)
        _, cs301_after = self.request(admin, "GET", "/api/courses?q=CS301", expected=200)
        self.assertEqual(cs301_after["items"][0]["enrolled_count"], 8)

        # 新建教师 → 可登录；改工号/姓名同步；删除后会话/登录失效
        teacher_payload = {
            "teacher_no": "T9001", "name": "接口测试教师", "gender": "男", "title": "讲师",
            "department": "计算机与信息工程学院", "phone": "13900009991", "email": "api.teacher@example.edu.cn",
        }
        _, created_teacher = self.request(admin, "POST", "/api/teachers", teacher_payload, 201)
        new_teacher_id = created_teacher["item"]["id"]
        new_teacher_login = self.teacher("T9001")
        _, overview = self.request(new_teacher_login, "GET", "/api/teacher/overview", expected=200)
        self.assertEqual(overview["stats"]["course_count"], 0)

        updated_teacher = dict(teacher_payload, teacher_no="T9002", name="接口测试教师改", title="副教授")
        self.request(admin, "PUT", f"/api/teachers/{new_teacher_id}", updated_teacher, 200)
        self.login(self.new_client(), "T9001", db.DEFAULT_MEMBER_PASSWORD, "teacher", expected=401)
        self.teacher("T9002")
        self.request(admin, "DELETE", f"/api/teachers/{new_teacher_id}", expected=200)
        self.login(self.new_client(), "T9002", db.DEFAULT_MEMBER_PASSWORD, "teacher", expected=401)

        # 有课程的教师不能删
        teacher_with_course = next(item for item in options["teachers"] if item["name"] == "陈知行")
        self.request(admin, "DELETE", f"/api/teachers/{teacher_with_course['id']}", expected=409)

        # 课程 CRUD 与新字段校验
        course_payload = {
            "course_code": "CS900", "name": "接口测试课程", "category": "专业选修", "credits": 2.5, "hours": 40,
            "department": "计算机与信息工程学院", "teacher_id": teacher_id, "semester": "2026 秋",
            "capacity": 45, "weekday": 5, "start_period": 3, "classroom": "计科楼 999", "description": "接口测试课程。",
        }
        _, created_course = self.request(admin, "POST", "/api/courses", course_payload, 201)
        course_id = created_course["item"]["id"]
        self.assertEqual(created_course["item"]["classroom"], "计科楼 999")
        self.assertEqual(created_course["item"]["schedule_label"], "周五 第3-4节 · 计科楼 999")
        self.request(admin, "POST", "/api/courses", course_payload, 409)
        self.request(admin, "POST", "/api/courses", dict(course_payload, course_code="CS901", start_period=2), 400)
        self.request(admin, "POST", "/api/courses", dict(course_payload, course_code="CS901", classroom=""), 400)
        self.request(admin, "POST", "/api/courses", dict(course_payload, course_code="CS901", credits=2.3), 400)
        self.request(admin, "POST", "/api/courses", dict(course_payload, course_code="CS901", teacher_id=999999), 400)

        _, updated_course = self.request(admin, "PUT", f"/api/courses/{course_id}", dict(course_payload, name="接口测试课程改", weekday=1, classroom="计科楼 101"), 200)
        self.assertEqual(updated_course["item"]["weekday"], 1)
        self.assertEqual(updated_course["item"]["schedule_label"], "周一 第3-4节 · 计科楼 101")
        self.request(admin, "DELETE", f"/api/courses/{course_id}", expected=200)
        self.request(admin, "GET", f"/api/courses/{course_id}", expected=404)

    # ---- 列表、搜索、分页与结算数据 ----

    def test_07_admin_lists_filters_and_sql_injection(self):
        admin = self.admin()
        _, page = self.request(admin, "GET", "/api/students", expected=200)
        self.assertEqual((page["total"], page["pages"], len(page["items"])), (24, 3, 8))
        _, page = self.request(admin, "GET", "/api/students?major=" + urllib.parse.quote("软件工程"), expected=200)
        self.assertEqual(page["total"], 4)
        _, page = self.request(admin, "GET", "/api/students?grade=" + urllib.parse.quote("2024级"), expected=200)
        self.assertEqual(page["total"], 8)
        _, page = self.request(admin, "GET", "/api/students?page=99", expected=200)
        self.assertEqual((page["page"], len(page["items"])), (3, 8))
        _, page = self.request(admin, "GET", "/api/students?q=" + urllib.parse.quote("' OR 1=1 --"), expected=200)
        self.assertEqual(page["total"], 0)

        _, courses = self.request(admin, "GET", "/api/courses", expected=200)
        self.assertEqual((courses["total"], courses["pages"]), (15, 2))
        first = courses["items"][0]
        self.assertIn("schedule_label", first)
        self.assertEqual(first["enrolled_count"] + first["remaining"], first["capacity"])
        ec202 = self.request(admin, "GET", "/api/courses?q=EC202", expected=200)[1]["items"][0]
        self.assertEqual((ec202["enrolled_count"], ec202["capacity"], ec202["remaining"]), (18, 18, 0))
        _, elective = self.request(admin, "GET", "/api/courses?category=" + urllib.parse.quote("专业选修"), expected=200)
        self.assertEqual(elective["total"], 4)
        _, ts = self.request(admin, "GET", "/api/teachers?department=" + urllib.parse.quote("外国语学院"), expected=200)
        self.assertEqual(ts["total"], 1)
        self.request(admin, "GET", "/api/not-a-real-endpoint", expected=404)

    # ---- 课程评价 / 教师评价 ----

    def test_08_course_reviews_and_rating_summary(self):
        student = self.student()

        def cid_for(client, code):
            _, data = self.request(client, "GET", "/api/student/courses?q=" + code, expected=200)
            return next(item["id"] for item in data["items"] if item["course_code"] == code)

        cs101 = cid_for(student, "CS101")
        cs207 = cid_for(student, "CS207")

        _, card = self.request(student, "GET", "/api/student/courses?q=CS101", expected=200)
        summary = card["items"][0]
        self.assertEqual((summary["review_count"], summary["avg_rating"]), (2, 4.5))
        self.assertTrue(summary["review_preview"])

        _, data = self.request(student, "GET", f"/api/student/courses/{cs101}/reviews", expected=200)
        self.assertEqual((data["summary"]["count"], data["summary"]["avg_rating"]), (2, 4.5))
        self.assertEqual(data["course"]["teacher_name"], "陈知行")
        self.assertTrue(data["can_review"])
        self.assertIsNone(data["my_review"])
        self.assertEqual(len(data["reviews"]), 2)
        self.assertTrue(all(item["author_name"].endswith("同学") for item in data["reviews"]))
        self.assertTrue(all("student_id" not in item and "name" not in item for item in data["reviews"]))

        # 未选 CS207 的同学不能写评价，但可以查看已有评价
        _, other = self.request(student, "GET", f"/api/student/courses/{cs207}/reviews", expected=200)
        self.assertFalse(other["can_review"])
        self.assertGreaterEqual(other["summary"]["count"], 1)
        self.request(student, "POST", f"/api/student/courses/{cs207}/reviews", {"rating": 5, "content": "想选但还没选上。"}, 403)

        # 发布 → 修改 → 删除
        _, response = self.request(student, "POST", f"/api/student/courses/{cs101}/reviews", {"rating": 5, "content": "陈老师讲得很耐心，收获很大。"}, 200)
        self.assertEqual(response["message"], "评价已发布")
        _, data = self.request(student, "GET", f"/api/student/courses/{cs101}/reviews", expected=200)
        self.assertEqual((data["summary"]["count"], data["summary"]["avg_rating"]), (3, 4.7))
        self.assertEqual((data["my_review"]["rating"], data["my_review"]["content"]), (5, "陈老师讲得很耐心，收获很大。"))
        self.assertEqual(sum(1 for item in data["reviews"] if item["is_mine"]), 1)

        _, response = self.request(student, "POST", f"/api/student/courses/{cs101}/reviews", {"rating": 4, "content": "更新：课堂例子再丰富一点会更好。"}, 200)
        self.assertEqual(response["message"], "评价已更新")
        _, data = self.request(student, "GET", f"/api/student/courses/{cs101}/reviews", expected=200)
        self.assertEqual((data["summary"]["count"], data["summary"]["avg_rating"]), (3, 4.3))
        self.assertEqual(data["my_review"]["rating"], 4)
        _, card = self.request(student, "GET", "/api/student/courses?q=CS101", expected=200)
        self.assertEqual((card["items"][0]["review_count"], card["items"][0]["avg_rating"]), (3, 4.3))
        self.assertEqual(card["items"][0]["review_preview"], "更新：课堂例子再丰富一点会更好。")

        self.request(student, "POST", f"/api/student/courses/{cs101}/reviews", {"rating": 6, "content": "评分超范围"}, 400)
        self.request(student, "POST", f"/api/student/courses/{cs101}/reviews", {"rating": 5, "content": "太"}, 400)
        self.request(student, "POST", f"/api/student/courses/{cs101}/reviews", {"rating": 5, "content": "   "}, 400)

        # 只有学生角色可以访问评价接口
        teacher = self.teacher("T1002")
        self.request(teacher, "GET", f"/api/student/courses/{cs101}/reviews", expected=403)

        self.request(student, "DELETE", f"/api/student/courses/{cs101}/reviews/mine", expected=200)
        _, data = self.request(student, "GET", f"/api/student/courses/{cs101}/reviews", expected=200)
        self.assertEqual((data["summary"]["count"], data["summary"]["avg_rating"]), (2, 4.5))
        self.assertIsNone(data["my_review"])
        self.request(student, "DELETE", f"/api/student/courses/{cs101}/reviews/mine", expected=404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
