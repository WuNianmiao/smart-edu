-- 智教云 · 智慧教育管理展示系统
-- 数据库：SQLite 3（首次启动时由 database.py 自动执行本文件）
-- 说明：演示数据均为虚构数据，仅用于课程项目展示。
-- 本版本升级为三角色（管理员 / 学生 / 教师）与选课、成绩数据。

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    display_name  TEXT NOT NULL DEFAULT '管理员',
    role          TEXT NOT NULL DEFAULT 'admin' CHECK (role IN ('admin', 'student', 'teacher')),
    profile_id    INTEGER,
    created_at    TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX IF NOT EXISTS idx_users_role_profile ON users (role, profile_id);

CREATE TABLE IF NOT EXISTS students (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    student_no  TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    gender      TEXT NOT NULL CHECK (gender IN ('男', '女')),
    major       TEXT NOT NULL,
    grade       TEXT NOT NULL,
    class_name  TEXT NOT NULL,
    phone       TEXT NOT NULL DEFAULT '',
    email       TEXT NOT NULL DEFAULT '',
    created_at  TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at  TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS teachers (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    teacher_no  TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    gender      TEXT NOT NULL CHECK (gender IN ('男', '女')),
    title       TEXT NOT NULL,
    department  TEXT NOT NULL,
    phone       TEXT NOT NULL DEFAULT '',
    email       TEXT NOT NULL DEFAULT '',
    created_at  TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at  TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS courses (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    course_code  TEXT NOT NULL UNIQUE,
    name         TEXT NOT NULL,
    category     TEXT NOT NULL,
    credits      REAL NOT NULL CHECK (credits > 0 AND credits <= 12),
    hours        INTEGER NOT NULL CHECK (hours > 0 AND hours <= 300),
    department   TEXT NOT NULL,
    teacher_id   INTEGER NOT NULL,
    semester     TEXT NOT NULL,
    capacity     INTEGER NOT NULL CHECK (capacity > 0 AND capacity <= 500),
    weekday      INTEGER NOT NULL CHECK (weekday BETWEEN 1 AND 7),
    start_period INTEGER NOT NULL CHECK (start_period IN (1, 3, 5, 7, 9)),
    classroom    TEXT NOT NULL DEFAULT '',
    description  TEXT NOT NULL DEFAULT '',
    created_at   TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at   TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (teacher_id) REFERENCES teachers (id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);

-- 选课记录 + 成绩（score 为 NULL 表示已选课、尚未出成绩）
CREATE TABLE IF NOT EXISTS enrollments (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id  INTEGER NOT NULL,
    course_id   INTEGER NOT NULL,
    score       REAL CHECK (score IS NULL OR (score >= 0 AND score <= 100)),
    selected_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at  TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    UNIQUE (student_id, course_id),
    FOREIGN KEY (student_id) REFERENCES students (id) ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES courses (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_students_name ON students (name);
CREATE INDEX IF NOT EXISTS idx_students_major_grade ON students (major, grade);
CREATE INDEX IF NOT EXISTS idx_teachers_department ON teachers (department);
CREATE INDEX IF NOT EXISTS idx_courses_teacher ON courses (teacher_id);
CREATE INDEX IF NOT EXISTS idx_courses_category ON courses (category);
CREATE INDEX IF NOT EXISTS idx_courses_department ON courses (department);
CREATE INDEX IF NOT EXISTS idx_enrollments_student ON enrollments (student_id);
CREATE INDEX IF NOT EXISTS idx_enrollments_course ON enrollments (course_id);

-- 课程评价 / 教师评价：每名已选课学生每门课一条，可修改或删除
CREATE TABLE IF NOT EXISTS course_reviews (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id   INTEGER NOT NULL,
    student_id  INTEGER NOT NULL,
    rating      INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    content     TEXT NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at  TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    UNIQUE (student_id, course_id),
    FOREIGN KEY (course_id) REFERENCES courses (id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES students (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_course_reviews_course ON course_reviews (course_id);
