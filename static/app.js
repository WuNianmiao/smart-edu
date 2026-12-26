/* 智教云 · 智慧教育管理展示系统 —— 前端交互（原生 JavaScript，无外部依赖） */
(() => {
  'use strict';

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

  const PAGES = {
    admin: {
      dashboard: { label: '数据总览', icon: 'dashboard' },
      students: { label: '学生管理', icon: 'students' },
      teachers: { label: '教师管理', icon: 'teachers' },
      courses: { label: '课程管理', icon: 'courses' },
    },
    student: {
      'student-home': { label: '我的首页', icon: 'home' },
      'student-courses': { label: '选课中心', icon: 'courses' },
      'student-schedule': { label: '我的课表', icon: 'calendar' },
      'student-grades': { label: '成绩查询', icon: 'chart' },
    },
    teacher: {
      'teacher-home': { label: '教学概览', icon: 'dashboard' },
      'teacher-courses': { label: '我的课程', icon: 'courses' },
      'teacher-grades': { label: '成绩录入', icon: 'edit' },
    },
  };

  const ROLE_META = {
    admin: { label: '管理员', sidebarRole: '系统管理员', section: '教务管理', home: 'dashboard' },
    student: { label: '学生', sidebarRole: '学生', section: '学生端', home: 'student-home' },
    teacher: { label: '教师', sidebarRole: '教师', section: '教师端', home: 'teacher-home' },
  };

  const LOGIN_ROLES = {
    student: {
      button: '进入学生端',
      sub: '登录学生端，查看课表、选课与成绩。',
      accountLabel: '学号',
      placeholder: '请输入学号',
      demo: { username: '2024010101', password: '123456' },
      demoHtml: '学号 <code>2024010101</code>　密码 <code>123456</code>',
    },
    teacher: {
      button: '进入教师端',
      sub: '登录教师端，查看课程名单与录入成绩。',
      accountLabel: '工号',
      placeholder: '请输入工号',
      demo: { username: 'T1002', password: '123456' },
      demoHtml: '工号 <code>T1002</code>　密码 <code>123456</code>',
    },
    admin: {
      button: '进入管理台',
      sub: '登录管理台，维护学生、教师与课程基础数据。',
      accountLabel: '账号',
      placeholder: '请输入管理员账号',
      demo: { username: 'admin', password: 'admin123' },
      demoHtml: '账号 <code>admin</code>　密码 <code>admin123</code>',
    },
  };

  const ENTITY = {
    students: {
      singular: '学生',
      plural: '学生',
      eyebrow: '学生档案 · 基础数据管理',
      kicker: 'STUDENT DIRECTORY',
      title: '学生管理',
      subtitle: '集中维护学生基础信息，让每一份档案清晰可查。',
      searchPlaceholder: '搜索姓名、学号、专业或班级…',
      filters: [
        { key: 'major', all: '全部专业', options: 'majors' },
        { key: 'grade', all: '全部年级', options: 'grades' },
      ],
      addLabel: '新增学生',
    },
    teachers: {
      singular: '教师',
      plural: '教师',
      eyebrow: '教师队伍 · 基础数据管理',
      kicker: 'FACULTY DIRECTORY',
      title: '教师管理',
      subtitle: '管理教师基础信息与所属院系，快速了解师资队伍。',
      searchPlaceholder: '搜索姓名、工号、职称或院系…',
      filters: [{ key: 'department', all: '全部院系', options: 'departments' }],
      addLabel: '新增教师',
    },
    courses: {
      singular: '课程',
      plural: '课程',
      eyebrow: '课程资源 · 基础数据管理',
      kicker: 'COURSE CATALOG',
      title: '课程管理',
      subtitle: '维护课程开设信息，把课程、任课教师与开课安排集中呈现。',
      searchPlaceholder: '搜索课程名称、编号、教师或简介…',
      filters: [
        { key: 'category', all: '全部类别', options: 'categories' },
        { key: 'department', all: '全部院系', options: 'departments' },
      ],
      addLabel: '新增课程',
    },
  };

  const CATEGORY_CLASS = {
    '专业必修': 'badge-teal',
    '专业选修': 'badge-blue',
    '公共必修': 'badge-amber',
    '通识选修': 'badge-purple',
  };
  const CATEGORY_COLOR = {
    '专业必修': '#2d9075',
    '专业选修': '#4e7fbe',
    '公共必修': '#d99a47',
    '通识选修': '#7e68b6',
  };
  const TITLE_CLASS = {
    '教授': 'badge-amber',
    '副教授': 'badge-teal',
    '讲师': 'badge-blue',
    '助教': 'badge-neutral',
  };
  const FALLBACK_COLORS = ['#2d9075', '#4e7fbe', '#d99a47', '#7e68b6', '#c36259'];
  const COURSE_CATEGORIES = ['专业必修', '专业选修', '公共必修', '通识选修'];
  const WEEKDAY_LABELS = ['', '周一', '周二', '周三', '周四', '周五', '周六', '周日'];
  const SLOT_PERIODS = [1, 3, 5, 7, 9];
  const SLOT_TIMES = {
    1: '08:00–09:40',
    3: '10:00–11:40',
    5: '14:00–15:40',
    7: '16:00–17:40',
    9: '19:00–20:40',
  };

  const state = {
    user: null,
    meta: null,
    view: null,
    loginRole: 'student',
    lists: {},
    studentCatalog: { items: [], total: 0, page: 1, pages: 1, filters: { q: '', category: '' } },
    teacherWorkspace: { courses: [], course: null, students: [], selectedCourseId: null, dirty: false },
    catalogSeq: 0,
    teacherRosterSeq: 0,
    reviewDrawer: null,
    rosterDrawer: null,
    actionBusy: false,
    viewSeq: 0,
    listSeq: { students: 0, teachers: 0, courses: 0 },
  };

  let searchTimer = null;
  let confirmResolver = null;

  // ------------------------------------------------------------------------
  // 通用小工具
  // ------------------------------------------------------------------------

  function icon(name) {
    return `<svg viewBox="0 0 24 24" aria-hidden="true"><use href="#i-${name}"></use></svg>`;
  }

  function esc(value) {
    return String(value ?? '').replace(/[&<>"']/g, (character) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
    })[character]);
  }

  function hashTone(value) {
    return Array.from(String(value || '')).reduce((total, char) => total + char.codePointAt(0), 0) % 5;
  }

  function greeting() {
    const hour = new Date().getHours();
    if (hour < 6) return '夜深了';
    if (hour < 11) return '上午好';
    if (hour < 14) return '中午好';
    if (hour < 18) return '下午好';
    return '晚上好';
  }

  function formatCredits(value) {
    return Number(value || 0).toFixed(1);
  }

  function formatScore(value) {
    if (value === null || value === undefined) return '—';
    return Number(value).toFixed(1).replace(/\.0$/, '');
  }

  function formatPercent(value) {
    if (value === null || value === undefined) return '—';
    return Number(value).toFixed(1).replace(/\.0$/, '');
  }

  function formatDateTime(value) {
    if (!value) return '—';
    const parts = String(value).split(' ');
    return parts.length > 1 ? `${parts[0]} ${parts[1].slice(0, 5)}` : String(value);
  }

  function todayLabel() {
    const now = new Date();
    const weekdays = ['日', '一', '二', '三', '四', '五', '六'];
    return `${now.getMonth() + 1}月${now.getDate()}日 · 周${weekdays[now.getDay()]}`;
  }

  function updateDateChip() {
    const target = $('#topbar-date span');
    if (target) target.textContent = todayLabel();
  }

  function defaultFilters(resource) {
    const filters = { q: '' };
    for (const filter of ENTITY[resource].filters) filters[filter.key] = '';
    return filters;
  }

  function freshList(resource) {
    return { items: [], total: 0, page: 1, pages: 1, filters: defaultFilters(resource) };
  }

  function applyTemplateAnimation(element) {
    element.classList.remove('view-enter');
    void element.offsetWidth;
    element.classList.add('view-enter');
  }

  // ------------------------------------------------------------------------
  // API 请求
  // ------------------------------------------------------------------------

  class ApiError extends Error {
    constructor(message, status = 0, field = null, handled = false) {
      super(message);
      this.name = 'ApiError';
      this.status = status;
      this.field = field;
      this.handled = handled;
    }
  }

  async function api(url, options = {}) {
    const init = {
      method: options.method || 'GET',
      credentials: 'same-origin',
      headers: { Accept: 'application/json' },
    };
    if (options.body !== undefined) {
      init.headers['Content-Type'] = 'application/json';
      init.body = JSON.stringify(options.body);
    }

    let response;
    try {
      response = await fetch(url, init);
    } catch (networkError) {
      throw new ApiError('暂时无法连接服务，请确认后端已启动，然后再试一次。');
    }

    let payload = null;
    try {
      payload = await response.json();
    } catch (parseError) {
      payload = null;
    }

    if (response.status === 401 && url !== '/api/login' && url !== '/api/me') {
      state.user = null;
      showLogin();
      showToast('登录已过期，请重新登录', 'error');
      throw new ApiError('登录已过期', 401, null, true);
    }

    if (!response.ok) {
      throw new ApiError(payload?.message || '操作没有成功，请稍后再试', response.status, payload?.field || null);
    }
    return payload;
  }

  async function loadMeta() {
    state.meta = await api('/api/options');
    return state.meta;
  }

  // ------------------------------------------------------------------------
  // 启动、登录、会话
  // ------------------------------------------------------------------------

  async function boot() {
    updateDateChip();
    try {
      const data = await api('/api/me');
      if (data.user) {
        state.user = data.user;
        await enterApp();
      } else {
        showLogin();
      }
    } catch (error) {
      showLogin();
      showToast(error.message || '无法连接服务', 'error');
    }
  }

  function showLogin() {
    state.user = null;
    state.view = null;
    closeDrawer(true);
    closeConfirm(false, true);
    closeSidebar();
    $('#app').hidden = true;
    $('#login-view').hidden = false;
    $('#login-error').hidden = true;
    const username = $('#login-username');
    const password = $('#login-password');
    if (username) username.value = '';
    if (password) password.value = '';
    setLoginRole('student', { clearFields: false });
    document.title = '登录 · 智教云';
  }

  function setLoginRole(role, options = {}) {
    if (!LOGIN_ROLES[role]) role = 'student';
    state.loginRole = role;
    const config = LOGIN_ROLES[role];
    $$('.role-tab').forEach((button) => {
      const active = button.dataset.role === role;
      button.classList.toggle('active', active);
      button.setAttribute('aria-selected', active ? 'true' : 'false');
      button.tabIndex = active ? 0 : -1;
    });
    const sub = $('#login-sub');
    if (sub) sub.textContent = config.sub;
    const accountLabel = $('#login-account-label');
    if (accountLabel) accountLabel.textContent = config.accountLabel;
    const username = $('#login-username');
    if (username) username.placeholder = config.placeholder;
    const demoText = $('#demo-account-text');
    if (demoText) demoText.innerHTML = config.demoHtml;
    const submitText = $('#login-submit-text');
    if (submitText) submitText.textContent = config.button;
    if (options.clearFields) {
      if (username) username.value = '';
      const password = $('#login-password');
      if (password) password.value = '';
    }
    const errorBox = $('#login-error');
    if (errorBox) errorBox.hidden = true;
  }

  async function enterApp() {
    $('#login-view').hidden = true;
    $('#app').hidden = false;
    state.teacherWorkspace = { courses: [], course: null, students: [], selectedCourseId: null, dirty: false };
    state.studentCatalog = { items: [], total: 0, page: 1, pages: 1, filters: { q: '', category: '' } };
    state.rosterDrawer = null;
    updateUserUI();
    renderRoleNav();
    if (state.user.role === 'admin') await loadMeta();
    const current = getViewFromHash(state.user.role);
    history.replaceState(null, '', `#/${current}`);
    await route();
  }

  function updateUserUI() {
    if (!state.user) return;
    const name = state.user.display_name || '教务管理员';
    const meta = ROLE_META[state.user.role] || ROLE_META.admin;
    $('#sidebar-display-name').textContent = name;
    $('#topbar-user-name').textContent = name;
    $('#sidebar-avatar').textContent = name.slice(0, 1);
    const sidebarRole = $('#sidebar-role-label');
    if (sidebarRole) sidebarRole.textContent = meta.sidebarRole;
    const section = $('#topbar-section');
    if (section) section.textContent = meta.section;
    const caption = $('#nav-caption');
    if (caption) caption.textContent = state.user.role === 'admin' ? '工作台' : meta.section;
  }

  function renderRoleNav() {
    if (!state.user) return;
    const role = state.user.role;
    const pages = PAGES[role] || PAGES.student;
    $('#main-nav').innerHTML = Object.entries(pages).map(([view, page]) => (
      `<a href="#/${view}" class="nav-item" data-view="${view}">${icon(page.icon)}<span>${page.label}</span></a>`
    )).join('');
  }

  async function handleLogin(form) {
    const username = form.elements.username.value.trim();
    const password = form.elements.password.value;
    const errorBox = $('#login-error');
    errorBox.hidden = true;
    if (!username || !password) {
      errorBox.textContent = '请输入账号和密码';
      errorBox.hidden = false;
      (username ? form.elements.password : form.elements.username).focus();
      return;
    }

    const button = $('#login-submit');
    const original = button.innerHTML;
    button.disabled = true;
    button.innerHTML = '<span class="spinner" style="border-color:rgba(255,255,255,.35); border-top-color:#fff"></span><span>正在登录…</span>';
    try {
      const data = await api('/api/login', {
        method: 'POST',
        body: { username, password, role: state.loginRole },
      });
      state.user = data.user;
      form.reset();
      await enterApp();
    } catch (error) {
      errorBox.textContent = error.message;
      errorBox.hidden = false;
      form.elements.password.focus();
      form.elements.password.select();
    } finally {
      button.disabled = false;
      button.innerHTML = original;
    }
  }

  async function handleLogout() {
    try {
      await api('/api/logout', { method: 'POST' });
    } catch (error) {
      if (!error.handled) {
        showToast(error.message || '退出登录失败', 'error');
        return;
      }
    }
    showLogin();
    history.replaceState(null, '', location.pathname);
    showToast('已退出登录', 'info');
  }

  // ------------------------------------------------------------------------
  // 路由
  // ------------------------------------------------------------------------

  function getViewFromHash(role = state.user?.role || 'student') {
    const value = location.hash.replace(/^#\/?/, '');
    const pages = PAGES[role] || PAGES.student;
    return pages[value] ? value : ROLE_META[role]?.home || 'student-home';
  }

  function updateActiveNav(view) {
    $$('.nav-item').forEach((item) => item.classList.toggle('active', item.dataset.view === view));
    if (!state.user) return;
    const pages = PAGES[state.user.role] || {};
    const current = $('#topbar-current');
    if (current) current.textContent = pages[view]?.label || '';
    const section = $('#topbar-section');
    if (section) section.textContent = ROLE_META[state.user.role]?.section || '';
  }

  function closeSidebar() {
    const sidebar = $('#sidebar');
    const scrim = $('#sidebar-backdrop');
    if (!sidebar) return;
    sidebar.classList.remove('is-open');
    if (scrim) scrim.hidden = true;
  }

  function openSidebar() {
    $('#sidebar').classList.add('is-open');
    $('#sidebar-backdrop').hidden = false;
  }

  async function route() {
    if (!state.user) return;
    const role = state.user.role;
    const pages = PAGES[role];
    if (!pages) {
      await handleLogout();
      return;
    }
    const view = getViewFromHash(role);
    if (location.hash !== `#/${view}`) history.replaceState(null, '', `#/${view}`);
    if (state.view !== view) {
      state.view = view;
      if (ENTITY[view]) state.lists[view] = freshList(view);
      if (view === 'student-courses') {
        state.studentCatalog = { items: [], total: 0, page: 1, pages: 1, filters: { q: '', category: '' } };
      }
    }
    updateActiveNav(view);
    closeSidebar();
    document.title = `${pages[view].label} · 智教云`;
    const root = $('#view-root');
    const seq = ++state.viewSeq;
    applyTemplateAnimation(root);
    if (role === 'admin') {
      if (view === 'dashboard') await renderDashboard(seq);
      else renderListView(view);
    } else if (role === 'student') {
      await renderStudentView(view, seq);
    } else {
      await renderTeacherView(view, seq);
    }
    if (root) root.scrollTop = 0;
  }

  // ------------------------------------------------------------------------
  // 学生端页面
  // ------------------------------------------------------------------------

  async function renderStudentView(view, seq) {
    if (view === 'student-home') return renderStudentHome(seq);
    if (view === 'student-courses') return renderStudentCourses(seq);
    if (view === 'student-schedule') return renderStudentSchedule(seq);
    if (view === 'student-grades') return renderStudentGrades(seq);
    await renderStudentHome(seq);
  }

  function timetableGridHTML(courses, options = {}) {
    const { compact = false } = options;
    const activeDays = [1, 2, 3, 4, 5, 6, 7].filter((day) => day <= 5 || courses.some((item) => item.weekday === day));
    const cells = new Map();
    courses.forEach((course) => {
      const key = `${course.weekday}-${course.start_period}`;
      if (!cells.has(key)) cells.set(key, []);
      cells.get(key).push(course);
    });
    const head = activeDays.map((day) => `<th>${WEEKDAY_LABELS[day]}</th>`).join('');
    const rows = SLOT_PERIODS.map((start) => {
      const period = `<th class="timetable-period"><strong>第${start}-${start + 1}节</strong><small>${SLOT_TIMES[start]}</small></th>`;
      const dayCells = activeDays.map((day) => {
        const items = cells.get(`${day}-${start}`) || [];
        return `<td>${items.map((course) => coursePillHTML(course)).join('')}</td>`;
      }).join('');
      return `<tr>${period}${dayCells}</tr>`;
    }).join('');
    return `<div class="timetable-wrap"><table class="timetable ${compact ? 'compact' : ''}">
      <thead><tr><th class="timetable-corner">${icon('clock')}<span>节次</span></th>${head}</tr></thead>
      <tbody>${rows}</tbody>
    </table></div>`;
  }

  function coursePillHTML(course) {
    const courseId = course.course_id ?? course.id ?? 0;
    const tone = Math.abs(Number(courseId) || 0) % 5;
    const early = Number(course.start_period) === 1;
    const detail = `${course.schedule_label || ''}`;
    return `<div class="tt-course tt-tone-${tone} ${early ? 'early' : ''}" title="${esc(course.name)} · ${esc(course.teacher_name || '')} · ${esc(detail)}">
      <strong>${esc(course.name)}</strong>
      <small>${esc(course.teacher_name || '')}${course.classroom ? ` · ${esc(course.classroom)}` : ''}</small>
      ${early ? '<span class="tt-early">早八</span>' : ''}
    </div>`;
  }

  function starsHTML(rating, className = '') {
    const value = Math.max(0, Math.min(5, Number(rating) || 0));
    const percent = (value / 5 * 100).toFixed(1);
    return `<span class="stars ${className}" role="img" aria-label="${formatScore(value)} 分，满分 5 分"><span class="stars-bg">★★★★★</span><span class="stars-fill" style="width:${percent}%">★★★★★</span></span>`;
  }

  function gradeMiniListHTML(items) {
    if (!items.length) {
      return '<div class="mini-empty">还没有已出成绩的课程，考试结束后会显示在这里。</div>';
    }
    return `<div class="grade-mini-list">${items.map((course) => {
      const passed = course.score !== null && course.score >= 60;
      return `<div class="grade-mini-row">
        <div class="grade-mini-course"><strong>${esc(course.name)}</strong><small>${esc(course.course_code)} · ${formatCredits(course.credits)} 学分</small></div>
        <span class="grade-mini-score ${passed ? 'pass' : 'fail'}">${formatScore(course.score)}</span>
        <span class="badge ${passed ? 'badge-teal' : 'badge-rose'}">${passed ? '通过' : '未通过'}</span>
      </div>`;
    }).join('')}</div>`;
  }

  function studentHomeHTML(data) {
    const { profile, stats, courses, catalog_summary: catalog } = data;
    const earlyCount = courses.filter((course) => course.start_period === 1).length;
    const dayCount = new Set(courses.map((course) => course.weekday)).size;
    const graded = courses.filter((course) => course.score !== null).sort((a, b) => b.score - a.score);
    const average = stats.average_score === null ? '—' : formatScore(stats.average_score);
    const passRate = stats.pass_rate === null ? '—' : formatPercent(stats.pass_rate);
    const timetableHTML = courses.length
      ? timetableGridHTML(courses, { compact: true })
      : `<div class="empty-state compact"><span class="empty-icon">${icon('calendar')}</span><h3>还没有选课</h3><p>先去选课中心挑几门喜欢的课程，你的课表会出现在这里。</p><a class="btn btn-primary btn-sm" href="#/student-courses">${icon('plus')}去选课</a></div>`;

    return `
      <section class="hero hero-student">
        <div class="hero-copy">
          <span class="hero-eyebrow"><i></i>学生端 · ${esc(profile.grade)} · ${esc(profile.major)}</span>
          <h1>${greeting()}，${esc(profile.name)}</h1>
          <p>${esc(profile.class_name)} · 学号 ${esc(profile.student_no)}。本学期已选 ${stats.enrolled_count} 门课程、${formatCredits(stats.enrolled_credits)} 学分，含 ${earlyCount} 个早八。</p>
          <div class="hero-actions">
            <a class="btn btn-hero-light" href="#/student-courses">${icon('plus')}去选课</a>
            <a class="btn btn-hero-ghost" href="#/student-schedule">查看我的课表 ${icon('arrow-right')}</a>
          </div>
        </div>
        <div class="hero-visual" aria-hidden="true">
          <div class="hero-card">
            <div class="hero-card-head"><span>ACADEMIC SNAPSHOT</span><span>${esc(profile.grade)}</span></div>
            <div class="hero-card-row">
              <span class="hero-card-icon">${icon('chart')}</span>
              <div><strong>${average} 分 · 加权平均</strong><small>已出成绩 ${stats.graded_count} 门 · 通过 ${stats.passed_count} 门</small></div>
            </div>
            <div class="hero-card-bar"><span style="width:${Math.max(8, Math.min(100, Number(stats.average_score) || 0))}%"></span></div>
          </div>
          <span class="hero-chip chip-a">${icon('check')} 已选 ${stats.enrolled_count} 门课程</span>
          <span class="hero-chip chip-b">${icon('clock')} ${earlyCount} 个早八</span>
        </div>
      </section>

      <section class="stats-grid" aria-label="我的学业概览">
        ${statCard('teal', 'courses', '已选课程', stats.enrolled_count, '门', `共 ${formatCredits(stats.enrolled_credits)} 学分 · ${stats.pending_count} 门待出成绩`)}
        ${statCard('amber', 'check', '已获学分', formatCredits(stats.passed_credits), '学分', `已通过 ${stats.passed_count} 门 · 已出成绩 ${stats.graded_count} 门`)}
        ${statCard('blue', 'chart', '加权平均分', average, '分', stats.graded_count ? '按已出成绩课程的学分加权计算' : '还没有已出成绩的课程')}
        ${statCard('purple', 'calendar', '当前通过率', passRate, '%', stats.graded_count ? `${stats.passed_count} 门通过 / 已出成绩 ${stats.graded_count} 门` : '暂无已出成绩数据')}
      </section>

      <div class="student-home-grid">
        <section class="panel timetable-panel">
          <div class="panel-head">
            <div><h2 class="panel-title">本周课表</h2><p class="panel-sub">${dayCount} 天有课 · ${earlyCount} 个早八 · ${stats.enrolled_count} 门课程</p></div>
            <a class="link-more" href="#/student-schedule">完整课表 ${icon('arrow-right')}</a>
          </div>
          ${timetableHTML}
        </section>
        <div class="student-side">
          <section class="panel">
            <div class="panel-head">
              <div><h2 class="panel-title">成绩速览</h2><p class="panel-sub">已出成绩的课程</p></div>
              <a class="link-more" href="#/student-grades">成绩查询 ${icon('arrow-right')}</a>
            </div>
            ${gradeMiniListHTML(graded.slice(0, 4))}
          </section>
          <section class="selection-callout">
            <span class="selection-callout-icon">${icon('courses')}</span>
            <div><strong>新学期选课进行中</strong><p>选课中心还有 ${catalog.available} 门课程可选，${catalog.full} 门已满。</p></div>
            <a class="btn btn-secondary btn-sm" href="#/student-courses">去看看</a>
          </section>
        </div>
      </div>`;
  }

  async function renderStudentHome(seq) {
    const root = $('#view-root');
    root.innerHTML = loadingState('正在整理你的学业数据…');
    let data;
    try {
      data = await api('/api/student/overview');
    } catch (error) {
      if (error.handled || seq !== state.viewSeq || state.view !== 'student-home') return;
      root.innerHTML = errorState(error.message);
      return;
    }
    if (seq !== state.viewSeq || state.view !== 'student-home') return;
    root.innerHTML = studentHomeHTML(data);
  }

  function selectionSummaryHTML(summary) {
    if (!summary) return '';
    return `
      <span class="selection-chip"><strong>${summary.total}</strong><span>门课程</span></span>
      <span class="selection-chip tone-green"><strong>${summary.available}</strong><span>门可选</span></span>
      <span class="selection-chip tone-blue"><strong>${summary.enrolled}</strong><span>门已选</span></span>
      <span class="selection-chip tone-amber"><strong>${summary.full}</strong><span>门已满</span></span>`;
  }

  function studentCourseToolbarHTML() {
    const filters = state.studentCatalog.filters;
    const options = [`<option value="">全部类别</option>`]
      .concat(COURSE_CATEGORIES.map((category) => `<option value="${esc(category)}" ${filters.category === category ? 'selected' : ''}>${esc(category)}</option>`))
      .join('');
    return `<div class="toolbar" role="search">
      <label class="search-field">
        <span class="sr-only">搜索课程</span>${icon('search')}
        <input type="search" id="student-filter-search" class="input" data-filter="q" placeholder="搜索课程名称、编号或任课教师…" value="${esc(filters.q)}" autocomplete="off">
      </label>
      <label class="toolbar-select"><span class="sr-only">课程类别</span><select class="input" data-filter="category" aria-label="课程类别">${options}</select></label>
      <button type="button" class="btn btn-ghost btn-sm" data-action="student-reset-filters">${icon('refresh')}重置</button>
    </div>`;
  }

  function studentCoursesShellHTML() {
    return `
      <div class="view-head">
        <div>
          <div class="page-kicker">COURSE SELECTION</div>
          <h1>选课中心</h1>
          <p>先看看选课同学对任课老师的真实评价，再决定选不选。系统会自动检查名额与上课时间冲突，选课结果实时同步到课表。</p>
        </div>
        <a class="btn btn-secondary" href="#/student-schedule">${icon('calendar')}我的课表</a>
      </div>
      <div id="student-selection-summary" class="selection-summary" aria-live="polite"></div>
      ${studentCourseToolbarHTML()}
      <div id="student-catalog-content" class="list-content">${loadingState('正在加载课程列表…')}</div>`;
  }

  function studentPagerHTML(data) {
    if (data.pages <= 1) return `<div class="pager-bar"><span>共 <strong>${data.total}</strong> 门课程</span></div>`;
    const numbers = pageNumbers(data.page, data.pages);
    const pageButtons = numbers.map((page) => {
      if (page === null) return '<span class="page-dots">…</span>';
      return `<button type="button" class="page-btn ${page === data.page ? 'active' : ''}" data-action="student-page" data-page="${page}" aria-label="第 ${page} 页" ${page === data.page ? 'aria-current="page"' : ''}>${page}</button>`;
    }).join('');
    return `<div class="pager-bar">
      <span>共 <strong>${data.total}</strong> 门课程 · 第 ${data.page} / ${data.pages} 页</span>
      <div class="pagination" aria-label="分页">
        <button type="button" class="page-btn" data-action="student-page" data-page="${data.page - 1}" ${data.page <= 1 ? 'disabled' : ''} aria-label="上一页">${icon('chevron-left')}</button>
        ${pageButtons}
        <button type="button" class="page-btn" data-action="student-page" data-page="${data.page + 1}" ${data.page >= data.pages ? 'disabled' : ''} aria-label="下一页">${icon('chevron-right')}</button>
      </div>
    </div>`;
  }

  function studentCourseCardHTML(course) {
    const enrolled = Boolean(course.is_enrolled);
    const full = Number(course.remaining) <= 0 && !enrolled;
    const percent = Math.min(100, Math.round(Number(course.enrolled_count) / Math.max(1, Number(course.capacity)) * 100));
    const passRate = course.pass_rate === null ? '—' : `${formatPercent(course.pass_rate)}%`;
    const ratingCount = Number(course.review_count) || 0;
    const ratingHTML = course.avg_rating === null || course.avg_rating === undefined
      ? '<span class="stars-empty">暂无评分</span>'
      : `${starsHTML(course.avg_rating)}<strong>${formatScore(course.avg_rating)}</strong>`;
    let stateHTML;
    let actionHTML;
    if (enrolled) {
      if (course.my_score === null) {
        stateHTML = `<span class="sc-state ok">${icon('check')}已选 · 待出成绩</span>`;
        actionHTML = `<button type="button" class="btn btn-secondary btn-sm" data-action="student-drop" data-id="${course.id}">退课</button>`;
      } else {
        stateHTML = `<span class="sc-state ok">${icon('check')}已出成绩 · ${formatScore(course.my_score)} 分</span>`;
        actionHTML = `<span class="sc-locked">已归档</span>`;
      }
    } else if (course.can_enroll) {
      stateHTML = `<span class="sc-state ok">${icon('check')}可报名</span>`;
      actionHTML = `<button type="button" class="btn btn-primary btn-sm" data-action="student-enroll" data-id="${course.id}">${icon('plus')}选课</button>`;
    } else {
      stateHTML = `<span class="sc-state ${course.enroll_reason === '已满' ? 'warn' : 'conflict'}">${icon('alert')}${esc(course.enroll_reason)}${course.conflict_course ? ` · 与《${esc(course.conflict_course)}》` : ''}</span>`;
      actionHTML = `<button type="button" class="btn btn-secondary btn-sm" disabled>${esc(course.enroll_reason)}</button>`;
    }
    return `<article class="sc-card ${enrolled ? 'is-enrolled' : ''} ${full ? 'is-full' : ''}">
      <div class="sc-top">
        <span class="badge ${CATEGORY_CLASS[course.category] || 'badge-neutral'}">${esc(course.category)}</span>
        <span class="sc-code">${esc(course.course_code)}</span>
      </div>
      <h3 class="sc-title">${esc(course.name)}</h3>
      <p class="sc-desc">${esc(course.description || '暂无课程简介。')}</p>
      <div class="sc-review-box">
        <div class="sc-review-line">
          <span class="sc-review-label">${icon('chart')}教师评价</span>
          ${ratingHTML}
          <span class="sc-review-count">${ratingCount} 条</span>
          <button type="button" class="sc-review-link" data-action="student-reviews" data-id="${course.id}">查看 / 写评价 ${icon('arrow-right')}</button>
        </div>
        ${course.review_preview ? `<p class="sc-review-preview">“${esc(course.review_preview)}”</p>` : ''}
      </div>
      <div class="sc-teacher">
        <span class="avatar tone-${hashTone(course.teacher_name)}">${esc(String(course.teacher_name || '?').slice(0, 1))}</span>
        <span><strong>${esc(course.teacher_name)}</strong><small>${esc(course.teacher_title || '任课教师')}</small></span>
      </div>
      <div class="sc-schedule-line">${icon('calendar')}<span>${esc(course.schedule_label)}</span></div>
      <div class="sc-stats">
        <div><strong>${formatCredits(course.credits)}</strong><small>学分</small></div>
        <div><strong>${course.enrolled_count}<em>/${course.capacity}</em></strong><small>已选人数</small></div>
        <div><strong>${passRate}</strong><small>课程通过率</small></div>
      </div>
      <div class="sc-progress" aria-hidden="true"><span style="width:${percent}%"></span></div>
      <div class="sc-foot">
        ${stateHTML}
        <div class="sc-action">${actionHTML}</div>
      </div>
    </article>`;
  }

  function studentEmptyCatalogHTML() {
    const hasFilters = Boolean(state.studentCatalog.filters.q || state.studentCatalog.filters.category);
    return `<div class="table-card"><div class="empty-state"><span class="empty-icon">${icon('search')}</span><h3>没有找到匹配的课程</h3><p>换一个关键词或课程类别再试试看。</p><button type="button" class="btn btn-secondary btn-sm" data-action="student-reset-filters">${icon('refresh')}清除筛选</button></div></div>`;
  }

  async function loadStudentCatalog() {
    const catalog = state.studentCatalog;
    const container = $('#student-catalog-content');
    if (!container) return;
    const sequence = ++state.catalogSeq;
    if (!container.dataset.loaded) container.innerHTML = loadingState('正在加载课程列表…');
    else container.classList.add('is-loading');
    const params = new URLSearchParams();
    if (catalog.filters.q) params.set('q', catalog.filters.q);
    if (catalog.filters.category) params.set('category', catalog.filters.category);
    params.set('page', String(catalog.page));
    let data;
    try {
      data = await api(`/api/student/courses?${params.toString()}`);
    } catch (error) {
      if (error.handled || sequence !== state.catalogSeq || state.view !== 'student-courses') return;
      container.classList.remove('is-loading');
      container.innerHTML = errorState(error.message);
      return;
    }
    if (sequence !== state.catalogSeq || state.view !== 'student-courses') return;
    catalog.items = data.items;
    catalog.total = data.total;
    catalog.page = data.page;
    catalog.pages = data.pages;
    catalog.summary = data.summary;
    container.classList.remove('is-loading');
    container.dataset.loaded = '1';
    const summary = $('#student-selection-summary');
    if (summary) summary.innerHTML = selectionSummaryHTML(data.summary);
    container.innerHTML = data.items.length
      ? `<div class="student-course-grid">${data.items.map((course) => studentCourseCardHTML(course)).join('')}</div>${studentPagerHTML(data)}`
      : studentEmptyCatalogHTML();
  }

  async function renderStudentCourses(seq) {
    $('#view-root').innerHTML = studentCoursesShellHTML();
    await loadStudentCatalog();
  }

  function studentScheduleSummaryHTML(courses) {
    const credits = courses.reduce((sum, course) => sum + Number(course.credits), 0);
    const early = courses.filter((course) => course.start_period === 1).length;
    const days = new Set(courses.map((course) => course.weekday)).size;
    return `
      <span class="selection-chip"><strong>${courses.length}</strong><span>门已选课程</span></span>
      <span class="selection-chip tone-green"><strong>${formatCredits(credits)}</strong><span>总学分</span></span>
      <span class="selection-chip tone-amber"><strong>${early}</strong><span>个早八</span></span>
      <span class="selection-chip tone-blue"><strong>${days}</strong><span>天有课</span></span>`;
  }

  function earlyNoteHTML(courses) {
    const early = courses.filter((course) => course.start_period === 1).sort((a, b) => a.weekday - b.weekday);
    if (!early.length) {
      return `<div class="early-note calm">${icon('check')}<div><strong>这学期没有早八</strong><span>课表节奏很舒服，但也不要睡过头哦。</span></div></div>`;
    }
    return `<div class="early-note">${icon('clock')}<div><strong>早八提醒</strong><span>${early.map((course) => `${WEEKDAY_LABELS[course.weekday]}《${esc(course.name)}》`).join('、')}。记得提前定好闹钟。</span></div></div>`;
  }

  async function renderStudentSchedule(seq) {
    const root = $('#view-root');
    root.innerHTML = loadingState('正在整理你的课表…');
    let data;
    try {
      data = await api('/api/student/schedule');
    } catch (error) {
      if (error.handled || seq !== state.viewSeq || state.view !== 'student-schedule') return;
      root.innerHTML = errorState(error.message);
      return;
    }
    if (seq !== state.viewSeq || state.view !== 'student-schedule') return;
    const courses = data.courses;
    const content = courses.length
      ? `${timetableGridHTML(courses)}${earlyNoteHTML(courses)}`
      : `<div class="table-card"><div class="empty-state"><span class="empty-icon">${icon('calendar')}</span><h3>还没有选课</h3><p>先去选课中心挑几门喜欢的课程，你的课表会出现在这里。</p><a class="btn btn-primary btn-sm" href="#/student-courses">${icon('plus')}去选课</a></div></div>`;
    root.innerHTML = `
      <div class="view-head">
        <div><div class="page-kicker">MY TIMETABLE</div><h1>我的课表</h1><p>2026 秋季学期 · 每周课程安排一目了然，早八课程会特别标出。</p></div>
        <a class="btn btn-secondary" href="#/student-courses">${icon('plus')}去选课</a>
      </div>
      <div class="selection-summary">${studentScheduleSummaryHTML(courses)}</div>
      ${courses.length ? `<section class="panel timetable-panel">${content}</section>` : content}`;
  }

  function gradeRateCellHTML(rate) {
    if (rate === null || rate === undefined) return '<span class="cell-sub">暂无数据</span>';
    return `<div class="rate-cell"><strong>${formatPercent(rate)}%</strong><div class="rate-bar"><span style="width:${Math.max(0, Math.min(100, Number(rate)))}%"></span></div></div>`;
  }

  function studentGradesHTML(data) {
    const stats = data.summary;
    const items = data.items;
    const average = stats.average_score === null ? '—' : formatScore(stats.average_score);
    const passRate = stats.pass_rate === null ? '—' : formatPercent(stats.pass_rate);
    const rows = items.map((item) => {
      const status = item.grade_status;
      const badge = status === 'pass'
        ? '<span class="badge badge-teal">通过</span>'
        : status === 'fail'
          ? '<span class="badge badge-rose">未通过</span>'
          : '<span class="badge badge-neutral">待出成绩</span>';
      return `<tr>
        <td><div class="course-cell"><strong>${esc(item.name)}</strong><small>${esc(item.course_code)}</small></div></td>
        <td><span class="badge ${CATEGORY_CLASS[item.category] || 'badge-neutral'}">${esc(item.category)}</span></td>
        <td><span class="credit-main">${formatCredits(item.credits)}</span><span class="credit-sub">学分</span></td>
        <td><div class="course-teacher-cell"><strong>${esc(item.teacher_name)}</strong><small>${esc(item.teacher_title)}</small></div></td>
        <td><span class="grade-number ${status}">${formatScore(item.score)}</span></td>
        <td>${badge}</td>
        <td>${gradeRateCellHTML(item.pass_rate)}</td>
      </tr>`;
    }).join('');
    const table = items.length
      ? `<div class="table-scroll"><table class="data-table grades-table">
          <thead><tr><th>课程</th><th>类别</th><th>学分</th><th>任课教师</th><th>成绩</th><th>状态</th><th>课程通过率</th></tr></thead>
          <tbody>${rows}</tbody>
        </table></div>`
      : `<div class="empty-state compact"><span class="empty-icon">${icon('chart')}</span><h3>还没有已选课程</h3><p>先去选课中心选课，成绩公布后会显示在这里。</p><a class="btn btn-primary btn-sm" href="#/student-courses">${icon('plus')}去选课</a></div>`;
    return `
      <div class="view-head">
        <div><div class="page-kicker">ACADEMIC RECORD</div><h1>成绩查询</h1><p>查看每一门课的成绩、通过情况与课程通过率，了解自己的学习进度。</p></div>
        <a class="btn btn-secondary" href="#/student-schedule">${icon('calendar')}我的课表</a>
      </div>
      <section class="stats-grid" aria-label="学业成绩概览">
        ${statCard('teal', 'check', '已获学分', formatCredits(stats.passed_credits), '学分', `共已出成绩 ${stats.graded_count} 门，其中通过 ${stats.passed_count} 门`)}
        ${statCard('amber', 'chart', '加权平均分', average, '分', stats.graded_count ? '按已出成绩课程的学分加权计算' : '还没有已出成绩的课程')}
        ${statCard('blue', 'check', '当前通过率', passRate, '%', stats.graded_count ? `${stats.passed_count} 门通过 / 已出成绩 ${stats.graded_count} 门` : '暂无已出成绩数据')}
        ${statCard('purple', 'courses', '已选课程', stats.enrolled_count, '门', `共 ${formatCredits(stats.enrolled_credits)} 学分 · ${stats.pending_count} 门待出成绩`)}
      </section>
      <section class="panel grades-panel">
        <div class="panel-head">
          <div><h2 class="panel-title">成绩单</h2><p class="panel-sub">成绩 ≥ 60 分为通过；课程通过率按已出成绩的同学统计</p></div>
          <span class="panel-pill">2026 秋季学期</span>
        </div>
        ${table}
      </section>`;
  }

  async function renderStudentGrades(seq) {
    const root = $('#view-root');
    root.innerHTML = loadingState('正在加载成绩单…');
    let data;
    try {
      data = await api('/api/student/grades');
    } catch (error) {
      if (error.handled || seq !== state.viewSeq || state.view !== 'student-grades') return;
      root.innerHTML = errorState(error.message);
      return;
    }
    if (seq !== state.viewSeq || state.view !== 'student-grades') return;
    root.innerHTML = studentGradesHTML(data);
  }

  // ------------------------------------------------------------------------
  // 课程评价 / 教师评价
  // ------------------------------------------------------------------------

  function ratingChoicesHTML(currentRating) {
    return [5, 4, 3, 2, 1].map((value) => (
      `<label class="rating-choice"><input type="radio" name="review_rating" value="${value}" ${Number(currentRating) === value ? 'checked' : ''}><span>★ ${value} 分</span></label>`
    )).join('');
  }

  function reviewsDrawerHTML(data) {
    const { course, summary, reviews, can_review: canReview, my_review: myReview } = data;
    const average = summary.avg_rating;
    const teacherLine = `<div class="review-teacher-line">${icon('teachers')}<span>任课教师：<strong>${esc(course.teacher_name)}</strong> ${esc(course.teacher_title)} · ${esc(course.schedule_label)}</span></div>`;
    const summaryHTML = `<div class="review-summary-card ${average === null ? 'is-empty' : ''}">
      <div class="review-score"><strong>${average === null ? '—' : formatScore(average)}</strong><small>平均评分</small></div>
      <div class="review-summary-main">
        ${starsHTML(average || 0, 'lg')}
        <p>${average === null ? '还没有人选课同学留下评价' : `来自 ${summary.count} 条选课同学的评价`}</p>
        ${teacherLine}
      </div>
    </div>`;

    const cards = reviews.map((review) => `<article class="review-card ${review.is_mine ? 'is-mine' : ''}">
        <div class="review-card-head">
          <span class="avatar tone-${hashTone(review.author_name)}">${esc(review.author_name.slice(0, 1))}</span>
          <div class="review-author"><strong>${esc(review.author_name)}${review.is_mine ? '<span class="badge badge-teal">我的评价</span>' : ''}</strong><small>${esc(review.grade)} · ${esc(review.major)}</small></div>
          <div class="review-rating">${starsHTML(review.rating)}<span>${review.rating}.0</span></div>
        </div>
        <p class="review-content">${esc(review.content)}</p>
        <div class="review-meta"><span>${formatDateTime(review.updated_at)}</span>${review.is_mine ? '<span>可修改或删除</span>' : ''}</div>
      </article>`).join('');

    const currentRating = myReview?.rating || 5;
    const reviewForm = canReview
      ? `<form id="review-form" class="review-form" data-course-id="${course.id}">
          <div class="review-form-head">
            <div><strong>${myReview ? '修改我的评价' : '写下你的评价'}</strong><small>${myReview ? '更新后会重新计入这门课的平均评分' : '你的评价会帮助其他同学了解这位老师'}</small></div>
            ${myReview ? `<button type="button" class="btn btn-ghost btn-sm review-delete-btn" data-action="review-delete" data-course-id="${course.id}">${icon('trash')}删除评价</button>` : ''}
          </div>
          <div class="form-alert" role="alert" hidden></div>
          <div class="review-field">
            <span class="field-label">评分 <em>*</em></span>
            <div class="rating-picker" role="radiogroup" aria-label="评分">${ratingChoicesHTML(currentRating)}</div>
          </div>
          <label class="field" for="review-content">
            <span class="field-label">评价内容 <em>*</em></span>
            <textarea id="review-content" name="content" class="input" rows="3" maxlength="300" required placeholder="说说老师的教学风格、课堂收获或建议吧…">${esc(myReview?.content || '')}</textarea>
            <span class="field-hint">2–300 字。发布后，选课中心这门课的卡片上也会更新评分和最新评价。</span>
          </label>
          <div class="review-form-actions">
            <button type="submit" class="btn btn-primary">${icon('check')}${myReview ? '更新评价' : '发布评价'}</button>
          </div>
        </form>`
      : `<div class="review-form-locked">${icon('lock')}<div><strong>选课的同学才能写评价</strong><p>你还没有选这门课，可以先看看大家的评价，选上后再来分享你的感受。</p></div></div>`;

    return `${summaryHTML}
      ${reviewForm}
      <div class="review-list-head"><strong>同学怎么说</strong><span>${reviews.length} 条评价</span></div>
      ${cards ? `<div class="review-list">${cards}</div>` : `<div class="review-empty">${icon('edit')}<span>还没有评价，来写下第一条吧。</span></div>`}`;
  }

  async function loadReviewsDrawer(courseId, sequence = state.reviewDrawer?.seq) {
    const drawer = $('#drawer-root');
    const body = $('#drawer-body');
    if (!drawer || !body || !state.reviewDrawer || state.reviewDrawer.courseId !== Number(courseId)) return;
    let data;
    try {
      data = await api(`/api/student/courses/${courseId}/reviews`);
    } catch (error) {
      if (error.handled || !state.reviewDrawer || sequence !== state.reviewDrawer.seq) return;
      body.innerHTML = errorState(error.message);
      return;
    }
    if (!state.reviewDrawer || sequence !== state.reviewDrawer.seq || drawer.hidden) return;
    $('#drawer-title').textContent = `${data.course.name} · 课程评价`;
    $('#drawer-eyebrow').textContent = `教师评价 · ${data.course.teacher_name} ${data.course.teacher_title}`;
    body.innerHTML = reviewsDrawerHTML(data);
  }

  async function openReviewsDrawer(courseId) {
    const drawer = $('#drawer-root');
    const body = $('#drawer-body');
    if (!drawer || !body) return;
    state.rosterDrawer = null;
    state.reviewDrawer = { courseId: Number(courseId), seq: (state.reviewDrawer?.seq || 0) + 1 };
    const sequence = state.reviewDrawer.seq;
    $('#drawer-title').textContent = '课程评价';
    $('#drawer-eyebrow').textContent = '教师评价 · 选课同学的真实声音';
    body.innerHTML = loadingState('正在加载课程评价…');
    body.scrollTop = 0;
    showOverlay(drawer);
    await loadReviewsDrawer(Number(courseId), sequence);
  }

  async function submitReviewForm(form) {
    if (state.actionBusy) return;
    const courseId = Number(form.dataset.courseId);
    const checked = form.querySelector('input[name="review_rating"]:checked');
    const contentField = form.elements.content;
    const content = contentField.value.trim();
    const alert = form.querySelector('.form-alert');
    if (alert) alert.hidden = true;
    if (!checked) {
      if (alert) { alert.textContent = '请选择 1–5 星评分'; alert.hidden = false; }
      return;
    }
    if (content.length < 2 || content.length > 300) {
      contentField.classList.add('input-invalid');
      contentField.focus();
      if (alert) { alert.textContent = '评价内容需要 2–300 个字，请再修改一下'; alert.hidden = false; }
      return;
    }
    const button = form.querySelector('button[type="submit"]');
    const original = button ? button.innerHTML : '';
    state.actionBusy = true;
    if (button) {
      button.disabled = true;
      button.innerHTML = '<span class="spinner" style="border-color:rgba(255,255,255,.35); border-top-color:#fff"></span><span>正在发布…</span>';
    }
    try {
      const response = await api(`/api/student/courses/${courseId}/reviews`, {
        method: 'POST',
        body: { rating: Number(checked.value), content },
      });
      showToast(response.message || '评价已发布', 'success');
      await loadReviewsDrawer(courseId);
      await loadStudentCatalog();
    } catch (error) {
      if (!error.handled) {
        if (alert) { alert.textContent = error.message || '评价发布失败，请稍后再试'; alert.hidden = false; }
        else showToast(error.message || '评价发布失败，请稍后再试', 'error');
        if (button) { button.disabled = false; button.innerHTML = original; }
      }
    } finally {
      state.actionBusy = false;
    }
  }

  async function deleteMyReview(courseId) {
    if (state.actionBusy) return;
    const confirmed = await askConfirm({
      title: '删除我的评价？',
      message: '删除后，这条评分和文字会从课程评价区移除，平均评分也会重新计算。',
      confirmLabel: '确认删除',
    });
    if (!confirmed) return;
    state.actionBusy = true;
    try {
      const response = await api(`/api/student/courses/${courseId}/reviews/mine`, { method: 'DELETE' });
      showToast(response.message || '评价已删除', 'success');
      await loadReviewsDrawer(courseId);
      await loadStudentCatalog();
    } catch (error) {
      if (!error.handled) showToast(error.message || '删除评价失败，请稍后再试', 'error');
    } finally {
      state.actionBusy = false;
    }
  }

  // ------------------------------------------------------------------------
  // 教师端页面
  // ------------------------------------------------------------------------

  async function renderTeacherView(view, seq) {
    if (view === 'teacher-home') return renderTeacherHome(seq);
    if (view === 'teacher-courses') return renderTeacherCourses(seq);
    if (view === 'teacher-grades') return renderTeacherGrades(seq);
    await renderTeacherHome(seq);
  }

  function teacherCourseCardsHTML(courses) {
    return courses.map((course) => {
      const average = course.avg_score === null ? '—' : formatScore(course.avg_score);
      const passRate = course.pass_rate === null ? '—' : formatPercent(course.pass_rate);
      return `<article class="tc-card">
        <div class="sc-top">
          <span class="badge ${CATEGORY_CLASS[course.category] || 'badge-neutral'}">${esc(course.category)}</span>
          <span class="sc-code">${esc(course.course_code)}</span>
        </div>
        <h3 class="sc-title">${esc(course.name)}</h3>
        <p class="tc-desc">${esc(course.description || '暂无课程简介。')}</p>
        <div class="sc-schedule-line">${icon('calendar')}<span>${esc(course.schedule_label)}</span></div>
        <div class="tc-metrics">
          <div><strong>${course.enrolled_count}<em>/${course.capacity}</em></strong><small>选课人数</small></div>
          <div><strong>${course.graded_count}<em>/${course.enrolled_count}</em></strong><small>已出成绩</small></div>
          <div><strong>${average}</strong><small>平均分</small></div>
          <div><strong>${passRate}<em>${course.pass_rate === null ? '' : '%'}</em></strong><small>通过率</small></div>
        </div>
        <div class="tc-foot">
          <button type="button" class="btn btn-secondary btn-sm" data-action="teacher-roster" data-id="${course.id}">${icon('students')}学生名单</button>
          <button type="button" class="btn btn-primary btn-sm" data-action="teacher-grade-course" data-id="${course.id}">${icon('edit')}录入成绩</button>
        </div>
      </article>`;
    }).join('');
  }

  function teacherHomeHTML(data) {
    const { profile, stats, courses } = data;
    const passRate = stats.pass_rate === null ? '—' : formatPercent(stats.pass_rate);
    const average = stats.average_score === null ? '—' : formatScore(stats.average_score);
    const pendingText = stats.pending_count > 0 ? `${stats.pending_count} 份成绩待录入` : '成绩已全部录入';
    return `
      <section class="hero hero-teacher">
        <div class="hero-copy">
          <span class="hero-eyebrow"><i></i>教师端 · ${esc(profile.department)} · ${esc(profile.title)}</span>
          <h1>${greeting()}，${esc(profile.name)}老师</h1>
          <p>本学期主讲 ${stats.course_count} 门课程，覆盖 ${stats.student_count} 名学生、${stats.total_enrolled} 人次选课。学生名单和成绩录入都在这里。</p>
          <div class="hero-actions">
            <a class="btn btn-hero-light" href="#/teacher-grades">${icon('edit')}${stats.pending_count > 0 ? '去录入成绩' : '查看成绩'}</a>
            <a class="btn btn-hero-ghost" href="#/teacher-courses">我的课程 ${icon('arrow-right')}</a>
          </div>
        </div>
        <div class="hero-visual" aria-hidden="true">
          <div class="hero-card">
            <div class="hero-card-head"><span>TEACHING SNAPSHOT</span><span>${esc(profile.title)}</span></div>
            <div class="hero-card-row">
              <span class="hero-card-icon">${icon('teachers')}</span>
              <div><strong>${stats.course_count} 门主讲课程</strong><small>${stats.student_count} 名学生 · ${stats.total_enrolled} 人次选课</small></div>
            </div>
            <div class="hero-card-bar"><span style="width:${Math.max(8, Math.min(100, Number(stats.pass_rate) || 0))}%"></span></div>
          </div>
          <span class="hero-chip chip-a">${icon('edit')} ${pendingText}</span>
          <span class="hero-chip chip-b">${icon('chart')} 通过率 ${passRate}%</span>
        </div>
      </section>

      <section class="stats-grid" aria-label="教学概览">
        ${statCard('teal', 'courses', '主讲课程', stats.course_count, '门', `开课院系：${esc(profile.department)}`)}
        ${statCard('amber', 'students', '授课学生', stats.student_count, '人', `覆盖 ${stats.total_enrolled} 人次选课 · 来自我的课程`)}
        ${statCard('blue', 'edit', '已录成绩', stats.graded_count, '条', stats.pending_count > 0 ? `还有 ${stats.pending_count} 份成绩待录入` : '所有选课成绩都已录入')}
        ${statCard('purple', 'chart', '课程通过率', passRate, '%', stats.graded_count ? `已出成绩课程平均分 ${average} 分` : '暂无已出成绩数据')}
      </section>

      <section class="panel teacher-courses-panel">
        <div class="panel-head">
          <div><h2 class="panel-title">我的主讲课程</h2><p class="panel-sub">选课人数、成绩录入进度与通过率</p></div>
          <a class="link-more" href="#/teacher-courses">全部课程 ${icon('arrow-right')}</a>
        </div>
        ${courses.length
          ? `<div class="teacher-course-grid">${teacherCourseCardsHTML(courses)}</div>`
          : `<div class="empty-state compact"><span class="empty-icon">${icon('courses')}</span><h3>暂时没有主讲课程</h3><p>管理员排好课后，课程会出现在这里。</p></div>`}
      </section>`;
  }

  async function renderTeacherHome(seq) {
    const root = $('#view-root');
    root.innerHTML = loadingState('正在整理教学数据…');
    let data;
    try {
      data = await api('/api/teacher/overview');
    } catch (error) {
      if (error.handled || seq !== state.viewSeq || state.view !== 'teacher-home') return;
      root.innerHTML = errorState(error.message);
      return;
    }
    if (seq !== state.viewSeq || state.view !== 'teacher-home') return;
    state.teacherWorkspace.courses = data.courses;
    root.innerHTML = teacherHomeHTML(data);
  }

  async function renderTeacherCourses(seq) {
    const root = $('#view-root');
    root.innerHTML = loadingState('正在加载我的课程…');
    let data;
    try {
      data = await api('/api/teacher/courses');
    } catch (error) {
      if (error.handled || seq !== state.viewSeq || state.view !== 'teacher-courses') return;
      root.innerHTML = errorState(error.message);
      return;
    }
    if (seq !== state.viewSeq || state.view !== 'teacher-courses') return;
    state.teacherWorkspace.courses = data.items;
    const head = `<div class="view-head">
        <div><div class="page-kicker">MY COURSES</div><h1>我的课程</h1><p>查看主讲课程的上课安排、选课人数和成绩录入进度。</p></div>
        <a class="btn btn-secondary" href="#/teacher-grades">${icon('edit')}成绩录入</a>
      </div>`;
    root.innerHTML = head + (data.items.length
      ? `<div class="teacher-course-grid">${teacherCourseCardsHTML(data.items)}</div>`
      : `<div class="table-card"><div class="empty-state"><span class="empty-icon">${icon('courses')}</span><h3>暂时没有主讲课程</h3><p>管理员排好课后，课程会出现在这里。</p></div></div>`);
  }

  function teacherGradesShellHTML(courses, selectedId) {
    const options = courses.map((course) => (
      `<option value="${course.id}" ${course.id === selectedId ? 'selected' : ''}>${esc(course.name)} · ${esc(course.course_code)}（${course.enrolled_count} 人）</option>`
    )).join('');
    return `<div class="view-head">
        <div><div class="page-kicker">GRADE BOOK</div><h1>成绩录入</h1><p>为所授课程的学生录入或修改成绩。成绩留空表示尚未出成绩，保存后会立即同步到学生端。</p></div>
        <a class="btn btn-secondary" href="#/teacher-courses">${icon('courses')}我的课程</a>
      </div>
      <div class="grading-bar">
        <div class="grading-pick">
          <span class="grading-pick-icon">${icon('courses')}</span>
          <div><label for="teacher-course-select">选择课程</label><select id="teacher-course-select" class="input">${options}</select></div>
        </div>
        <div class="grading-bar-note">${icon('info')}<span>及格线 60 分；成绩提交后，课程通过率与学生的成绩查询会同步更新。</span></div>
      </div>
      <div id="teacher-grading-content">${loadingState('正在加载学生名单…')}</div>`;
  }

  function teacherRosterFormHTML(course, students) {
    if (!students.length) {
      return `<div class="table-card"><div class="empty-state"><span class="empty-icon">${icon('students')}</span><h3>还没有学生选这门课</h3><p>选课人数为 0，暂时没有可以录入成绩的学生名单。</p></div></div>`;
    }
    const graded = students.filter((student) => student.score !== null);
    const passed = graded.filter((student) => student.score >= 60);
    const average = graded.length ? graded.reduce((sum, student) => sum + Number(student.score), 0) / graded.length : null;
    const passRate = graded.length ? passed.length / graded.length * 100 : null;
    const rows = students.map((student) => `<tr>
        <td><div class="person-cell"><span class="avatar tone-${hashTone(student.name)}">${esc(student.name.slice(0, 1))}</span><div><strong>${esc(student.name)}</strong><small>${esc(student.gender)}</small></div></div></td>
        <td><span class="mono">${esc(student.student_no)}</span></td>
        <td><div class="grade-class"><strong>${esc(student.class_name)}</strong><span class="cell-sub">${esc(student.major)}</span></div></td>
        <td><div class="grade-input-wrap"><input type="number" class="input grade-input" min="0" max="100" step="0.1" inputmode="decimal" data-grade-student="${student.student_id}" value="${student.score === null ? '' : student.score}" placeholder="未出成绩" aria-label="${esc(student.name)}的成绩"></div></td>
      </tr>`).join('');
    return `<div class="table-card grading-card">
      <div class="grading-topbar">
        <div class="grading-course-title"><strong>${esc(course.name)}</strong><small>${esc(course.schedule_label)} · ${students.length} 名选课学生</small></div>
        <div class="grading-top-actions">
          <span class="panel-pill">已出成绩 ${graded.length} / ${students.length}</span>
          <span class="panel-pill amber">平均分 ${average === null ? '—' : formatScore(average)}</span>
          <button type="button" class="btn btn-primary btn-sm" data-action="teacher-save-grades">${icon('check')}保存成绩</button>
        </div>
      </div>
      <div class="table-scroll"><table class="data-table grading-table">
        <thead><tr><th>学生</th><th>学号</th><th>班级 / 专业</th><th>成绩（0–100）</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
      <div class="grading-foot">${icon('info')}<span>共 ${students.length} 条选课记录 · 留空即“待出成绩” · 当前通过率 ${passRate === null ? '—' : `${formatPercent(passRate)}%`}</span><span class="grading-foot-hint">修改后别忘了点「保存成绩」</span></div>
    </div>`;
  }

  async function loadTeacherRoster(courseId) {
    const container = $('#teacher-grading-content');
    if (!container) return;
    const sequence = ++state.teacherRosterSeq;
    container.innerHTML = loadingState('正在加载学生名单…');
    let data;
    try {
      data = await api(`/api/teacher/courses/${courseId}/students`);
    } catch (error) {
      if (error.handled || sequence !== state.teacherRosterSeq || state.view !== 'teacher-grades') return;
      container.innerHTML = errorState(error.message);
      return;
    }
    if (sequence !== state.teacherRosterSeq || state.view !== 'teacher-grades' || !$('#teacher-grading-content')) return;
    state.teacherWorkspace.selectedCourseId = Number(courseId);
    state.teacherWorkspace.course = data.course;
    state.teacherWorkspace.students = data.students;
    const select = $('#teacher-course-select');
    if (select) select.value = String(courseId);
    container.innerHTML = teacherRosterFormHTML(data.course, data.students);
  }

  async function renderTeacherGrades(seq) {
    const root = $('#view-root');
    root.innerHTML = loadingState('正在加载我的课程…');
    let data;
    try {
      data = await api('/api/teacher/courses');
    } catch (error) {
      if (error.handled || seq !== state.viewSeq || state.view !== 'teacher-grades') return;
      root.innerHTML = errorState(error.message);
      return;
    }
    if (seq !== state.viewSeq || state.view !== 'teacher-grades') return;
    const courses = data.items;
    state.teacherWorkspace.courses = courses;
    if (!courses.length) {
      root.innerHTML = `<div class="view-head"><div><div class="page-kicker">GRADE BOOK</div><h1>成绩录入</h1><p>为所授课程的学生录入或修改成绩。</p></div></div><div class="table-card"><div class="empty-state"><span class="empty-icon">${icon('edit')}</span><h3>暂时没有主讲课程</h3><p>管理员排好课后，才能录入学生成绩。</p></div></div>`;
      return;
    }
    const preferred = Number(state.teacherWorkspace.selectedCourseId);
    const selected = courses.some((course) => course.id === preferred) ? preferred : courses[0].id;
    state.teacherWorkspace.selectedCourseId = selected;
    root.innerHTML = teacherGradesShellHTML(courses, selected);
    await loadTeacherRoster(selected);
  }

  function rosterDrawerHTML(data) {
    const { course, students } = data;
    const graded = students.filter((student) => student.score !== null);
    const passed = graded.filter((student) => student.score >= 60);
    const average = graded.length ? graded.reduce((sum, student) => sum + Number(student.score), 0) / graded.length : null;
    const rows = students.map((student) => {
      const status = student.score === null ? 'pending' : student.score >= 60 ? 'pass' : 'fail';
      const scoreText = student.score === null ? '待录入' : `${formatScore(student.score)} 分`;
      return `<div class="roster-row">
        <span class="avatar tone-${hashTone(student.name)}">${esc(student.name.slice(0, 1))}</span>
        <div class="roster-info"><strong>${esc(student.name)}</strong><small>${esc(student.student_no)} · ${esc(student.class_name)}</small></div>
        <span class="roster-score ${status}">${scoreText}</span>
      </div>`;
    }).join('');
    return `<div class="roster-summary">
        <span class="roster-pill">${icon('calendar')}${esc(course.schedule_label)}</span>
        <span class="roster-pill">${icon('students')}${students.length} 名学生</span>
        <span class="roster-pill">已出成绩 ${graded.length} 人</span>
        <span class="roster-pill">平均分 ${average === null ? '—' : formatScore(average)}</span>
        <span class="roster-pill">通过率 ${graded.length ? `${formatPercent(passed.length / graded.length * 100)}%` : '—'}</span>
      </div>
      ${students.length ? `<div class="roster-list">${rows}</div>` : `<div class="table-card"><div class="empty-state compact"><span class="empty-icon">${icon('students')}</span><h3>还没有学生选课</h3><p>暂时没有可显示的学生名单。</p></div></div>`}
      <div class="drawer-cta">
        <button type="button" class="btn btn-primary btn-block" data-action="teacher-grade-from-roster" data-id="${course.id}">${icon('edit')}去录入这门课的成绩</button>
      </div>`;
  }

  async function openRosterDrawer(courseId) {
    const drawer = $('#drawer-root');
    const body = $('#drawer-body');
    if (!drawer || !body) return;
    state.reviewDrawer = null;
    state.rosterDrawer = { courseId: Number(courseId), seq: (state.rosterDrawer?.seq || 0) + 1 };
    const sequence = state.rosterDrawer.seq;
    $('#drawer-title').textContent = '学生名单';
    $('#drawer-eyebrow').textContent = '课程名单 · 只读';
    body.innerHTML = loadingState('正在加载学生名单…');
    body.scrollTop = 0;
    showOverlay(drawer);
    try {
      const data = await api(`/api/teacher/courses/${courseId}/students`);
      if (!state.rosterDrawer || sequence !== state.rosterDrawer.seq || drawer.hidden) return;
      body.innerHTML = rosterDrawerHTML(data);
    } catch (error) {
      if (error.handled || !state.rosterDrawer || sequence !== state.rosterDrawer.seq) return;
      body.innerHTML = errorState(error.message);
    }
  }

  async function saveTeacherGrades() {
    if (state.actionBusy) return;
    const courseId = Number(state.teacherWorkspace.selectedCourseId);
    const inputs = $$('#teacher-grading-content input[data-grade-student]');
    if (!inputs.length) {
      showToast('当前没有可以保存的成绩，请先确认学生名单。', 'error');
      return;
    }
    const grades = [];
    let invalid = null;
    inputs.forEach((input) => {
      const raw = input.value.trim();
      if (raw === '') {
        input.classList.remove('input-invalid');
        grades.push({ student_id: Number(input.dataset.gradeStudent), score: null });
        return;
      }
      const value = Number(raw);
      if (!Number.isFinite(value) || value < 0 || value > 100) {
        input.classList.add('input-invalid');
        if (!invalid) invalid = input;
        return;
      }
      input.classList.remove('input-invalid');
      grades.push({ student_id: Number(input.dataset.gradeStudent), score: value });
    });
    if (invalid) {
      invalid.focus();
      showToast('成绩需为 0–100 的数字，或留空表示未出成绩。', 'error');
      return;
    }
    state.actionBusy = true;
    const button = $('#teacher-grading-content [data-action="teacher-save-grades"]');
    const original = button ? button.innerHTML : '';
    if (button) {
      button.disabled = true;
      button.innerHTML = '<span class="spinner" style="border-color:rgba(255,255,255,.35); border-top-color:#fff"></span><span>正在保存…</span>';
    }
    try {
      const response = await api(`/api/teacher/courses/${courseId}/grades`, {
        method: 'PUT',
        body: { grades },
      });
      showToast(response.message || '成绩已保存', 'success');
      await loadTeacherRoster(courseId);
    } catch (error) {
      if (!error.handled) showToast(error.message || '保存成绩失败，请重试', 'error');
      if (button) {
        button.disabled = false;
        button.innerHTML = original;
      }
    } finally {
      state.actionBusy = false;
    }
  }

  // ------------------------------------------------------------------------
  // 数据总览
  // ------------------------------------------------------------------------

  function loadingState(text = '正在加载数据…') {
    return `<div class="loading-state"><span class="spinner"></span><span>${esc(text)}</span></div>`;
  }

  function errorState(message) {
    return `<div class="table-card"><div class="empty-state"><span class="empty-icon error">${icon('alert')}</span><h3>数据加载失败</h3><p>${esc(message || '请稍后再试')}</p><button type="button" class="btn btn-secondary btn-sm" data-action="reload-view">${icon('refresh')}重新加载</button></div></div>`;
  }

  function statCard(tone, iconName, label, value, unit, note) {
    return `
      <article class="stat-card stat-${tone}">
        <div class="stat-top">
          <span class="stat-label">${label}</span>
          <span class="stat-icon">${icon(iconName)}</span>
        </div>
        <div class="stat-value"><strong>${value}</strong><em>${unit}</em></div>
        <p class="stat-note">${note}</p>
      </article>`;
  }

  async function renderDashboard(seq) {
    const root = $('#view-root');
    root.innerHTML = loadingState('正在整理教务数据…');
    let data;
    try {
      data = await api('/api/stats');
    } catch (error) {
      if (error.handled || seq !== state.viewSeq || state.view !== 'dashboard') return;
      root.innerHTML = errorState(error.message);
      return;
    }
    if (seq !== state.viewSeq || state.view !== 'dashboard') return;
    root.innerHTML = dashboardHTML(data);
  }

  function dashboardHTML(data) {
    const totals = data.totals;
    const name = state.user?.display_name || '教务管理员';

    const gradeMax = Math.max(1, ...data.students_by_grade.map((item) => item.count));
    const gradeBars = data.students_by_grade.length
      ? data.students_by_grade.map((item) => `
          <div class="bar-row">
            <span class="bar-label">${esc(item.label)}</span>
            <span class="bar-track"><span class="bar-fill" style="--value:${Math.max(6, Math.round(item.count / gradeMax * 100))}%"></span></span>
            <span class="bar-count">${item.count}</span>
          </div>`).join('')
      : `<div class="panel-empty">还没有学生数据，新增学生后这里会自动生成分布。</div>`;

    const categoryTotal = data.course_categories.reduce((sum, item) => sum + item.count, 0) || 0;
    let cursor = 0;
    const stops = data.course_categories.map((item, index) => {
      const start = cursor;
      const span = categoryTotal ? (item.count / categoryTotal) * 100 : 0;
      cursor += span;
      const color = CATEGORY_COLOR[item.label] || FALLBACK_COLORS[index % FALLBACK_COLORS.length];
      return `${color} ${start.toFixed(2)}% ${cursor.toFixed(2)}%`;
    });
    const donutStyle = categoryTotal ? `style="background: conic-gradient(${stops.join(', ')})"` : '';
    const categoryLegend = data.course_categories.length
      ? data.course_categories.map((item, index) => {
          const color = CATEGORY_COLOR[item.label] || FALLBACK_COLORS[index % FALLBACK_COLORS.length];
          const percent = categoryTotal ? Math.round(item.count / categoryTotal * 100) : 0;
          return `<div class="legend-item"><span class="legend-dot" style="background:${color}"></span><span>${esc(item.label)}</span><strong>${item.count}</strong><em>${percent}%</em></div>`;
        }).join('')
      : `<div class="panel-empty">还没有课程数据。</div>`;

    const deptMax = Math.max(1, ...data.course_by_department.map((item) => item.count));
    const departmentBars = data.course_by_department.length
      ? data.course_by_department.map((item) => `
          <div class="dept-row">
            <div class="dept-meta"><span>${esc(item.department)}</span><strong>${item.count} 门</strong></div>
            <div class="bar-track"><span class="bar-fill" style="--value:${Math.max(8, Math.round(item.count / deptMax * 100))}%"></span></div>
          </div>`).join('')
      : `<div class="panel-empty">还没有开课数据。</div>`;

    const recentRows = data.recent_courses.length
      ? data.recent_courses.map((course) => `
          <tr>
            <td><div class="course-cell"><strong>${esc(course.name)}</strong><small>${esc(course.course_code)}</small></div></td>
            <td><span class="badge ${CATEGORY_CLASS[course.category] || 'badge-neutral'}">${esc(course.category)}</span></td>
            <td><span class="credit-main">${formatCredits(course.credits)}</span><span class="credit-sub">学分</span></td>
            <td><div class="course-teacher-cell"><strong>${esc(course.teacher_name)}</strong><small>${esc(course.teacher_title)}</small></div></td>
            <td><span class="cell-sub">${formatDateTime(course.updated_at)}</span></td>
          </tr>`).join('')
      : `<tr><td colspan="5"><div class="empty-state compact"><span class="empty-icon">${icon('courses')}</span><h3>还没有课程</h3><p>去课程管理新增第一门课程吧。</p></div></td></tr>`;

    return `
      <section class="hero">
        <div class="hero-copy">
          <span class="hero-eyebrow"><i></i>智慧教育管理台 · ${todayLabel()}</span>
          <h1>${greeting()}，${esc(name)}</h1>
          <p>学生、教师与课程数据已经为你整理妥当。从一份档案到一门课程，把日常教务管理变得清晰、从容。</p>
          <div class="hero-actions">
            <button type="button" class="btn btn-hero-light" data-action="quick-add" data-entity="students">${icon('plus')}新增学生</button>
            <a class="btn btn-hero-ghost" href="#/courses">查看课程 ${icon('arrow-right')}</a>
          </div>
        </div>
        <div class="hero-visual" aria-hidden="true">
          <div class="hero-card">
            <div class="hero-card-head"><span>ACADEMIC OVERVIEW</span><span>LIVE</span></div>
            <div class="hero-card-row">
              <span class="hero-card-icon">${icon('courses')}</span>
              <div><strong>教务数据一屏掌握</strong><small>学生 · 教师 · 课程</small></div>
            </div>
            <div class="hero-card-bar"><span></span></div>
          </div>
          <span class="hero-chip chip-a">${icon('check')} 数据已同步</span>
          <span class="hero-chip chip-b">${icon('database')} SQL 驱动</span>
        </div>
      </section>

      <section class="stats-grid" aria-label="核心指标">
        ${statCard('teal', 'students', '在校学生', totals.students, '人', `覆盖 ${totals.majors} 个专业 · 每一份档案清晰可查`)}
        ${statCard('amber', 'teachers', '教师队伍', totals.teachers, '人', `教授与副教授共 ${totals.senior_teachers} 人 · 师资结构一目了然`)}
        ${statCard('blue', 'courses', '开设课程', totals.courses, '门', `累计 ${formatCredits(totals.total_credits)} 学分 · 专注每一门课的呈现`)}
        ${statCard('purple', 'building', '覆盖院系', totals.departments, '个', '教师与课程共同覆盖 · 跨院系协同育人')}
      </section>

      <section class="dashboard-grid" aria-label="数据可视化">
        <article class="panel">
          <div class="panel-head">
            <div><h2 class="panel-title">学生年级分布</h2><p class="panel-sub">各年级在校学生人数</p></div>
            <span class="panel-pill">实时统计</span>
          </div>
          <div class="bar-list">${gradeBars}</div>
          <div class="bar-foot">${icon('info')}<span>覆盖 <strong>${totals.majors}</strong> 个专业，共 <strong>${totals.students}</strong> 名学生</span></div>
        </article>

        <article class="panel">
          <div class="panel-head">
            <div><h2 class="panel-title">课程类别构成</h2><p class="panel-sub">不同类别课程的数量占比</p></div>
            <span class="panel-pill amber">课程结构</span>
          </div>
          <div class="donut-wrap">
            <div class="donut" ${donutStyle} role="img" aria-label="课程类别构成环形图">
              <div class="donut-center"><strong>${totals.courses}</strong><small>门课程</small></div>
            </div>
            <div class="donut-legend">${categoryLegend}</div>
          </div>
          <div class="bar-foot">${icon('info')}<span>累计 <strong>${formatCredits(totals.total_credits)}</strong> 学分，共 <strong>${totals.courses}</strong> 门课程</span></div>
        </article>

        <article class="panel">
          <div class="panel-head">
            <div><h2 class="panel-title">开课院系分布</h2><p class="panel-sub">各院系当前开设的课程数</p></div>
            <span class="panel-pill blue">院系</span>
          </div>
          <div class="dept-list">${departmentBars}</div>
          <div class="bar-foot">${icon('info')}<span>教师与课程共覆盖 <strong>${totals.departments}</strong> 个院系</span></div>
        </article>
      </section>

      <section class="panel recent-panel" aria-label="最近维护的课程">
        <div class="panel-head">
          <div><h2 class="panel-title">最近维护的课程</h2><p class="panel-sub">按最近更新时间展示的 5 门课程</p></div>
          <a class="link-more" href="#/courses">全部课程 ${icon('arrow-right')}</a>
        </div>
        <div class="table-scroll">
          <table class="data-table recent-table">
            <thead><tr><th>课程</th><th>类别</th><th>学分</th><th>任课教师</th><th>最近更新</th></tr></thead>
            <tbody>${recentRows}</tbody>
          </table>
        </div>
      </section>`;
  }

  // ------------------------------------------------------------------------
  // 列表页：工具栏、表格、分页
  // ------------------------------------------------------------------------

  function toolbarHTML(resource) {
    const config = ENTITY[resource];
    const filters = state.lists[resource].filters;
    const selects = config.filters.map((filter) => {
      const optionValues = state.meta?.[filter.options] || [];
      const options = [`<option value="">${esc(filter.all)}</option>`]
        .concat(optionValues.map((value) => `<option value="${esc(value)}" ${filters[filter.key] === value ? 'selected' : ''}>${esc(value)}</option>`))
        .join('');
      return `<label class="toolbar-select"><span class="sr-only">${esc(filter.all)}</span><select class="input" data-filter="${filter.key}" aria-label="${esc(filter.all)}">${options}</select></label>`;
    }).join('');

    return `
      <div class="toolbar" role="search">
        <label class="search-field">
          <span class="sr-only">搜索</span>
          ${icon('search')}
          <input type="search" id="filter-search" class="input" data-filter="q" placeholder="${esc(config.searchPlaceholder)}" value="${esc(filters.q)}" autocomplete="off">
        </label>
        ${selects}
        <button type="button" class="btn btn-ghost btn-sm" data-action="reset-filters">${icon('refresh')}重置</button>
      </div>`;
  }

  function renderListView(resource) {
    const config = ENTITY[resource];
    $('#view-root').innerHTML = `
      <div class="view-head">
        <div>
          <div class="page-kicker">${config.kicker}</div>
          <h1>${config.title}</h1>
          <p>${config.subtitle}</p>
        </div>
        <button type="button" class="btn btn-primary" data-action="add" data-entity="${resource}">
          ${icon('plus')}${config.addLabel}
        </button>
      </div>
      ${toolbarHTML(resource)}
      <div id="list-${resource}" class="list-content">${loadingState()}</div>`;
    loadList(resource);
  }

  async function loadList(resource) {
    const list = state.lists[resource];
    const container = $(`#list-${resource}`);
    if (!list || !container) return;
    const sequence = ++state.listSeq[resource];

    if (!list.items.length) {
      container.innerHTML = loadingState();
    } else {
      container.classList.add('is-loading');
      container.setAttribute('aria-busy', 'true');
    }

    const params = new URLSearchParams();
    Object.entries(list.filters).forEach(([key, value]) => {
      if (value) params.set(key, value);
    });
    params.set('page', String(list.page));

    let data;
    try {
      data = await api(`/api/${resource}?${params.toString()}`);
    } catch (error) {
      if (sequence !== state.listSeq[resource] || state.view !== resource) return;
      container.classList.remove('is-loading');
      container.removeAttribute('aria-busy');
      if (error.handled) return;
      container.innerHTML = errorState(error.message);
      return;
    }

    if (sequence !== state.listSeq[resource] || state.view !== resource) return;
    list.items = data.items;
    list.total = data.total;
    list.page = data.page;
    list.pages = data.pages;
    container.classList.remove('is-loading');
    container.removeAttribute('aria-busy');
    container.innerHTML = tableHTML(resource, data);
  }

  function contactCellHTML(phone, email) {
    const main = phone || email;
    if (!main) return `<span class="cell-sub">未填写</span>`;
    const secondary = phone && email ? `<small title="${esc(email)}">${esc(email)}</small>` : '';
    return `<div class="contact-cell">${esc(main)}${secondary}</div>`;
  }

  function personHTML(person) {
    return `<div class="person-cell"><span class="avatar tone-${hashTone(person.name)}">${esc(String(person.name || '?').slice(0, 1))}</span><div><strong>${esc(person.name)}</strong><small>${esc(person.gender || '')}</small></div></div>`;
  }

  function emptyStateHTML(resource, hasFilters) {
    const config = ENTITY[resource];
    if (hasFilters) {
      return `<div class="table-card"><div class="empty-state"><span class="empty-icon">${icon('search')}</span><h3>没有找到匹配的${config.singular}</h3><p>换一个关键词，或者清除筛选条件再试试看。</p><button type="button" class="btn btn-secondary btn-sm" data-action="reset-filters">${icon('refresh')}清除筛选</button></div></div>`;
    }
    return `<div class="table-card"><div class="empty-state"><span class="empty-icon">${icon('courses')}</span><h3>还没有${config.singular}数据</h3><p>从新增第一条${config.singular}信息开始，把基础数据慢慢填满吧。</p><button type="button" class="btn btn-primary btn-sm" data-action="add" data-entity="${resource}">${icon('plus')}新增${config.singular}</button></div></div>`;
  }

  function hasActiveFilters(resource) {
    return Object.values(state.lists[resource].filters).some((value) => String(value).trim() !== '');
  }

  function studentsTableHTML(data) {
    if (!data.items.length) return emptyStateHTML('students', hasActiveFilters('students'));
    const rows = data.items.map((student) => `
      <tr>
        <td>${personHTML(student)}</td>
        <td><span class="mono">${esc(student.student_no)}</span></td>
        <td>${esc(student.major)}</td>
        <td><span class="badge badge-neutral">${esc(student.grade)}</span></td>
        <td>${esc(student.class_name)}</td>
        <td>${contactCellHTML(student.phone, student.email)}</td>
        <td class="td-actions"><div class="row-actions">
          <button type="button" class="row-btn" data-action="edit" data-entity="students" data-id="${student.id}" title="编辑学生" aria-label="编辑 ${esc(student.name)}">${icon('edit')}</button>
          <button type="button" class="row-btn danger" data-action="delete" data-entity="students" data-id="${student.id}" title="删除学生" aria-label="删除 ${esc(student.name)}">${icon('trash')}</button>
        </div></td>
      </tr>`).join('');
    return `<div class="table-card">
      <div class="table-scroll"><table class="data-table">
        <thead><tr><th>学生</th><th>学号</th><th>专业</th><th>年级</th><th>班级</th><th>联系方式</th><th class="th-actions">操作</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
      ${tableFooterHTML('students', data)}
    </div>`;
  }

  function teachersTableHTML(data) {
    if (!data.items.length) return emptyStateHTML('teachers', hasActiveFilters('teachers'));
    const rows = data.items.map((teacher) => `
      <tr>
        <td>${personHTML(teacher)}</td>
        <td><span class="mono">${esc(teacher.teacher_no)}</span></td>
        <td><span class="badge ${TITLE_CLASS[teacher.title] || 'badge-neutral'}">${esc(teacher.title)}</span></td>
        <td>${esc(teacher.department)}</td>
        <td>${contactCellHTML(teacher.phone, teacher.email)}</td>
        <td><span class="badge ${teacher.course_count ? 'badge-teal' : 'badge-neutral'}">${teacher.course_count} 门课程</span></td>
        <td class="td-actions"><div class="row-actions">
          <button type="button" class="row-btn" data-action="edit" data-entity="teachers" data-id="${teacher.id}" title="编辑教师" aria-label="编辑 ${esc(teacher.name)}">${icon('edit')}</button>
          <button type="button" class="row-btn danger" data-action="delete" data-entity="teachers" data-id="${teacher.id}" title="删除教师" aria-label="删除 ${esc(teacher.name)}">${icon('trash')}</button>
        </div></td>
      </tr>`).join('');
    return `<div class="table-card">
      <div class="table-scroll"><table class="data-table">
        <thead><tr><th>教师</th><th>工号</th><th>职称</th><th>所属院系</th><th>联系方式</th><th>主讲课程</th><th class="th-actions">操作</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
      ${tableFooterHTML('teachers', data)}
    </div>`;
  }

  function coursesTableHTML(data) {
    if (!data.items.length) return emptyStateHTML('courses', hasActiveFilters('courses'));
    const rows = data.items.map((course) => `
      <tr>
        <td><div class="course-cell"><strong>${esc(course.name)}</strong><small>${esc(course.course_code)}</small></div></td>
        <td><span class="badge ${CATEGORY_CLASS[course.category] || 'badge-neutral'}">${esc(course.category)}</span></td>
        <td class="money-like"><span class="credit-main">${formatCredits(course.credits)}</span><span class="credit-sub">学分</span><span class="credit-sub">/ ${course.hours} 学时</span></td>
        <td><div class="teacher-cell"><span class="avatar tone-${hashTone(course.teacher_name)}">${esc(String(course.teacher_name).slice(0, 1))}</span><div><strong>${esc(course.teacher_name)}</strong><small>${esc(course.teacher_title)}</small></div></div></td>
        <td>${esc(course.department)}</td>
        <td><div class="course-arrange"><strong>${esc(course.semester)}</strong><small>${esc(course.schedule_label || '')}</small><small>已选 ${course.enrolled_count ?? 0} / 容量 ${course.capacity} 人</small></div></td>
        <td class="td-actions"><div class="row-actions">
          <button type="button" class="row-btn" data-action="edit" data-entity="courses" data-id="${course.id}" title="编辑课程" aria-label="编辑 ${esc(course.name)}">${icon('edit')}</button>
          <button type="button" class="row-btn danger" data-action="delete" data-entity="courses" data-id="${course.id}" title="删除课程" aria-label="删除 ${esc(course.name)}">${icon('trash')}</button>
        </div></td>
      </tr>`).join('');
    return `<div class="table-card">
      <div class="table-scroll"><table class="data-table courses-table">
        <thead><tr><th>课程</th><th>类别</th><th>学分 / 学时</th><th>任课教师</th><th>开课院系</th><th>开课安排</th><th class="th-actions">操作</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
      ${tableFooterHTML('courses', data)}
    </div>`;
  }

  function tableHTML(resource, data) {
    if (resource === 'students') return studentsTableHTML(data);
    if (resource === 'teachers') return teachersTableHTML(data);
    return coursesTableHTML(data);
  }

  function pageNumbers(current, total) {
    if (total <= 7) return Array.from({ length: total }, (_, index) => index + 1);
    const set = new Set([1, total, current - 1, current, current + 1]);
    const values = Array.from(set).filter((value) => value >= 1 && value <= total).sort((a, b) => a - b);
    const result = [];
    let previous = 0;
    for (const value of values) {
      if (value - previous > 1) result.push(null);
      result.push(value);
      previous = value;
    }
    return result;
  }

  function tableFooterHTML(resource, data) {
    const numbers = pageNumbers(data.page, data.pages);
    const buttons = numbers.map((page) => {
      if (page === null) return '<span class="page-dots">…</span>';
      return `<button type="button" class="page-btn ${page === data.page ? 'active' : ''}" data-action="page" data-resource="${resource}" data-page="${page}" aria-label="第 ${page} 页" ${page === data.page ? 'aria-current="page"' : ''}>${page}</button>`;
    }).join('');
    return `<div class="table-foot">
      <span>共 <strong>${data.total}</strong> 条记录 · 第 ${data.page} / ${data.pages} 页</span>
      <div class="pagination" aria-label="分页">
        <button type="button" class="page-btn" data-action="page" data-resource="${resource}" data-page="${data.page - 1}" ${data.page <= 1 ? 'disabled' : ''} aria-label="上一页">${icon('chevron-left')}</button>
        ${buttons}
        <button type="button" class="page-btn" data-action="page" data-resource="${resource}" data-page="${data.page + 1}" ${data.page >= data.pages ? 'disabled' : ''} aria-label="下一页">${icon('chevron-right')}</button>
      </div>
    </div>`;
  }

  // ------------------------------------------------------------------------
  // 表单字段与抽屉
  // ------------------------------------------------------------------------

  function textField(label, name, value, options = {}) {
    const { type = 'text', placeholder = '', required = true, full = false, hint = '', attrs = '' } = options;
    return `<div class="field ${full ? 'full' : ''}">
      <label class="field-label" for="field-${name}">${label}${required ? '<em>*</em>' : ''}</label>
      <input class="input" id="field-${name}" name="${name}" type="${type}" value="${esc(value)}" placeholder="${esc(placeholder)}" ${required ? 'required' : ''} ${attrs}>
      ${hint ? `<span class="field-hint">${hint}</span>` : ''}
    </div>`;
  }

  function selectField(label, name, value, choices, options = {}) {
    const { placeholder = '请选择', required = true, full = false, hint = '' } = options;
    const optionHTML = choices.map((choice) => {
      const optionValue = typeof choice === 'object' ? choice.value : choice;
      const optionLabel = typeof choice === 'object' ? choice.label : choice;
      const selected = String(optionValue) === String(value ?? '') ? 'selected' : '';
      return `<option value="${esc(optionValue)}" ${selected}>${esc(optionLabel)}</option>`;
    }).join('');
    return `<div class="field ${full ? 'full' : ''}">
      <label class="field-label" for="field-${name}">${label}${required ? '<em>*</em>' : ''}</label>
      <select class="input" id="field-${name}" name="${name}" ${required ? 'required' : ''}>
        <option value="">${placeholder}</option>
        ${optionHTML}
      </select>
      ${hint ? `<span class="field-hint">${hint}</span>` : ''}
    </div>`;
  }

  function textareaField(label, name, value, options = {}) {
    const { placeholder = '', required = false, full = true, hint = '' } = options;
    return `<div class="field ${full ? 'full' : ''}">
      <label class="field-label" for="field-${name}">${label}${required ? '<em>*</em>' : ''}</label>
      <textarea class="input" id="field-${name}" name="${name}" maxlength="500" placeholder="${esc(placeholder)}" ${required ? 'required' : ''}>${esc(value)}</textarea>
      ${hint ? `<span class="field-hint">${hint}</span>` : ''}
    </div>`;
  }

  function formShell(innerFields, mode) {
    return `<form id="entity-form" class="entity-form" autocomplete="off">
      <div class="field-note">${icon('info')}<span>带 <strong>*</strong> 的字段为必填项，保存后立即写入 SQLite 数据库。</span></div>
      <div class="form-alert" role="alert" hidden></div>
      <div class="form-grid">${innerFields}</div>
      <div class="form-footer">
        <div class="form-footer-actions">
          <button type="button" class="btn btn-secondary" data-close="drawer">取消</button>
          <button type="submit" class="btn btn-primary">${mode === 'edit' ? '保存修改' : '确认新增'}</button>
        </div>
      </div>
    </form>`;
  }

  function studentFormHTML(item, mode) {
    const meta = state.meta;
    const value = (key, fallback = '') => item ? item[key] ?? '' : fallback;
    const fields = [
      textField('学号', 'student_no', value('student_no'), {
        placeholder: '如 2026010101', attrs: 'maxlength="20" pattern="[A-Za-z0-9_\\-]{2,20}" title="2–20 位字母、数字、下划线或短横线"', hint: '唯一编号，用于识别学生身份。',
      }),
      textField('姓名', 'name', value('name'), { placeholder: '请输入学生姓名', attrs: 'maxlength="30"' }),
      selectField('性别', 'gender', value('gender'), meta.genders, { placeholder: '请选择性别' }),
      selectField('年级', 'grade', value('grade', meta.grades[meta.grades.length - 1]), meta.grades, { placeholder: '请选择年级' }),
      selectField('专业', 'major', value('major'), meta.majors, { placeholder: '请选择专业' }),
      textField('班级', 'class_name', value('class_name'), { placeholder: '如 计科2601班', attrs: 'maxlength="40"' }),
      textField('手机号', 'phone', value('phone'), {
        type: 'tel', placeholder: '11 位手机号（选填）', required: false, attrs: 'maxlength="11" inputmode="numeric" pattern="1[3-9][0-9]{9}" title="请输入 11 位手机号"',
      }),
      textField('邮箱', 'email', value('email'), { type: 'email', placeholder: 'name@example.edu.cn（选填）', required: false, attrs: 'maxlength="100"' }),
    ].join('');
    return formShell(fields, mode);
  }

  function teacherFormHTML(item, mode) {
    const meta = state.meta;
    const value = (key) => item ? item[key] ?? '' : '';
    const fields = [
      textField('工号', 'teacher_no', value('teacher_no'), {
        placeholder: '如 T1013', attrs: 'maxlength="20" pattern="[A-Za-z0-9_\\-]{2,20}" title="2–20 位字母、数字、下划线或短横线"', hint: '唯一编号，用于识别教师身份。',
      }),
      textField('姓名', 'name', value('name'), { placeholder: '请输入教师姓名', attrs: 'maxlength="30"' }),
      selectField('性别', 'gender', value('gender'), meta.genders, { placeholder: '请选择性别' }),
      selectField('职称', 'title', value('title'), meta.titles, { placeholder: '请选择职称' }),
      selectField('所属院系', 'department', value('department'), meta.departments, { placeholder: '请选择所属院系' }),
      textField('手机号', 'phone', value('phone'), {
        type: 'tel', placeholder: '11 位手机号（选填）', required: false, attrs: 'maxlength="11" inputmode="numeric" pattern="1[3-9][0-9]{9}" title="请输入 11 位手机号"',
      }),
      textField('邮箱', 'email', value('email'), { type: 'email', placeholder: 'name@example.edu.cn（选填）', required: false, attrs: 'maxlength="100"' }),
    ].join('');
    return formShell(fields, mode);
  }

  function courseFormHTML(item, mode) {
    const meta = state.meta;
    const value = (key, fallback = '') => item ? item[key] ?? '' : fallback;
    const teacherChoices = meta.teachers.map((teacher) => ({ value: teacher.id, label: `${teacher.name} · ${teacher.title}` }));
    const fields = [
      textField('课程编号', 'course_code', value('course_code'), {
        placeholder: '如 CS309', attrs: 'maxlength="20" pattern="[A-Za-z0-9_\\-]{2,20}" title="2–20 位字母、数字、下划线或短横线"', hint: '唯一编号，可用于课程检索。',
      }),
      selectField('课程类别', 'category', value('category'), meta.categories, { placeholder: '请选择课程类别' }),
      textField('课程名称', 'name', value('name'), { placeholder: '请输入课程名称', full: true, attrs: 'maxlength="60"' }),
      textField('学分', 'credits', value('credits', '3.0'), {
        type: 'number', placeholder: '3.0', attrs: 'min="0.5" max="12" step="0.5" inputmode="decimal"', hint: '范围 0.5–12，以 0.5 为步长。',
      }),
      textField('学时', 'hours', value('hours', '48'), {
        type: 'number', placeholder: '48', attrs: 'min="8" max="300" step="1" inputmode="numeric"', hint: '范围 8–300 学时。',
      }),
      selectField('开课院系', 'department', value('department'), meta.departments, { placeholder: '请选择开课院系' }),
      selectField('任课教师', 'teacher_id', value('teacher_id'), teacherChoices, {
        placeholder: teacherChoices.length ? '请选择任课教师' : '暂无教师，请先新增教师', hint: teacherChoices.length ? '' : '课程需要绑定一位任课教师，请先到教师管理新增。',
      }),
      selectField('开课学期', 'semester', value('semester', meta.default_semester), meta.semesters, { placeholder: '请选择开课学期' }),
      textField('课容量', 'capacity', value('capacity', '50'), {
        type: 'number', placeholder: '50', attrs: 'min="1" max="500" step="1" inputmode="numeric"', hint: '范围 1–500 人。',
      }),
      selectField('上课星期', 'weekday', value('weekday', 1), meta.weekdays.map((label, index) => ({ value: index + 1, label })), { placeholder: '请选择上课星期' }),
      selectField('上课节次', 'start_period', value('start_period', 3), meta.periods, { placeholder: '请选择上课节次' }),
      textField('上课教室', 'classroom', value('classroom'), { placeholder: '如 计科楼 102', full: true, attrs: 'maxlength="40"' }),
      textareaField('课程简介', 'description', value('description'), { placeholder: '用一两句话介绍这门课程的学习内容与特色（选填）' }),
    ].join('');
    return formShell(fields, mode);
  }

  function openDrawer(entity, mode, id = null) {
    const config = ENTITY[entity];
    if (!config || !state.meta) return;
    let item = null;
    if (mode === 'edit') {
      item = state.lists[entity]?.items.find((entry) => entry.id === id) || null;
      if (!item) {
        showToast('这条记录可能已经被更新，请刷新列表后再试。', 'error');
        return;
      }
    }

    state.rosterDrawer = null;
    state.reviewDrawer = null;
    state.drawer = { entity, mode, id: item ? item.id : null };
    $('#drawer-title').textContent = `${mode === 'edit' ? '编辑' : '新增'}${config.singular}`;
    $('#drawer-eyebrow').textContent = config.eyebrow;

    let html;
    if (entity === 'students') html = studentFormHTML(item, mode);
    else if (entity === 'teachers') html = teacherFormHTML(item, mode);
    else html = courseFormHTML(item, mode);
    $('#drawer-body').innerHTML = html;
    $('#drawer-body').scrollTop = 0;
    showOverlay($('#drawer-root'));
    window.setTimeout(() => {
      const first = $('#entity-form .input');
      if (first) first.focus({ preventScroll: true });
    }, 180);
  }

  function closeDrawer(immediate = false) {
    state.drawer = null;
    state.rosterDrawer = null;
    state.reviewDrawer = null;
    hideOverlay($('#drawer-root'), immediate);
  }

  function showOverlay(element) {
    if (element._hideTimer) {
      window.clearTimeout(element._hideTimer);
      element._hideTimer = null;
    }
    element.hidden = false;
    element.setAttribute('aria-hidden', 'false');
    document.body.classList.add('modal-open');
    window.requestAnimationFrame(() => element.classList.add('is-open'));
  }

  function hideOverlay(element, immediate = false) {
    element.classList.remove('is-open');
    element.setAttribute('aria-hidden', 'true');
    if (element._hideTimer) window.clearTimeout(element._hideTimer);
    const finish = () => {
      element.hidden = true;
      element._hideTimer = null;
      if (!$('.overlay-root.is-open')) document.body.classList.remove('modal-open');
    };
    if (immediate) finish();
    else element._hideTimer = window.setTimeout(finish, 240);
  }

  function showFormError(form, message, field) {
    const alert = form.querySelector('.form-alert');
    if (alert) {
      alert.textContent = message;
      alert.hidden = false;
    }
    if (field) {
      const control = form.elements.namedItem(field);
      if (control && typeof control.focus === 'function') {
        control.classList.add('input-invalid');
        control.focus();
        control.addEventListener('input', () => control.classList.remove('input-invalid'), { once: true });
      }
    }
    if (alert && typeof alert.scrollIntoView === 'function') alert.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }

  async function submitEntity(form) {
    if (!state.drawer) return;
    const { entity, mode, id } = state.drawer;
    const submitButton = form.querySelector('button[type="submit"]');
    if (submitButton?.disabled) return;
    const original = submitButton ? submitButton.innerHTML : '';
    if (submitButton) {
      submitButton.disabled = true;
      submitButton.innerHTML = '<span class="spinner" style="border-color:rgba(255,255,255,.35); border-top-color:#fff"></span><span>正在保存…</span>';
    }

    const body = Object.fromEntries(new FormData(form).entries());
    const url = mode === 'edit' ? `/api/${entity}/${id}` : `/api/${entity}`;
    const method = mode === 'edit' ? 'PUT' : 'POST';
    try {
      const response = await api(url, { method, body });
      closeDrawer();
      showToast(`${mode === 'edit' ? '已保存修改' : '新增成功'} · ${ENTITY[entity].singular}数据已同步`, 'success');
      if (state.lists[entity] && mode === 'create') state.lists[entity].page = 1;
      await loadMeta();
      if (state.view === entity) {
        await loadList(entity);
      } else if (state.view === 'dashboard') {
        const seq = ++state.viewSeq;
        await renderDashboard(seq);
      }
    } catch (error) {
      if (!error.handled) showFormError(form, error.message || '保存失败，请重试', error.field);
    } finally {
      if (submitButton) {
        submitButton.disabled = false;
        submitButton.innerHTML = original;
      }
    }
  }

  // ------------------------------------------------------------------------
  // 删除确认
  // ------------------------------------------------------------------------

  function askConfirm({ title, message, confirmLabel = '确认删除' }) {
    return new Promise((resolve) => {
      if (confirmResolver) confirmResolver(false);
      confirmResolver = resolve;
      $('#confirm-title').textContent = title;
      $('#confirm-message').innerHTML = message;
      $('#confirm-ok').textContent = confirmLabel;
      showOverlay($('#confirm-root'));
      window.setTimeout(() => {
        const cancel = $('#confirm-root [data-confirm="cancel"].btn');
        if (cancel) cancel.focus({ preventScroll: true });
      }, 180);
    });
  }

  function closeConfirm(result, immediate = false) {
    hideOverlay($('#confirm-root'), immediate);
    if (confirmResolver) {
      const resolve = confirmResolver;
      confirmResolver = null;
      resolve(result);
    }
  }

  async function requestDelete(entity, id) {
    const config = ENTITY[entity];
    const item = state.lists[entity]?.items.find((entry) => entry.id === id);
    if (!item) {
      showToast('这条记录可能已经被更新，请刷新列表后再试。', 'error');
      return;
    }
    if (entity === 'teachers' && Number(item.course_count) > 0) {
      showToast(`该教师名下还有 ${item.course_count} 门课程，请先在课程管理中更换任课教师，再删除教师。`, 'error');
      return;
    }

    const descriptor = entity === 'students'
      ? `${item.name}（${item.student_no}）`
      : entity === 'teachers'
        ? `${item.name}（${item.teacher_no}）`
        : `${item.name}（${item.course_code}）`;
    const extra = entity === 'students'
      ? '该学生的档案信息将被永久移除。'
      : entity === 'teachers'
        ? '删除后，该教师将不再出现在任课教师选项中。'
        : '删除后，这门课程的开设信息将无法恢复。';
    const confirmed = await askConfirm({
      title: `删除${config.singular}？`,
      message: `<strong>${esc(descriptor)}</strong> 将被删除，无法恢复。${extra}`,
      confirmLabel: '确认删除',
    });
    if (!confirmed) return;
    try {
      const response = await api(`/api/${entity}/${id}`, { method: 'DELETE' });
      showToast(`${response.message} · ${config.singular}数据已更新`, 'success');
      await loadMeta();
      await loadList(entity);
    } catch (error) {
      if (!error.handled) showToast(error.message || '删除失败，请稍后再试', 'error');
    }
  }

  // ------------------------------------------------------------------------
  // Toast
  // ------------------------------------------------------------------------

  function showToast(message, type = 'success') {
    const stack = $('#toast-stack');
    if (!stack) return;
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    const iconName = type === 'success' ? 'check' : type === 'error' ? 'alert' : 'info';
    toast.innerHTML = `<span class="toast-icon">${icon(iconName)}</span><span class="toast-message"></span>`;
    toast.querySelector('.toast-message').textContent = message;
    stack.appendChild(toast);
    const timeout = type === 'error' ? 5200 : 3000;
    const timer = window.setTimeout(() => dismissToast(toast), timeout);
    toast.addEventListener('click', () => {
      window.clearTimeout(timer);
      dismissToast(toast);
    }, { once: true });
    while (stack.children.length > 4) stack.firstElementChild.remove();
  }

  function dismissToast(toast) {
    if (!toast || toast.classList.contains('is-leaving')) return;
    toast.classList.add('is-leaving');
    window.setTimeout(() => toast.remove(), 230);
  }

  // ------------------------------------------------------------------------
  // 点击 / 输入事件
  // ------------------------------------------------------------------------

  async function studentEnroll(courseId) {
    if (state.actionBusy) return;
    state.actionBusy = true;
    try {
      const response = await api(`/api/student/courses/${courseId}/enroll`, { method: 'POST', body: {} });
      showToast(response.message || '选课成功', 'success');
      await loadStudentCatalog();
    } catch (error) {
      if (!error.handled) showToast(error.message || '选课失败，请稍后再试', 'error');
    } finally {
      state.actionBusy = false;
    }
  }

  async function studentDrop(courseId) {
    if (state.actionBusy) return;
    const course = state.studentCatalog.items.find((item) => item.id === courseId);
    if (!course) {
      showToast('这条选课记录可能已更新，请刷新后再试。', 'error');
      return;
    }
    const confirmed = await askConfirm({
      title: '退选课程？',
      message: `确定要退选 <strong>${esc(course.name)}</strong>（${esc(course.schedule_label)}）吗？退课后，这门课会从你的课表移除。`,
      confirmLabel: '确认退课',
    });
    if (!confirmed) return;
    state.actionBusy = true;
    try {
      const response = await api(`/api/student/courses/${courseId}/drop`, { method: 'POST', body: {} });
      showToast(response.message || '已退选', 'success');
      await loadStudentCatalog();
    } catch (error) {
      if (!error.handled) showToast(error.message || '退课失败，请稍后再试', 'error');
    } finally {
      state.actionBusy = false;
    }
  }

  async function handleAction(element) {
    const action = element.dataset.action;
    if (action === 'add' || action === 'quick-add') {
      openDrawer(element.dataset.entity, 'create');
    } else if (action === 'edit') {
      openDrawer(element.dataset.entity, 'edit', Number(element.dataset.id));
    } else if (action === 'delete') {
      await requestDelete(element.dataset.entity, Number(element.dataset.id));
    } else if (action === 'page') {
      const resource = element.dataset.resource;
      if (!state.lists[resource]) return;
      state.lists[resource].page = Number(element.dataset.page);
      await loadList(resource);
    } else if (action === 'reset-filters') {
      const resource = state.view;
      if (!ENTITY[resource]) return;
      state.lists[resource] = freshList(resource);
      renderListView(resource);
    } else if (action === 'student-enroll') {
      await studentEnroll(Number(element.dataset.id));
    } else if (action === 'student-drop') {
      await studentDrop(Number(element.dataset.id));
    } else if (action === 'student-page') {
      state.studentCatalog.page = Number(element.dataset.page);
      await loadStudentCatalog();
    } else if (action === 'student-reset-filters') {
      state.studentCatalog = { items: [], total: 0, page: 1, pages: 1, filters: { q: '', category: '' } };
      state.catalogSeq += 1;
      await renderStudentCourses(state.viewSeq);
    } else if (action === 'student-reviews') {
      await openReviewsDrawer(Number(element.dataset.id));
    } else if (action === 'review-delete') {
      await deleteMyReview(Number(element.dataset.courseId));
    } else if (action === 'teacher-roster') {
      await openRosterDrawer(Number(element.dataset.id));
    } else if (action === 'teacher-grade-course') {
      state.teacherWorkspace.selectedCourseId = Number(element.dataset.id);
      if (state.view === 'teacher-grades') await loadTeacherRoster(Number(element.dataset.id));
      else location.hash = '#/teacher-grades';
    } else if (action === 'teacher-grade-from-roster') {
      const courseId = Number(element.dataset.id);
      closeDrawer();
      state.teacherWorkspace.selectedCourseId = courseId;
      if (state.view === 'teacher-grades') {
        const select = $('#teacher-course-select');
        if (select) select.value = String(courseId);
        await loadTeacherRoster(courseId);
      } else {
        location.hash = '#/teacher-grades';
      }
    } else if (action === 'teacher-save-grades') {
      await saveTeacherGrades();
    } else if (action === 'reload-view') {
      await route();
    }
  }

  function bindEvents() {
    document.addEventListener('submit', (event) => {
      if (event.target.id === 'login-form') {
        event.preventDefault();
        handleLogin(event.target);
      } else if (event.target.id === 'entity-form') {
        event.preventDefault();
        submitEntity(event.target);
      } else if (event.target.id === 'review-form') {
        event.preventDefault();
        submitReviewForm(event.target);
      }
    });

    document.addEventListener('click', (event) => {
      const confirmControl = event.target.closest('[data-confirm]');
      if (confirmControl) {
        closeConfirm(confirmControl.dataset.confirm === 'ok');
        return;
      }
      const closeControl = event.target.closest('[data-close="drawer"]');
      if (closeControl) {
        closeDrawer();
        return;
      }
      const navLink = event.target.closest('.nav-item');
      if (navLink) closeSidebar();
      const actionControl = event.target.closest('[data-action]');
      if (actionControl) handleAction(actionControl);
    });

    document.addEventListener('keydown', (event) => {
      if (event.key !== 'Escape') return;
      if (!$('#confirm-root').hidden) {
        closeConfirm(false);
      } else if (!$('#drawer-root').hidden) {
        closeDrawer();
      } else if ($('#sidebar').classList.contains('is-open')) {
        closeSidebar();
      }
    });

    window.addEventListener('hashchange', () => {
      if (state.user) route();
    });

    window.addEventListener('resize', () => {
      if (window.innerWidth > 900) closeSidebar();
    });

    $('#login-form').addEventListener('input', () => {
      $('#login-error').hidden = true;
    });

    $$('.role-tab').forEach((button) => {
      button.addEventListener('click', () => {
        if (state.user) return;
        setLoginRole(button.dataset.role, { clearFields: true });
        $('#login-username').focus();
      });
    });
    const roleTabs = $('.role-tabs');
    if (roleTabs) {
      roleTabs.addEventListener('keydown', (event) => {
        if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
        const roles = Object.keys(LOGIN_ROLES);
        const current = roles.indexOf(state.loginRole);
        const next = roles[(current + (event.key === 'ArrowRight' ? 1 : -1) + roles.length) % roles.length];
        setLoginRole(next, { clearFields: true });
        const active = $(`.role-tab[data-role="${next}"]`);
        if (active) active.focus();
      });
    }

    $('#fill-demo').addEventListener('click', () => {
      const demo = LOGIN_ROLES[state.loginRole].demo;
      $('#login-username').value = demo.username;
      $('#login-password').value = demo.password;
      $('#login-error').hidden = true;
      $('#login-submit').focus();
    });

    $$('#sidebar-logout, #topbar-logout').forEach((button) => button.addEventListener('click', handleLogout));
    $('#menu-toggle').addEventListener('click', openSidebar);
    $('#sidebar-close').addEventListener('click', closeSidebar);
    $('#sidebar-backdrop').addEventListener('click', closeSidebar);

    $('#view-root').addEventListener('input', (event) => {
      if (event.target.matches('input[data-grade-student], #review-content')) {
        event.target.classList.remove('input-invalid');
        return;
      }
      const input = event.target.closest('input[data-filter="q"]');
      if (!input) return;
      if (state.view === 'student-courses') {
        state.studentCatalog.filters.q = input.value.trim();
        state.studentCatalog.page = 1;
        window.clearTimeout(searchTimer);
        searchTimer = window.setTimeout(() => loadStudentCatalog(), 260);
        return;
      }
      const resource = state.view;
      if (!ENTITY[resource]) return;
      state.lists[resource].filters.q = input.value.trim();
      state.lists[resource].page = 1;
      window.clearTimeout(searchTimer);
      searchTimer = window.setTimeout(() => loadList(resource), 260);
    });

    $('#view-root').addEventListener('change', (event) => {
      if (event.target.id === 'teacher-course-select') {
        const courseId = Number(event.target.value);
        if (courseId) {
          state.teacherWorkspace.selectedCourseId = courseId;
          loadTeacherRoster(courseId);
        }
        return;
      }
      const select = event.target.closest('select[data-filter]');
      if (!select) return;
      if (state.view === 'student-courses') {
        state.studentCatalog.filters[select.dataset.filter] = select.value;
        state.studentCatalog.page = 1;
        loadStudentCatalog();
        return;
      }
      const resource = state.view;
      if (!ENTITY[resource]) return;
      state.lists[resource].filters[select.dataset.filter] = select.value;
      state.lists[resource].page = 1;
      loadList(resource);
    });

    window.setInterval(updateDateChip, 60 * 1000);
  }

  document.addEventListener('DOMContentLoaded', () => {
    bindEvents();
    boot();
  });
})();
