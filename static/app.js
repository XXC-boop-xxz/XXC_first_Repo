/* ── State & Constants ───────────────────────────────────────────────────── */
const S = {
  token: localStorage.getItem('token'),
  username: localStorage.getItem('username'),
  page: 'dashboard',
  selectedProducts: [],
  exportParams: {},
};

const COLORS = ['#00e5ff','#7b2fff','#ff2d78','#00ff88','#ffcc00','#ff9933','#ff6b6b'];
const CHART_TEXT  = '#c8d8f0';
const CHART_GRID  = 'rgba(0,229,255,0.07)';
const CHART_AXIS  = 'rgba(0,229,255,0.25)';
const charts = {};

/* ── Login canvas particles ──────────────────────────────────────────────── */
function initLoginCanvas() {
  const canvas = document.getElementById('login-canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
  const pts = Array.from({length: 80}, () => ({
    x: Math.random() * canvas.width,
    y: Math.random() * canvas.height,
    vx: (Math.random() - 0.5) * 0.4,
    vy: (Math.random() - 0.5) * 0.4,
    r: Math.random() * 2 + 0.5,
    a: Math.random(),
  }));
  function draw() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    pts.forEach(p => {
      p.x += p.vx; p.y += p.vy;
      if (p.x < 0 || p.x > canvas.width)  p.vx *= -1;
      if (p.y < 0 || p.y > canvas.height) p.vy *= -1;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(0,229,255,${p.a * 0.6})`;
      ctx.fill();
    });
    pts.forEach((a, i) => {
      pts.slice(i + 1).forEach(b => {
        const d = Math.hypot(a.x - b.x, a.y - b.y);
        if (d < 120) {
          ctx.beginPath();
          ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
          ctx.strokeStyle = `rgba(0,229,255,${(1 - d / 120) * 0.15})`;
          ctx.lineWidth = 0.5;
          ctx.stroke();
        }
      });
    });
    requestAnimationFrame(draw);
  }
  draw();
}

/* ── API helper ──────────────────────────────────────────────────────────── */
async function api(path, opts = {}) {
  const res = await fetch(path, {
    ...opts,
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${S.token}`,
      ...opts.headers,
    },
  });
  if (res.status === 401) { doLogout(); return null; }
  if (!res.ok) {
    const e = await res.json().catch(() => ({}));
    throw new Error(e.detail || '请求失败');
  }
  return res.json();
}

/* ── Auth ─────────────────────────────────────────────────────────────────── */
document.getElementById('login-form').addEventListener('submit', async e => {
  e.preventDefault();
  const btn = document.getElementById('login-btn');
  const errEl = document.getElementById('login-error');
  errEl.textContent = '';
  btn.disabled = true;
  btn.querySelector('.btn-text').textContent = '登录中...';
  try {
    const res = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        username: document.getElementById('login-username').value,
        password: document.getElementById('login-password').value,
      }),
    });
    if (!res.ok) { const d = await res.json(); throw new Error(d.detail); }
    const data = await res.json();
    S.token = data.token; S.username = data.username;
    localStorage.setItem('token', S.token);
    localStorage.setItem('username', S.username);
    showApp();
  } catch (err) {
    errEl.textContent = err.message || '登录失败';
  } finally {
    btn.disabled = false;
    btn.querySelector('.btn-text').textContent = '登 录';
  }
});

function logout() {
  api('/api/auth/logout', { method: 'POST' }).catch(() => {});
  doLogout();
}

function doLogout() {
  localStorage.clear();
  S.token = null; S.username = null;
  document.getElementById('app').style.display = 'none';
  document.getElementById('login-screen').style.display = 'flex';
}

function showApp() {
  document.getElementById('login-screen').style.display = 'none';
  document.getElementById('app').style.display = 'flex';
  document.getElementById('sidebar-username').textContent = S.username || '';
  navigate('dashboard');
  loadSelectOptions();
}

/* ── Navigation ──────────────────────────────────────────────────────────── */
function navigate(page) {
  S.page = page;
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.getElementById(`page-${page}`).classList.add('active');
  document.querySelectorAll('.nav-item').forEach(n => {
    n.classList.toggle('active', n.dataset.page === page);
  });
  const loaders = {
    dashboard: loadDashboard,
    analysis:  loadAnalysis,
    trends:    () => { loadTrendLine(); loadTrendBar(); },
    search:    () => {},
    export:    () => {},
    settings:  loadSettings,
    predict:   loadPredict,
    wordcloud: () => {},
    warehouse: loadWarehouse,
  };
  loaders[page]?.();
}

/* ── Load category/product options for selects ────────────────────────────── */
async function loadSelectOptions() {
  const cats = await api('/api/categories').catch(() => []) || [];
  const catSelects = ['analysis-category','bar-category','search-category','export-category','wc-category'];
  catSelects.forEach(id => {
    const el = document.getElementById(id);
    if (!el) return;
    const cur = el.value;
    el.innerHTML = '<option value="">全部品类</option>';
    cats.forEach(c => {
      const o = document.createElement('option');
      o.value = c; o.textContent = c; el.appendChild(o);
    });
    el.value = cur;
  });

  const names = await api('/api/products/names').catch(() => []) || [];
  const container = document.getElementById('product-tags');
  if (container) {
    container.innerHTML = '';
    names.forEach(n => {
      const tag = document.createElement('div');
      tag.className = 'tag'; tag.textContent = n;
      tag.onclick = () => toggleProduct(n, tag);
      container.appendChild(tag);
    });
  }
}

function toggleProduct(name, el) {
  if (S.selectedProducts.includes(name)) {
    S.selectedProducts = S.selectedProducts.filter(p => p !== name);
    el.classList.remove('selected');
  } else if (S.selectedProducts.length < 5) {
    S.selectedProducts.push(name);
    el.classList.add('selected');
  } else {
    toast('最多选择5个商品', 'info');
  }
}

/* ── ECharts helpers ─────────────────────────────────────────────────────── */
function getOrInitChart(id) {
  const el = document.getElementById(id);
  if (!el) return null;
  if (charts[id]) {
    charts[id].clear();
    return charts[id];
  }
  charts[id] = echarts.init(el, null, { renderer: 'canvas' });
  window.addEventListener('resize', () => charts[id]?.resize());
  return charts[id];
}

function baseAxis(name, data) {
  return {
    type: 'category',
    data,
    axisLine: { lineStyle: { color: CHART_AXIS } },
    axisTick: { show: false },
    axisLabel: { color: CHART_TEXT, fontSize: 12 },
    splitLine: { lineStyle: { color: CHART_GRID } },
    name,
  };
}

function baseValueAxis(name) {
  return {
    type: 'value', name,
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: { color: CHART_TEXT, fontSize: 11,
      formatter: v => v >= 1e6 ? (v/1e6).toFixed(1)+'M' : v >= 1e3 ? (v/1e3).toFixed(0)+'K' : v },
    splitLine: { lineStyle: { color: CHART_GRID } },
    nameTextStyle: { color: CHART_TEXT, fontSize: 11 },
  };
}

/* ── Dashboard ───────────────────────────────────────────────────────────── */
async function loadDashboard() {
  try {
    const [stats, top, cats] = await Promise.all([
      api('/api/dashboard/stats'),
      api('/api/dashboard/top-products?n=10'),
      api('/api/dashboard/categories'),
    ]);
    if (!stats) return;

    animateNum('kpi-total', stats.total_records);
    animateNum('kpi-unique', stats.unique_products);
    document.getElementById('kpi-update').textContent = (stats.last_update || '—').replace('T', ' ');
    animateNum('kpi-errors', stats.error_count);

    renderTopBar(top);
    renderPie(cats);
  } catch (e) { toast(e.message, 'error'); }
}

function renderTopBar(data) {
  const c = getOrInitChart('chart-top');
  if (!c || !data?.length) return;
  const names = data.map(d => d.product_name).reverse();
  const vals  = data.map(d => d.hot_value).reverse();
  c.setOption({
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis', axisPointer: { type: 'shadow' },
      backgroundColor: 'rgba(5,13,31,0.9)',
      borderColor: 'rgba(0,229,255,0.3)',
      textStyle: { color: CHART_TEXT },
      formatter: p => `${p[0].name}<br/>热度值：<b style="color:${COLORS[0]}">${p[0].value?.toLocaleString()}</b>`,
    },
    grid: { left: 16, right: 20, top: 10, bottom: 10, containLabel: true },
    xAxis: baseValueAxis('热度值'),
    yAxis: { ...baseAxis('', names), inverse: false },
    series: [{
      type: 'bar', data: vals,
      barMaxWidth: 28,
      itemStyle: {
        color: new echarts.graphic.LinearGradient(1, 0, 0, 0, [
          { offset: 0, color: '#00e5ff' },
          { offset: 1, color: '#0055aa' },
        ]),
        borderRadius: [0, 4, 4, 0],
      },
      emphasis: { itemStyle: { color: new echarts.graphic.LinearGradient(1,0,0,0,[{offset:0,color:'#7b2fff'},{offset:1,color:'#00e5ff'}]) } },
      label: {
        show: true, position: 'right', color: CHART_TEXT, fontSize: 11,
        formatter: p => p.value >= 1e6 ? (p.value/1e6).toFixed(2)+'M' : (p.value/1e3).toFixed(0)+'K',
      },
    }],
  });
}

function renderPie(data) {
  const c = getOrInitChart('chart-pie');
  if (!c || !data?.length) return;
  c.setOption({
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(5,13,31,0.9)',
      borderColor: 'rgba(0,229,255,0.3)',
      textStyle: { color: CHART_TEXT },
      formatter: p => `${p.name}<br/>平均热度：<b style="color:${p.color}">${Math.round(p.value).toLocaleString()}</b>（${p.percent}%）`,
    },
    legend: {
      orient: 'vertical', right: 10, top: 'center',
      textStyle: { color: CHART_TEXT, fontSize: 12 },
      icon: 'circle',
    },
    series: [{
      type: 'pie', radius: ['40%', '70%'],
      center: ['38%', '50%'],
      data: data.map((d, i) => ({ name: d['品类'], value: d['平均热度'], itemStyle: { color: COLORS[i % COLORS.length] } })),
      label: { show: false },
      emphasis: {
        itemStyle: { shadowBlur: 20, shadowColor: 'rgba(0,229,255,0.4)' },
        label: { show: true, color: CHART_TEXT, fontSize: 13, formatter: '{b}\n{d}%' },
      },
      itemStyle: { borderColor: '#050d1f', borderWidth: 2 },
    }],
  });
}

/* ── Analysis ────────────────────────────────────────────────────────────── */
async function loadAnalysis() {
  const cat = document.getElementById('analysis-category')?.value || '';
  const thr = document.getElementById('threshold')?.value || 80;
  try {
    const [spots, ranks] = await Promise.all([
      api(`/api/analysis/hot-spots?threshold=${thr}&category=${cat}`),
      api('/api/analysis/rank-changes'),
    ]);
    if (spots) { renderScatter(spots); renderHotTable(spots); }
    if (ranks) renderRankTable(ranks);
  } catch (e) { toast(e.message, 'error'); }
}

function renderScatter(data) {
  const c = getOrInitChart('chart-scatter');
  if (!c) return;
  const levelColor = { '普通':'#4a6a9a','热门':'#ffcc00','爆款':'#ff2d78','超爆':'#ff2d78' };
  const series = ['普通','热门','爆款','超爆'].map(lv => ({
    name: lv, type: 'scatter',
    data: data.filter(d => d['热度等级'] === lv).map(d => [d.sales_volume, d.hot_value, d.product_name]),
    symbolSize: d => Math.max(8, Math.min(40, d[1] / 30000)),
    itemStyle: { color: levelColor[lv], opacity: 0.85 },
    emphasis: { itemStyle: { shadowBlur: 20, shadowColor: levelColor[lv] } },
  }));
  c.setOption({
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(5,13,31,0.9)',
      borderColor: 'rgba(0,229,255,0.3)',
      textStyle: { color: CHART_TEXT },
      formatter: p => `<b>${p.data[2]}</b><br/>热度值：${p.data[1]?.toLocaleString()}<br/>销量：${p.data[0]?.toLocaleString()}`,
    },
    legend: { top: 0, textStyle: { color: CHART_TEXT }, data: ['普通','热门','爆款','超爆'] },
    grid: { left: 16, right: 20, top: 40, bottom: 10, containLabel: true },
    xAxis: { ...baseValueAxis('销量'), type: 'value' },
    yAxis: baseValueAxis('热度值'),
    series,
  });
}

function renderHotTable(data) {
  const cols = [
    { key: 'product_name', label: '商品名称' },
    { key: 'hot_value', label: '热度值', num: true },
    { key: 'sales_volume', label: '销量', num: true },
    { key: 'price', label: '价格(元)', num: true },
    { key: 'category', label: '品类' },
    { key: '热度等级', label: '等级', badge: true },
  ];
  document.getElementById('hot-products-table').innerHTML = buildTable(data.slice(0, 30), cols);
}

function renderRankTable(data) {
  const cols = [
    { key: 'rank', label: '排名', num: true },
    { key: 'product_name', label: '商品名称' },
    { key: 'hot_value', label: '热度值', num: true },
    { key: 'rank_change', label: '变化', change: true },
  ];
  document.getElementById('rank-table-container').innerHTML = buildTable(data.slice(0, 15), cols);
}

/* ── Trends ──────────────────────────────────────────────────────────────── */
async function loadTrendLine() {
  if (!S.selectedProducts.length) {
    const names = await api('/api/products/names').catch(() => []) || [];
    S.selectedProducts = names.slice(0, 3);
    document.querySelectorAll('.tag').forEach(t => {
      t.classList.toggle('selected', S.selectedProducts.includes(t.textContent.replace('✓ ','')));
    });
  }
  const c = getOrInitChart('chart-line');
  if (!c) return;
  c.showLoading({ text: '加载中...', color: '#00e5ff', textColor: '#c8d8f0', maskColor: 'rgba(5,13,31,0.8)' });
  try {
    const data = await api(`/api/trends/line?names=${encodeURIComponent(S.selectedProducts.join(','))}`);
    c.hideLoading();
    if (!data) return;
    const series = Object.entries(data).map(([name, pts], i) => ({
      name, type: 'line',
      data: pts.map(p => [p.date, Math.round(p.avg_hot)]),
      smooth: true,
      lineStyle: { color: COLORS[i % COLORS.length], width: 2.5 },
      itemStyle: { color: COLORS[i % COLORS.length] },
      areaStyle: { color: new echarts.graphic.LinearGradient(0,0,0,1,[
        { offset:0, color: COLORS[i%COLORS.length].replace(')',',0.25)').replace('rgb','rgba') },
        { offset:1, color: 'rgba(0,0,0,0)' },
      ]) },
      symbol: 'circle', symbolSize: 6,
      emphasis: { focus: 'series' },
    }));
    c.setOption({
      backgroundColor: 'transparent',
      tooltip: {
        trigger: 'axis',
        backgroundColor: 'rgba(5,13,31,0.9)',
        borderColor: 'rgba(0,229,255,0.3)',
        textStyle: { color: CHART_TEXT },
      },
      legend: { top: 0, textStyle: { color: CHART_TEXT } },
      grid: { left: 16, right: 20, top: 40, bottom: 10, containLabel: true },
      xAxis: { type: 'time', axisLine: { lineStyle: { color: CHART_AXIS } }, axisLabel: { color: CHART_TEXT }, splitLine: { lineStyle: { color: CHART_GRID } } },
      yAxis: baseValueAxis('平均热度'),
      series,
    });
  } catch (e) { c.hideLoading(); toast(e.message, 'error'); }
}

async function loadTrendBar() {
  const cat = document.getElementById('bar-category')?.value || '';
  const n   = document.getElementById('bar-n')?.value || 10;
  const c = getOrInitChart('chart-bar');
  if (!c) return;
  try {
    const data = await api(`/api/trends/bar?category=${cat}&n=${n}`);
    if (!data?.length) return;
    const names = data.map(d => d.product_name);
    const hotVals  = data.map(d => d.hot_value);
    const salesVals = data.map(d => d.sales_volume);
    c.setOption({
      backgroundColor: 'transparent',
      tooltip: {
        trigger: 'axis', axisPointer: { type: 'shadow' },
        backgroundColor: 'rgba(5,13,31,0.9)',
        borderColor: 'rgba(0,229,255,0.3)',
        textStyle: { color: CHART_TEXT },
      },
      legend: { top: 0, textStyle: { color: CHART_TEXT }, data: ['热度值','销量'] },
      grid: { left: 16, right: 20, top: 40, bottom: 40, containLabel: true },
      xAxis: { ...baseAxis('', names), axisLabel: { color: CHART_TEXT, rotate: 30, fontSize: 11 } },
      yAxis: [baseValueAxis('热度值'), { ...baseValueAxis('销量'), position: 'right' }],
      series: [
        {
          name: '热度值', type: 'bar', data: hotVals, barMaxWidth: 32,
          itemStyle: {
            color: new echarts.graphic.LinearGradient(0,0,0,1,[
              { offset:0, color:'#00e5ff' }, { offset:1, color:'#003366' }
            ]),
            borderRadius: [4,4,0,0],
          },
        },
        {
          name: '销量', type: 'bar', yAxisIndex: 1, data: salesVals, barMaxWidth: 32,
          itemStyle: {
            color: new echarts.graphic.LinearGradient(0,0,0,1,[
              { offset:0, color:'#7b2fff' }, { offset:1, color:'#2a0066' }
            ]),
            borderRadius: [4,4,0,0],
          },
        },
      ],
    });
  } catch (e) { toast(e.message, 'error'); }
}

/* ── Search ──────────────────────────────────────────────────────────────── */
async function doSearch() {
  const keyword   = document.getElementById('search-keyword')?.value || '';
  const category  = document.getElementById('search-category')?.value || '';
  const startDate = document.getElementById('search-start')?.value || '';
  const endDate   = document.getElementById('search-end')?.value || '';
  const params = new URLSearchParams({ keyword, category, start_date: startDate, end_date: endDate });
  document.getElementById('search-table').innerHTML = '<div class="loading"><div class="spinner"></div></div>';
  try {
    const data = await api(`/api/search?${params}`);
    if (!data) return;
    document.getElementById('search-info').innerHTML = `共找到 <strong>${data.length}</strong> 条记录`;
    const cols = [
      { key: 'product_name', label: '商品名称' },
      { key: 'hot_value', label: '热度值', num: true },
      { key: 'sales_volume', label: '销量', num: true },
      { key: 'price', label: '价格(元)', num: true },
      { key: 'category', label: '品类' },
      { key: 'fetch_time', label: '抓取时间' },
    ];
    document.getElementById('search-table').innerHTML = data.length ? buildTable(data.slice(0, 200), cols) : '<p style="color:var(--text-dim);padding:20px">未找到匹配数据</p>';
  } catch (e) { toast(e.message, 'error'); document.getElementById('search-table').innerHTML = ''; }
}

/* ── Export ──────────────────────────────────────────────────────────────── */
async function previewExport() {
  const keyword   = document.getElementById('export-keyword')?.value || '';
  const category  = document.getElementById('export-category')?.value || '';
  const startDate = document.getElementById('export-start')?.value || '';
  const endDate   = document.getElementById('export-end')?.value || '';
  S.exportParams = { keyword, category, start_date: startDate, end_date: endDate };
  const params = new URLSearchParams(S.exportParams);
  try {
    const data = await api(`/api/search?${params}`);
    if (!data) return;
    const card = document.getElementById('export-preview-card');
    card.style.display = 'block';
    document.getElementById('export-info').innerHTML = `共 <strong>${data.length}</strong> 条记录（预览前50条）`;
    const cols = [
      { key: 'product_name', label: '商品名称' },
      { key: 'hot_value', label: '热度值', num: true },
      { key: 'sales_volume', label: '销量', num: true },
      { key: 'price', label: '价格(元)', num: true },
      { key: 'category', label: '品类' },
      { key: 'fetch_time', label: '抓取时间' },
    ];
    document.getElementById('export-table').innerHTML = buildTable(data.slice(0, 50), cols);
  } catch (e) { toast(e.message, 'error'); }
}

function doExport(fmt) {
  const params = new URLSearchParams({ ...S.exportParams, token: S.token });
  const url = `/api/export/${fmt}?${params}`;
  const a = document.createElement('a');
  a.href = url;
  a.setAttribute('Authorization', `Bearer ${S.token}`);
  // Use fetch for proper auth header
  fetch(url, { headers: { Authorization: `Bearer ${S.token}` } })
    .then(r => r.blob())
    .then(blob => {
      const burl = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = burl;
      a.download = `douyin_hot.${fmt}`;
      a.click();
      URL.revokeObjectURL(burl);
      toast(`${fmt.toUpperCase()} 已下载`, 'success');
    }).catch(e => toast(e.message, 'error'));
}

/* ── Settings ────────────────────────────────────────────────────────────── */
async function loadSettings() {
  try {
    const [status, logs] = await Promise.all([
      api('/api/system/status'),
      api('/api/system/logs'),
    ]);
    if (status) {
      const badge = document.getElementById('sched-status');
      const btn   = document.getElementById('sched-toggle-btn');
      badge.textContent = status.running ? '运行中' : '已停止';
      badge.className   = `badge ${status.running ? 'badge-on' : 'badge-off'}`;
      btn.textContent   = status.running ? '⏹ 停止任务' : '▶ 启动任务';
      document.getElementById('sched-next').textContent  = status.next_run || '—';
      document.getElementById('sched-total').textContent = (status.total_records || 0).toLocaleString();
    }
    if (logs) {
      const cols = [
        { key: 'created_at', label: '时间' },
        { key: 'status', label: '状态', status: true },
        { key: 'records_fetched', label: '记录数', num: true },
        { key: 'message', label: '消息' },
      ];
      document.getElementById('logs-table').innerHTML = buildTable(logs, cols);
    }
  } catch (e) { toast(e.message, 'error'); }
}

async function triggerFetch() {
  toast('正在抓取数据...', 'info');
  try {
    await api('/api/system/trigger', { method: 'POST' });
    toast('数据抓取完成！', 'success');
    loadSettings();
  } catch (e) { toast(e.message, 'error'); }
}

let _schedRunning = false;
async function toggleScheduler() {
  const btn = document.getElementById('sched-toggle-btn');
  try {
    const status = await api('/api/system/status');
    if (status.running) {
      await api('/api/system/scheduler/stop', { method: 'POST' });
      toast('调度器已停止', 'info');
    } else {
      await api('/api/system/scheduler/start', { method: 'POST' });
      toast('调度器已启动', 'success');
    }
    loadSettings();
  } catch (e) { toast(e.message, 'error'); }
}

async function changePassword(e) {
  e.preventDefault();
  const oldPw = document.getElementById('old-pw').value;
  const newPw = document.getElementById('new-pw').value;
  const conPw = document.getElementById('confirm-pw').value;
  if (newPw !== conPw) { toast('两次密码不一致', 'error'); return; }
  try {
    await api('/api/user/change-password', { method: 'POST', body: JSON.stringify({ old_password: oldPw, new_password: newPw }) });
    toast('密码修改成功', 'success');
    e.target.reset();
  } catch (err) { toast(err.message, 'error'); }
}

async function addUser(e) {
  e.preventDefault();
  try {
    await api('/api/user/add', { method: 'POST', body: JSON.stringify({
      username: document.getElementById('new-username').value,
      password: document.getElementById('new-user-pw').value,
    }) });
    toast('用户创建成功', 'success');
    e.target.reset();
  } catch (err) { toast(err.message, 'error'); }
}

/* ── Table builder ───────────────────────────────────────────────────────── */
function buildTable(data, cols) {
  if (!data?.length) return '<p style="color:var(--text-dim);padding:20px 0">暂无数据</p>';
  const thead = `<thead><tr>${cols.map(c => `<th>${c.label}</th>`).join('')}</tr></thead>`;
  const rows = data.map(row => {
    const cells = cols.map(c => {
      const val = row[c.key];
      if (c.badge) return `<td><span class="badge-hot badge-${val}">${val || '—'}</span></td>`;
      if (c.status) {
        const cls = val === 'success' ? 'badge-on' : 'badge-off';
        return `<td><span class="badge ${cls}">${val}</span></td>`;
      }
      if (c.change) {
        const n = Number(val);
        const color = n > 0 ? 'var(--green)' : n < 0 ? 'var(--pink)' : 'var(--text-dim)';
        const txt = n > 0 ? `↑${n}` : n < 0 ? `↓${Math.abs(n)}` : '—';
        return `<td style="color:${color};font-weight:600">${txt}</td>`;
      }
      if (c.num) return `<td class="td-num">${Number(val)?.toLocaleString() || val || '—'}</td>`;
      return `<td>${val ?? '—'}</td>`;
    }).join('');
    return `<tr>${cells}</tr>`;
  }).join('');
  return `<table><${thead}<tbody>${rows}</tbody></table>`;
}

/* ── Utils ───────────────────────────────────────────────────────────────── */
function animateNum(id, target) {
  const el = document.getElementById(id);
  if (!el || isNaN(target)) return;
  const start = 0, dur = 1200, t0 = performance.now();
  function tick(t) {
    const p = Math.min((t - t0) / dur, 1);
    const ease = 1 - Math.pow(1 - p, 3);
    el.textContent = Math.round(ease * target).toLocaleString();
    if (p < 1) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

let _toastTimer;
function toast(msg, type = 'success') {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.className = `toast ${type} show`;
  clearTimeout(_toastTimer);
  _toastTimer = setTimeout(() => el.classList.remove('show'), 3000);
}

/* ── Predict ─────────────────────────────────────────────────────────────── */
async function loadPredict() {
  const names = await api('/api/products/names').catch(() => []) || [];
  const sel = document.getElementById('predict-product');
  if (!sel) return;
  sel.innerHTML = names.map(n => `<option value="${n}">${n}</option>`).join('');
  if (names.length) runPredict();
}

async function runPredict() {
  const product = document.getElementById('predict-product')?.value;
  const days    = document.getElementById('predict-days')?.value || 7;
  if (!product) return;
  const c = getOrInitChart('chart-predict');
  if (!c) return;
  c.showLoading({ text: '预测中...', color: '#7b2fff', textColor: '#c8d8f0', maskColor: 'rgba(5,13,31,0.85)' });
  try {
    const data = await api(`/api/predict/trend?product=${encodeURIComponent(product)}&days=${days}`);
    c.hideLoading();
    if (!data || data.error) { toast(data?.error || '预测失败', 'error'); return; }

    document.getElementById('predict-kpis').style.display = 'block';
    document.getElementById('predict-method').textContent = data.method || '—';
    const peak = Math.max(...(data.forecast || []).map(d => d.value));
    document.getElementById('predict-peak').textContent = peak.toLocaleString();
    const tp = data.trend_pct;
    const tEl = document.getElementById('predict-trend-val');
    tEl.textContent = `${tp > 0 ? '↑' : tp < 0 ? '↓' : '→'} ${Math.abs(tp)}%`;
    tEl.style.color = tp > 0 ? 'var(--green)' : tp < 0 ? 'var(--pink)' : 'var(--text)';

    renderPredictionChart(data);
  } catch (e) { c.hideLoading(); toast(e.message, 'error'); }
}

function renderPredictionChart(data) {
  const c = getOrInitChart('chart-predict');
  if (!c) return;
  const histData = data.historical.map(d => [d.date, d.value]);
  const foreData = data.forecast.map(d => [d.date, d.value]);
  // CI band: stack(ci_lower base + range fill)
  const ciLow  = data.ci_lower.map(d => [d.date, d.value]);
  const ciRange = data.ci_upper.map((d, i) => [d.date, Math.max(0, d.value - data.ci_lower[i].value)]);

  c.setOption({
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(5,13,31,0.9)',
      borderColor: 'rgba(123,47,255,0.35)',
      textStyle: { color: CHART_TEXT },
      formatter: params => {
        let s = `<b>${params[0]?.axisValue}</b><br/>`;
        params.forEach(p => {
          if (['历史热度','预测热度'].includes(p.seriesName))
            s += `<span style="color:${p.color}">● ${p.seriesName}：${(p.value[1]||0).toLocaleString()}</span><br/>`;
        });
        return s;
      },
    },
    legend: { data: ['历史热度','预测热度'], top: 0, textStyle: { color: CHART_TEXT } },
    grid: { left: 16, right: 20, top: 40, bottom: 10, containLabel: true },
    xAxis: {
      type: 'time',
      axisLine: { lineStyle: { color: CHART_AXIS } },
      axisLabel: { color: CHART_TEXT },
      splitLine: { lineStyle: { color: CHART_GRID } },
    },
    yAxis: baseValueAxis('热度值'),
    series: [
      {
        name: '历史热度', type: 'line', data: histData, smooth: 0.3,
        lineStyle: { color: COLORS[0], width: 2.5 },
        itemStyle: { color: COLORS[0] }, symbol: 'circle', symbolSize: 5,
        areaStyle: { color: new echarts.graphic.LinearGradient(0,0,0,1,[
          { offset:0, color:'rgba(0,229,255,0.2)' }, { offset:1, color:'rgba(0,229,255,0)' }
        ]) },
      },
      // CI 下界（不可见基准线，用于 stack）
      { name:'CI下界', type:'line', data:ciLow, lineStyle:{opacity:0}, symbol:'none', stack:'ci', tooltip:{show:false} },
      // CI 范围填充
      { name:'CI范围', type:'line', data:ciRange, lineStyle:{opacity:0}, symbol:'none', stack:'ci',
        areaStyle:{ color:'rgba(123,47,255,0.13)' }, tooltip:{show:false} },
      {
        name: '预测热度', type: 'line', data: foreData, smooth: 0.3,
        lineStyle: { color: COLORS[1], width: 2.5, type: 'dashed' },
        itemStyle: { color: COLORS[1] }, symbol: 'emptyCircle', symbolSize: 6,
      },
    ],
  });
}

/* ── WordCloud ────────────────────────────────────────────────────────────── */
async function loadWordCloud() {
  const cat = document.getElementById('wc-category')?.value || '';
  const container = document.getElementById('wordcloud-container');
  if (container) container.innerHTML = '<div class="loading"><div class="spinner"></div></div>';
  try {
    const data = await api(`/api/nlp/wordcloud?category=${encodeURIComponent(cat)}`);
    if (!data) return;
    if (data.image_b64) {
      container.innerHTML = `<img src="data:image/png;base64,${data.image_b64}" alt="词云" style="max-width:100%;border-radius:8px">`;
    } else {
      container.innerHTML = '<p style="color:var(--text-dim)">词云生成失败，请确认已安装 wordcloud 与 jieba</p>';
    }
    if (data.keywords?.length) renderKeywordsChart(data.keywords);
  } catch (e) { toast(e.message, 'error'); }
}

function renderKeywordsChart(keywords) {
  const c = getOrInitChart('chart-keywords');
  if (!c) return;
  const top = keywords.slice(0, 15);
  c.setOption({
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis', axisPointer: { type: 'shadow' },
      backgroundColor: 'rgba(5,13,31,0.9)', borderColor: 'rgba(255,45,120,0.3)',
      textStyle: { color: CHART_TEXT },
    },
    grid: { left: 16, right: 20, top: 10, bottom: 10, containLabel: true },
    xAxis: baseValueAxis('热度权重'),
    yAxis: { ...baseAxis('', top.map(k => k.word).reverse()), inverse: false },
    series: [{
      type: 'bar', data: top.map(k => k.count).reverse(), barMaxWidth: 24,
      itemStyle: {
        color: new echarts.graphic.LinearGradient(1,0,0,0,[
          { offset:0, color:'#ff2d78' }, { offset:1, color:'#330055' }
        ]),
        borderRadius: [0,4,4,0],
      },
      label: { show: true, position: 'right', color: CHART_TEXT, fontSize: 11,
        formatter: p => p.value >= 1e6 ? (p.value/1e6).toFixed(1)+'M' : (p.value/1e3).toFixed(0)+'K' },
    }],
  });
}

/* ── Warehouse ────────────────────────────────────────────────────────────── */
async function loadWarehouse() {
  try {
    const stats = await api('/api/warehouse/stats');
    if (stats) {
      document.getElementById('dw-ods-count').textContent = (stats.ods || 0).toLocaleString() + ' 条';
      document.getElementById('dw-dwd-count').textContent = (stats.dwd || 0).toLocaleString() + ' 条';
      document.getElementById('dw-dws-count').textContent = (stats.dws || 0).toLocaleString() + ' 条';
      document.getElementById('dw-ads-count').textContent = (stats.ads || 0).toLocaleString() + ' 条';
    }
    showLayer('ods', document.querySelector('.layer-tab'));
  } catch (e) { toast(e.message, 'error'); }
}

async function showLayer(layer, btn) {
  document.querySelectorAll('.layer-tab').forEach(t => t.classList.remove('active'));
  btn?.classList.add('active');
  const container = document.getElementById('layer-table');
  container.innerHTML = '<div class="loading"><div class="spinner"></div></div>';
  try {
    const data = await api(`/api/warehouse/layer/${layer}`);
    if (!data?.length) {
      container.innerHTML = '<p style="color:var(--text-dim);padding:20px">暂无数据，请先运行 ETL 管道</p>';
      return;
    }
    const numFields = new Set(['hot_value','sales_volume','avg_hot_value','max_hot_value',
      'min_hot_value','total_sales','avg_price','hot_rank','sales_rank','product_count','stat_hour','id']);
    const cols = Object.keys(data[0]).map(k => ({ key: k, label: k, num: numFields.has(k) }));
    container.innerHTML = buildTable(data.slice(0, 50), cols);
  } catch (e) { toast(e.message, 'error'); }
}

async function runETL() {
  toast('正在运行 ETL 管道...', 'info');
  try {
    const r = await api('/api/warehouse/etl', { method: 'POST' });
    toast(r.message || 'ETL 完成', 'success');
    loadWarehouse();
  } catch (e) { toast(e.message, 'error'); }
}

/* ── Init ────────────────────────────────────────────────────────────────── */
initLoginCanvas();
if (S.token) {
  showApp();
}
