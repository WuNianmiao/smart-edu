"""数据库初始化、连接与演示数据。

项目只依赖 Python 标准库：sqlite3 / hashlib / secrets 等。
数据库文件默认位于 data/smart_edu.db；可以通过环境变量 SMART_EDU_DB 覆盖。
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("SMART_EDU_DB", BASE_DIR / "data" / "smart_edu.db"))
SCHEMA_PATH = BASE_DIR / "schema.sql"

# 场景要素的候选值。可在不改数据库结构的前提下直接调整这里。
MAJORS = [
    "计算机科学与技术",
    "软件工程",
    "网络空间安全",
    "人工智能",
    "数据科学与大数据技术",
    "电子信息工程",
    "通信工程",
]
GRADES = ["2022级", "2023级", "2024级", "2025级", "2026级"]
TITLES = ["教授", "副教授", "讲师", "助教"]
DEPARTMENTS = [
    "计算机与信息工程学院",
    "数学与统计学院",
    "外国语学院",
    "经济管理学院",
    "物理与电子工程学院",
]
CATEGORIES = ["专业必修", "专业选修", "公共必修", "通识选修"]
SEMESTERS = ["2025 秋", "2026 春", "2026 秋", "2027 春"]
DEFAULT_SEMESTER = "2026 秋"
GENDERS = ["男", "女"]
WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
PERIOD_STARTS = [1, 3, 5, 7, 9]
PERIOD_LABELS = {
    1: "第1-2节",
    3: "第3-4节",
    5: "第5-6节",
    7: "第7-8节",
    9: "第9-10节",
}
DEFAULT_MEMBER_PASSWORD = "123456"
DEMO_STUDENT_NO = "2024010101"
DEMO_TEACHER_NO = "T1002"


def _now() -> str:
    from datetime import datetime

    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def hash_password(password: str) -> str:
    """ PBKDF2-SHA256 存密码，避免把明文写进数据库。"""
    salt = secrets.token_bytes(16)
    iterations = 180_000
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def verify_password(stored: str, password: str) -> bool:
    try:
        algorithm, iterations, salt_hex, digest_hex = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ---------------------------------------------------------------------------
# 演示数据（全部为虚构数据）
# ---------------------------------------------------------------------------

STUDENTS = [
    # 2026 级
    ("2026060101", "宋知夏", "女", "人工智能", "2026级", "人智2601班", "13800001001", "2026060101@stu.example.edu.cn"),
    ("2026060102", "程一鸣", "男", "人工智能", "2026级", "人智2601班", "13800001002", "2026060102@stu.example.edu.cn"),
    ("2026010101", "叶清欢", "女", "通信工程", "2026级", "通信2601班", "13800001003", "2026010101@stu.example.edu.cn"),
    ("2026020101", "罗予安", "男", "电子信息工程", "2026级", "电子2601班", "13800001004", "2026020101@stu.example.edu.cn"),
    # 2025 级
    ("2025010101", "刘子涵", "女", "计算机科学与技术", "2025级", "计科2501班", "13800002001", "2025010101@stu.example.edu.cn"),
    ("2025010102", "何欣怡", "女", "计算机科学与技术", "2025级", "计科2501班", "13800002002", "2025010102@stu.example.edu.cn"),
    ("2025030101", "高泽宇", "男", "网络空间安全", "2025级", "网安2501班", "13800002003", "2025030101@stu.example.edu.cn"),
    ("2025030102", "林诗琪", "女", "网络空间安全", "2025级", "网安2501班", "13800002004", "2025030102@stu.example.edu.cn"),
    ("2025050101", "徐浩然", "男", "数据科学与大数据技术", "2025级", "大数据2501班", "13800002005", "2025050101@stu.example.edu.cn"),
    # 2024 级
    ("2024010101", "吴俊熙", "男", "计算机科学与技术", "2024级", "计科2401班", "13800003001", "2024010101@stu.example.edu.cn"),
    ("2024010102", "郑可心", "女", "计算机科学与技术", "2024级", "计科2401班", "13800003002", "2024010102@stu.example.edu.cn"),
    ("2024010103", "冯宇轩", "男", "计算机科学与技术", "2024级", "计科2401班", "13800003003", "2024010103@stu.example.edu.cn"),
    ("2024020201", "蒋书瑶", "女", "软件工程", "2024级", "软工2402班", "13800003004", "2024020201@stu.example.edu.cn"),
    ("2024020202", "沈星野", "男", "软件工程", "2024级", "软工2402班", "13800003005", "2024020202@stu.example.edu.cn"),
    ("2024040101", "韩明哲", "男", "人工智能", "2024级", "人智2401班", "13800003006", "2024040101@stu.example.edu.cn"),
    ("2024040102", "唐语嫣", "女", "人工智能", "2024级", "人智2401班", "13800003007", "2024040102@stu.example.edu.cn"),
    ("2024050101", "杨景行", "男", "数据科学与大数据技术", "2024级", "大数据2401班", "13800003008", "2024050101@stu.example.edu.cn"),
    # 2023 级
    ("2023010101", "张雨桐", "女", "计算机科学与技术", "2023级", "计科2301班", "13800004001", "2023010101@stu.example.edu.cn"),
    ("2023010102", "李昊然", "男", "计算机科学与技术", "2023级", "计科2301班", "13800004002", "2023010102@stu.example.edu.cn"),
    ("2023010103", "王思远", "男", "计算机科学与技术", "2023级", "计科2301班", "13800004003", "2023010103@stu.example.edu.cn"),
    ("2023020101", "赵清妍", "女", "软件工程", "2023级", "软工2301班", "13800004004", "2023020101@stu.example.edu.cn"),
    ("2023020102", "陈子墨", "男", "软件工程", "2023级", "软工2301班", "13800004005", "2023020102@stu.example.edu.cn"),
    ("2023030101", "孙嘉木", "男", "网络空间安全", "2023级", "网安2301班", "13800004006", "2023030101@stu.example.edu.cn"),
    ("2023030102", "周若溪", "女", "网络空间安全", "2023级", "网安2301班", "13800004007", "2023030102@stu.example.edu.cn"),
]

TEACHERS = [
    ("T1001", "陈知行", "男", "教授", "计算机与信息工程学院", "13900001001", "chenzhixing@example.edu.cn"),
    ("T1002", "林秋月", "女", "副教授", "计算机与信息工程学院", "13900001002", "linqiuyue@example.edu.cn"),
    ("T1003", "周启明", "男", "副教授", "计算机与信息工程学院", "13900001003", "zhouqiming@example.edu.cn"),
    ("T1004", "许清和", "男", "讲师", "计算机与信息工程学院", "13900001004", "xuqinghe@example.edu.cn"),
    ("T1005", "沈书言", "女", "讲师", "计算机与信息工程学院", "13900001005", "shenshuyan@example.edu.cn"),
    ("T1006", "顾明远", "男", "教授", "计算机与信息工程学院", "13900001006", "gumingyuan@example.edu.cn"),
    ("T1007", "唐映雪", "女", "副教授", "计算机与信息工程学院", "13900001007", "tangyingxue@example.edu.cn"),
    ("T1008", "贺清风", "男", "教授", "数学与统计学院", "13900001008", "heqingfeng@example.edu.cn"),
    ("T1009", "苏婉宁", "女", "副教授", "数学与统计学院", "13900001009", "suwanning@example.edu.cn"),
    ("T1010", "方语桐", "女", "讲师", "外国语学院", "13900001010", "fangyutong@example.edu.cn"),
    ("T1011", "陆景行", "男", "副教授", "经济管理学院", "13900001011", "lujingxing@example.edu.cn"),
    ("T1012", "秦观澜", "男", "教授", "物理与电子工程学院", "13900001012", "qinguanlan@example.edu.cn"),
]

# 课程：course_code, name, category, credits, hours, department, teacher_no, semester, capacity, description
COURSES = [
    ("CS101", "程序设计基础", "专业必修", 4.0, 64, "计算机与信息工程学院", "T1001", "2026 秋", 60,
     "以 C 语言为主线，学习结构化程序设计、数组、指针与文件操作，是计算机类专业的入门基石课程。"),
    ("CS201", "数据结构与算法", "专业必修", 4.0, 64, "计算机与信息工程学院", "T1002", "2026 秋", 55,
     "系统讲解线性表、树、图、查找与排序，并结合算法复杂度分析训练程序设计能力。"),
    ("CS203", "数据库原理", "专业必修", 3.5, 56, "计算机与信息工程学院", "T1002", "2026 秋", 50,
     "围绕关系模型、SQL、范式设计与事务并发控制展开，包含数据库设计与查询优化实践。"),
    ("CS205", "计算机网络", "专业必修", 3.0, 48, "计算机与信息工程学院", "T1003", "2026 秋", 50,
     "介绍 TCP/IP 体系结构、数据链路层、网络层与传输层协议，理解互联网的工作方式。"),
    ("CS207", "操作系统", "专业必修", 4.0, 64, "计算机与信息工程学院", "T1004", "2026 秋", 45,
     "学习进程与线程、调度、内存管理、文件系统和并发同步，建立系统级编程思维。"),
    ("CS301", "软件工程", "专业选修", 2.5, 40, "计算机与信息工程学院", "T1005", "2026 秋", 55,
     "以项目为驱动，覆盖需求分析、系统设计、敏捷开发、测试与软件维护等软件生命周期。"),
    ("CS303", "人工智能导论", "专业选修", 3.0, 48, "计算机与信息工程学院", "T1006", "2026 秋", 60,
     "概览人工智能的发展脉络、知识表示、搜索、机器学习与神经网络的基本思想。"),
    ("CS305", "网络空间安全基础", "专业选修", 2.5, 40, "计算机与信息工程学院", "T1007", "2026 秋", 45,
     "从密码学基础、身份认证到常见 Web 攻击与防护，建立网络空间安全的整体认知。"),
    ("CS307", "数据可视化技术", "专业选修", 2.0, 32, "计算机与信息工程学院", "T1005", "2026 秋", 40,
     "学习数据映射、视觉编码与交互设计，使用可视化方法讲清楚数据背后的故事。"),
    ("MA101", "高等数学（上）", "公共必修", 5.0, 80, "数学与统计学院", "T1008", "2026 秋", 90,
     "涵盖极限、导数、微分中值定理、不定积分与定积分，为后续专业课程提供数学工具。"),
    ("MA203", "线性代数", "公共必修", 3.0, 48, "数学与统计学院", "T1009", "2026 秋", 80,
     "学习矩阵、行列式、向量空间、特征值与二次型，理解线性变换的代数结构。"),
    ("EN101", "大学英语", "公共必修", 3.0, 48, "外国语学院", "T1010", "2026 秋", 50,
     "融语言能力与学术素养于一体，通过主题阅读、听力与口语表达提升综合英语应用能力。"),
    ("MG201", "管理学原理", "通识选修", 2.0, 32, "经济管理学院", "T1011", "2026 秋", 70,
     "介绍计划、组织、领导与控制等管理职能，培养面向复杂组织的系统性思维能力。"),
    ("PH101", "大学物理", "公共必修", 4.0, 64, "物理与电子工程学院", "T1012", "2026 秋", 80,
     "学习力学、电磁学与光学的基本规律，强调物理模型建立和实验探究能力。"),
    ("EC202", "创新创业基础", "通识选修", 2.0, 32, "经济管理学院", "T1011", "2026 秋", 18,
     "从机会识别、商业模式设计到路演表达，体验从创意到创业项目的完整过程。"),
]

# 标准排课时间：课程编号 -> (星期几 1-7, 起始节次 1/3/5/7/9, 教室)
# 所有课程都安排在工作日、连续两节；故意保留少量撞课组合（例如 CS303 与 CS307），
# 用来在选课端演示“时间冲突”的拦截。
COURSE_SCHEDULE = {
    "CS101": (1, 3, "计科楼 102"),
    "CS201": (2, 3, "计科楼 201"),
    "CS203": (3, 5, "计科楼 305"),
    "CS205": (4, 3, "计科楼 208"),
    "CS207": (1, 5, "计科楼 210"),
    "CS301": (2, 7, "软件楼 301"),
    "CS303": (3, 3, "人智楼 201"),
    "CS305": (4, 3, "网安楼 101"),
    "CS307": (3, 3, "数据楼 402"),
    "MA101": (2, 1, "理学楼 101"),
    "MA203": (5, 1, "理学楼 203"),
    "EN101": (3, 1, "博学楼 305"),
    "MG201": (4, 5, "经管楼 206"),
    "PH101": (5, 5, "格物楼 108"),
    "EC202": (1, 7, "创业中心 201"),
}


def format_schedule(weekday: int, start_period: int, classroom: str = "") -> str:
    """把 weekday/start_period 转成页面显示的“周一 第3-4节 · 教室”。"""
    day = WEEKDAYS[weekday - 1] if 1 <= weekday <= 7 else "待定"
    period = PERIOD_LABELS.get(start_period, "待定")
    return f"{day} {period}" + (f" · {classroom}" if classroom else "")


# 课程评价 / 教师评价演示数据：课程编号 -> [(评分 1-5, 评价内容), ...]
# 发布者从选了这门课的学生中依次选取（示范学生不参与预置评价，留给他自己写）。
REVIEW_TEMPLATES = {
    "CS101": [
        (5, "陈老师讲得很细，指针和数组这些难点会带着一步步画图理解，作业量适中。"),
        (4, "课堂节奏很稳，上机例子也多；零基础的话建议课前先预习一下语法。"),
    ],
    "CS201": [
        (5, "林老师把数据结构和算法串得很清楚，课后题很有代表性，认真做完收获很大。"),
        (4, "课堂提问不少，抽象内容会结合代码演示；考试重理解，不是背模板。"),
        (5, "老师很有耐心，答疑也及时，树的遍历和图那一章讲得尤其好。"),
    ],
    "CS203": [
        (5, "林老师的数据库课思路很清晰，SQL 练习和项目结合得紧，学完能自己设计表。"),
        (4, "事务和范式部分节奏偏快，不过课件会提前发，方便回去慢慢消化。"),
        (4, "作业量适中，老师批改很认真，会指出查询语句哪里还可以优化。"),
    ],
    "CS205": [
        (4, "周老师把协议分层讲得很系统，抓包实验很直观，就是内容量有点大。"),
        (5, "课堂氛围不错，协议分析题讲得透，平时认真跟下来期末不慌。"),
    ],
    "CS207": [
        (4, "许老师的操作系统课逻辑性强，进程调度和内存管理会配很多例子。"),
        (3, "这门课本来就不容易，老师讲得不错，但节奏偏快，需要课后花时间补实验。"),
        (4, "Linux 实验很有用，老师答疑也及时，建议提前复习 C 语言指针。"),
    ],
    "CS301": [
        (5, "沈老师的软件工程课是项目驱动的，会带着做需求分析和答辩，很接近真实开发。"),
        (4, "课程偏实践，小组作业占比较大；老师会认真给每个小组反馈。"),
    ],
    "CS303": [
        (5, "顾老师知识面很广，从搜索到神经网络都能讲出直觉，课堂案例很有意思。"),
        (4, "内容覆盖面广、节奏快，适合有一定编程基础的同学，课后多查资料会更好。"),
        (5, "老师很鼓励提问，作业有一定挑战但能真正学到东西。"),
    ],
    "CS305": [
        (5, "唐老师把密码学和 Web 安全串起来了，实验有挑战但很有意思。"),
        (4, "案例贴近实际，课堂互动多，能学到不少实用的安全思路。"),
    ],
    "CS307": [
        (5, "沈老师的数据可视化课作业很开放，会教怎么用图表讲清一个故事。"),
        (4, "课堂氛围轻松，老师点评认真；想拿高分的话多花心思在交互细节上。"),
    ],
    "MA101": [
        (4, "贺老师把极限和导数讲得很扎实，例题经典，推导过程也很清楚。"),
        (4, "高数内容多，课堂节奏紧凑，课后要刷够题；老师答疑很负责。"),
        (5, "板书漂亮，重点突出，难题会换一种方法再讲一遍。"),
    ],
    "MA203": [
        (4, "苏老师把线性代数的几何意义讲得比较直观，矩阵变换不再只是死算。"),
        (3, "老师很认真，但课堂节奏偏快，线性空间那部分建议提前预习。"),
        (4, "作业难度适中，考前复习课总结得挺有用。"),
    ],
    "EN101": [
        (5, "方老师的口语环节很多，课堂不死板，会鼓励大家开口表达。"),
        (4, "平时听写和小组展示比较多，按老师的要求准备，期末复习会比较有方向。"),
    ],
    "MG201": [
        (4, "陆老师的管理学课案例很多，课堂氛围轻松，讨论题也挺有意思。"),
        (4, "论文和小组汇报占一定比例，老师对格式要求比较严，但反馈很具体。"),
        (5, "讲课风趣，会结合很多真实企业案例，听完很有启发。"),
    ],
    "PH101": [
        (4, "秦老师把物理模型讲得清楚，演示实验很吸引人，课后题要认真做。"),
        (3, "课程内容偏多、节奏较快，不过老师会整理公式手册，复习时很有帮助。"),
        (4, "课堂气氛不错，答疑很耐心，喜欢物理的话会听得很有意思。"),
    ],
    "EC202": [
        (4, "陆老师的创新创业课互动很多，会请学长学姐来做分享，课堂挺开眼界。"),
        (4, "课程偏实战，需要组队完成商业计划书，老师会给很具体的修改意见。"),
    ],
}


def seed_data(conn: sqlite3.Connection) -> None:
    """写入演示数据（仅在业务表为空时调用）。"""
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        conn.execute(
            "INSERT INTO users (username, password_hash, display_name, role) VALUES (?, ?, ?, ?)",
            ("admin", hash_password("admin123"), "教务管理员", "admin"),
        )

    if conn.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
        conn.executemany(
            """
            INSERT INTO students (student_no, name, gender, major, grade, class_name, phone, email)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            STUDENTS,
        )

    if conn.execute("SELECT COUNT(*) FROM teachers").fetchone()[0] == 0:
        conn.executemany(
            """
            INSERT INTO teachers (teacher_no, name, gender, title, department, phone, email)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            TEACHERS,
        )

    if conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0] == 0:
        rows = []
        for course in COURSES:
            code = course[0]
            weekday, start_period, classroom = COURSE_SCHEDULE[code]
            rows.append(course[:9] + (weekday, start_period, classroom) + course[9:])
        conn.executemany(
            """
            INSERT INTO courses
                (course_code, name, category, credits, hours, department, teacher_id, semester, capacity,
                 weekday, start_period, classroom, description)
            VALUES (?, ?, ?, ?, ?, ?, (SELECT id FROM teachers WHERE teacher_no = ?), ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )

    _seed_member_accounts(conn)
    if conn.execute("SELECT COUNT(*) FROM enrollments").fetchone()[0] == 0:
        _seed_enrollments(conn)
    if conn.execute("SELECT COUNT(*) FROM course_reviews").fetchone()[0] == 0:
        _seed_reviews(conn)


def _seed_member_accounts(conn: sqlite3.Connection) -> None:
    """为演示学生 / 教师开通登录账号：学号或工号为账号，默认密码 123456。"""
    existing = conn.execute(
        "SELECT COUNT(*) FROM users WHERE role IN ('student', 'teacher')"
    ).fetchone()[0]
    if existing:
        return

    member_hash = hash_password(DEFAULT_MEMBER_PASSWORD)
    for row in conn.execute("SELECT id, student_no, name FROM students ORDER BY id").fetchall():
        conn.execute(
            "INSERT INTO users (username, password_hash, display_name, role, profile_id) VALUES (?, ?, ?, 'student', ?)",
            (row["student_no"], member_hash, row["name"], row["id"]),
        )
    for row in conn.execute("SELECT id, teacher_no, name FROM teachers ORDER BY id").fetchall():
        conn.execute(
            "INSERT INTO users (username, password_hash, display_name, role, profile_id) VALUES (?, ?, ?, 'teacher', ?)",
            (row["teacher_no"], member_hash, row["name"], row["id"]),
        )


def _seed_enrollments(conn: sqlite3.Connection) -> None:
    """生成演示选课与成绩数据。

    生成时保证：
    - 每位已选学生的课表没有时间冲突（CS303/CS307、CS205/CS305 等撞课组合只选其一）
    - 通识选修 EC202 的容量 18 被正好填满，便于演示“已满”状态
    - 2023级、2024级大部分课程已有成绩，2025级、2026级以未出成绩为主
    - 示范学生 2024010101 有一套固定的成绩，方便登录后直接查看
    """
    students = [
        dict(row)
        for row in conn.execute("SELECT id, student_no, name, grade FROM students ORDER BY id").fetchall()
    ]
    courses = {
        row["course_code"]: dict(row)
        for row in conn.execute(
            "SELECT id, course_code, weekday, start_period, capacity FROM courses"
        ).fetchall()
    }

    pools = {
        "2023级": ["CS207", "CS301", "CS305", "CS303", "MA203", "MG201", "EN101", "CS203",
                   "CS205", "CS201", "CS101", "PH101", "CS307", "MA101"],
        "2024级": ["CS201", "CS203", "CS205", "CS101", "MA101", "EN101", "CS301", "CS307",
                   "MG201", "PH101", "MA203", "CS303", "CS305", "CS207"],
        "2025级": ["CS101", "MA101", "EN101", "PH101", "MA203", "MG201", "CS201", "CS203",
                   "CS303", "CS307", "CS301", "CS207"],
        "2026级": ["CS101", "MA101", "EN101", "PH101", "MG201", "MA203", "CS201", "CS303",
                   "CS307", "CS205"],
    }
    targets = {"2023级": 6, "2024级": 6, "2025级": 5, "2026级": 4}

    selections: dict[int, list[str]] = {student["id"]: [] for student in students}
    demo_codes = ["CS101", "CS201", "CS203", "CS205", "EN101", "MA101"]

    for grade, pool in pools.items():
        cohort = [student for student in students if student["grade"] == grade]
        for index, student in enumerate(cohort):
            if student["student_no"] == DEMO_STUDENT_NO:
                selections[student["id"]] = demo_codes.copy()
                continue
            offset = index % len(pool)
            ordered = pool[offset:] + pool[:offset]
            chosen: list[str] = []
            occupied: set[tuple[int, int]] = set()
            for code in ordered:
                course = courses.get(code)
                if not course:
                    continue
                slot = (course["weekday"], course["start_period"])
                if slot in occupied:
                    continue
                chosen.append(code)
                occupied.add(slot)
                if len(chosen) == targets[grade]:
                    break
            selections[student["id"]] = chosen

    # 把 EC202（周一 7-8 节）加到 18 名学生课表里：它不与任何其他课程时间冲突。
    priority: list[dict] = []
    for grade in ("2024级", "2025级", "2026级", "2023级"):
        priority.extend(student for student in students if student["grade"] == grade)
    added = 0
    for student in priority:
        if added == courses["EC202"]["capacity"]:
            break
        chosen = selections[student["id"]]
        if "EC202" in chosen:
            continue
        chosen.append("EC202")
        added += 1
    if added != courses["EC202"]["capacity"]:
        raise RuntimeError("演示选课数据生成失败：EC202 容量未被填满")

    # 检查时间冲突与容量，避免演示数据本身违反规则。
    counts: dict[str, int] = {}
    for student in students:
        slots: set[tuple[int, int]] = set()
        for code in selections[student["id"]]:
            course = courses[code]
            slot = (course["weekday"], course["start_period"])
            if slot in slots:
                raise RuntimeError(f"演示选课数据存在时间冲突：{student['student_no']} / {code}")
            slots.add(slot)
            counts[code] = counts.get(code, 0) + 1
    for code, count in counts.items():
        if count > courses[code]["capacity"]:
            raise RuntimeError(f"演示选课数据超出容量：{code} ({count}/{courses[code]['capacity']})")

    demo_scores = {
        "CS101": 85.0,
        "CS201": 91.0,
        "CS203": 82.0,
        "CS205": None,
        "EN101": 76.0,
        "MA101": 88.0,
        "EC202": None,
    }
    rows: list[tuple[int, int, float | None]] = []
    for student in students:
        for code in selections[student["id"]]:
            course = courses[code]
            if student["student_no"] == DEMO_STUDENT_NO:
                score = demo_scores.get(code)
            elif student["grade"] in ("2023级", "2024级"):
                seed = sum(ord(char) for char in (student["student_no"] + code))
                if (seed + student["id"] + course["id"]) % 5 == 0:
                    score = None
                else:
                    score = float(57 + ((seed * 7 + student["id"] * 3 + course["id"] * 11) % 42))
            else:
                score = None
            rows.append((student["id"], course["id"], score))
    conn.executemany(
        "INSERT INTO enrollments (student_id, course_id, score) VALUES (?, ?, ?)",
        rows,
    )


def _seed_reviews(conn: sqlite3.Connection) -> None:
    """为每门课写入 2-3 条已有评价，发布者都来自选了这门课的学生。"""
    for code, templates in REVIEW_TEMPLATES.items():
        course = conn.execute("SELECT id FROM courses WHERE course_code = ?", (code,)).fetchone()
        if not course:
            continue
        reviewers = conn.execute(
            """
            SELECT e.student_id
            FROM enrollments e JOIN students s ON s.id = e.student_id
            WHERE e.course_id = ? AND s.student_no <> ?
            ORDER BY s.student_no
            LIMIT ?
            """,
            (course["id"], DEMO_STUDENT_NO, len(templates)),
        ).fetchall()
        for (rating, content), reviewer in zip(templates, reviewers):
            conn.execute(
                "INSERT INTO course_reviews (course_id, student_id, rating, content) VALUES (?, ?, ?, ?)",
                (course["id"], reviewer["student_id"], rating, content),
            )


def init_db(force: bool = False) -> bool:
    """建表并在首次运行时写入演示数据。返回是否新建了数据库文件。"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    is_new = not DB_PATH.exists()
    if force:
        for suffix in ("", "-wal", "-shm"):
            candidate = Path(str(DB_PATH) + suffix)
            if candidate.exists():
                candidate.unlink()
        is_new = True

    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    conn = get_connection()
    try:
        conn.executescript(schema)
        columns = {row[1] for row in conn.execute("PRAGMA table_info(courses)").fetchall()}
        if not {"weekday", "start_period", "classroom"} <= columns:
            raise RuntimeError(
                "数据库结构是旧版本，请运行 python database.py --force 重新生成演示数据。"
            )
        seed_data(conn)
        conn.commit()
    finally:
        conn.close()
    return is_new


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="初始化智教云演示数据库")
    parser.add_argument("--force", action="store_true", help="删除现有数据库并重建演示数据")
    args = parser.parse_args()
    created = init_db(force=args.force)
    print(f"数据库已就绪：{DB_PATH}")
    print("已重建演示数据。" if args.force else ("首次初始化完成。" if created else "使用已有数据。"))
