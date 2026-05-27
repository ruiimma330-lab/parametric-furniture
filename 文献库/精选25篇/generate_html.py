"""
将 精选25篇 markdown 文件转换为带侧边栏导航的单一 HTML 阅读页面。
"""
import re
from pathlib import Path

SRC_DIR = Path(r"D:\Claude project\lunwen kecheng\文献库\精选25篇")
OUTPUT = SRC_DIR / "精选25篇_阅读页面.html"

# 获取所有论文 md 文件 (排除 README.md 和自身)
files = sorted([f for f in SRC_DIR.glob("*.md") if f.name != "README.md"],
               key=lambda f: f.name[:2])  # 按编号排序

# 适老化专篇 (A01-A04)
aging_dir = SRC_DIR / "适老化专篇"
aging_files = sorted([f for f in aging_dir.glob("A*.md")],
                     key=lambda f: f.name)
files.extend(aging_files)

# 研究计划文档 (R01-R05)
plan_dir = SRC_DIR / "适老化专篇"
PLAN_FILES_MAP = [
    ('R01', '论文题目与摘要草案.md', '论文题目与摘要草案', ''),
    ('R02', '研究计划_详细版.md', '研究计划（详细版）', ''),
    ('R03', '研究计划.md', '研究计划（概览）', ''),
    ('R04', '适老化参数体系框架.md', '适老化参数体系框架', ''),
    ('R05', 'README.md', '适老化专篇 README', ''),
]
plan_files = []
for pid, fname, ptitle, pauthors in PLAN_FILES_MAP:
    fp = plan_dir / fname
    if fp.exists():
        plan_files.append((pid, fp, ptitle, pauthors))

def parse_md(text: str) -> str:
    """将 markdown 文本转换为 HTML，处理本项目的特定格式。"""
    lines = text.split('\n')
    html_lines = []
    i = 0
    in_table = False
    in_code = False
    in_list = False

    def close_table():
        nonlocal in_table
        if in_table:
            html_lines.append('</tbody></table>')
            in_table = False

    def close_list():
        nonlocal in_list
        if in_list:
            html_lines.append('</ul>')
            in_list = False

    def inline_format(s: str) -> str:
        """处理行内格式: bold, italic, inline code, 上标箭头"""
        s = re.sub(r'\*\*\*(.+?)\*\*\*', r'<strong><em>\1</em></strong>', s)
        s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
        s = re.sub(r'(?<!\*)\*([^*\n]+?)\*(?!\*)', r'<em>\1</em>', s)
        s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
        return s

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # 空行
        if not stripped:
            close_table()
            close_list()
            html_lines.append('')
            i += 1
            continue

        # 代码块
        if stripped.startswith('```'):
            if in_code:
                html_lines.append('</code></pre>')
                in_code = False
            else:
                close_table()
                close_list()
                html_lines.append('<pre><code>')
                in_code = True
            i += 1
            continue
        if in_code:
            html_lines.append(line)
            i += 1
            continue

        # 水平线
        if stripped == '---':
            close_table()
            close_list()
            html_lines.append('<hr>')
            i += 1
            continue

        # 标题
        if stripped.startswith('# '):
            close_table()
            close_list()
            h_id = re.sub(r'[^\w一-鿿]', '', stripped[2:40])
            html_lines.append(f'<h1 id="{h_id}">{inline_format(stripped[2:])}</h1>')
            i += 1
            continue
        if stripped.startswith('## '):
            close_table()
            close_list()
            html_lines.append(f'<h2>{inline_format(stripped[3:])}</h2>')
            i += 1
            continue
        if stripped.startswith('### '):
            close_table()
            close_list()
            html_lines.append(f'<h3>{inline_format(stripped[4:])}</h3>')
            i += 1
            continue
        if stripped.startswith('#### '):
            close_table()
            close_list()
            html_lines.append(f'<h4>{inline_format(stripped[5:])}</h4>')
            i += 1
            continue

        # 表格
        if stripped.startswith('|') and stripped.endswith('|'):
            close_list()
            cells = [c.strip() for c in stripped[1:-1].split('|')]
            # 跳过分隔行
            if all(re.match(r'^[-:]+$', c) or c in ('', '---', ':---:', ':---') for c in cells):
                i += 1
                continue
            if not in_table:
                html_lines.append('<table><thead>')
                in_table = 'header'
            if in_table == 'header':
                html_lines.append('<tr>' + ''.join(f'<th>{inline_format(c)}</th>' for c in cells) + '</tr>')
                html_lines.append('</thead><tbody>')
                in_table = 'body'
            else:
                html_lines.append('<tr>' + ''.join(f'<td>{inline_format(c)}</td>' for c in cells) + '</tr>')
            i += 1
            continue

        # 列表项
        if re.match(r'^[-*]\s', stripped):
            close_table()
            content = inline_format(re.sub(r'^[-*]\s+', '', stripped))
            if not in_list:
                html_lines.append('<ul>')
                in_list = True
            html_lines.append(f'<li>{content}</li>')
            i += 1
            continue

        # 带编号的列表 (如 "1. text" 或 "1) text")
        m = re.match(r'^(\d+)[.)]\s+(.+)', stripped)
        if m:
            close_table()
            close_list()
            html_lines.append(f'<p class="numbered"><span class="num">{m.group(1)}.</span> {inline_format(m.group(2))}</p>')
            i += 1
            continue

        # 引用块
        if stripped.startswith('> '):
            close_table()
            close_list()
            html_lines.append(f'<blockquote><p>{inline_format(stripped[2:])}</p></blockquote>')
            i += 1
            continue

        # 普通段落
        close_table()
        close_list()
        html_lines.append(f'<p>{inline_format(stripped)}</p>')
        i += 1

    close_table()
    close_list()
    if in_code:
        html_lines.append('</code></pre>')
    return '\n'.join(html_lines)


def get_paper_meta(text: str, filename: str) -> dict:
    """从 markdown 文本中提取论文元数据。"""
    lines = text.split('\n')
    title = ''
    authors = ''
    for line in lines:
        if line.startswith('# '):
            title = line[2:].strip()
        elif line.startswith('**') and '·' in line:
            authors = re.sub(r'\*\*', '', line).strip()
            break
    # 从文件名提取编号: 01_E02_xxx.md → 01; A01_Yuan_xxx.md → A01
    m = re.match(r'([A-Z]?\d+)_', filename)
    num = m.group(1) if m else '99'
    return {'title': title, 'authors': authors, 'num': num}


def get_paper_body(text: str) -> str:
    """获取标题行之后的内容（用于侧边栏摘要）。"""
    lines = text.split('\n')
    body_start = 0
    for i, line in enumerate(lines):
        if line.strip() == '---' and i > 2:
            body_start = i + 1
            break
    return '\n'.join(lines[body_start:])


# 定义分组
GROUPS = {
    '核心必读': ['01', '02', '03', '04', '05', '06', '07'],
    '方法论支撑': ['08', '09', '10', '11', '12', '13', '14'],
    '制造衔接': ['15', '16', '17', '18', '19', '20'],
    '拓扑优化备选': ['21', '22', '23', '24', '25'],
    '适老化专篇': ['A01', 'A02', 'A03', 'A04', 'A05', 'A06', 'A07', 'A08'],
    '研究计划': ['R01', 'R02', 'R03', 'R04', 'R05'],
}


def get_group(num: str) -> str:
    # 适老化专篇 (A01, A02, ...)
    if num.startswith('A'):
        return '适老化专篇'
    if num.startswith('R'):
        return '研究计划'
    for g, nums in GROUPS.items():
        if num in nums:
            return g
    return '其他'


# ── 读取所有文件 ──
papers = []
for f in files:
    text = f.read_text(encoding='utf-8')
    meta = get_paper_meta(text, f.name)
    meta['body'] = get_paper_body(text)
    meta['html'] = parse_md(meta['body'])
    meta['file'] = f.name
    papers.append(meta)

# ── 处理研究计划文档 ──
for pid, fp, ptitle, pauthors in plan_files:
    text = fp.read_text(encoding='utf-8')
    meta = {'num': pid, 'title': ptitle, 'authors': pauthors}
    meta['body'] = get_paper_body(text)
    meta['html'] = parse_md(meta['body'])
    meta['file'] = fp.name
    papers.append(meta)

# ── 生成 HTML ──
papers_json = []
for p in papers:
    num = p['num']
    papers_json.append({
        'num': num,
        'title': p['title'],
        'authors': p['authors'],
        'group': get_group(num),
        'file': p['file'],
        'html': p['html']
    })

# 按分组组织侧边栏
sidebar_items = []
for gname in ['核心必读', '方法论支撑', '制造衔接', '拓扑优化备选', '适老化专篇', '研究计划']:
    group_papers = [p for p in papers_json if p['group'] == gname]
    sidebar_items.append({'group': gname, 'papers': group_papers})

HTML_TEMPLATE = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>精选25篇 · 参数化生成式家具设计系统文献库</title>
<style>
:root {
  --sidebar-w: 320px;
  --color-bg: #f8f6f2;
  --color-sidebar: #2c2420;
  --color-sidebar-text: #c4b9b0;
  --color-accent: #d4843a;
  --color-text: #332e2a;
  --color-heading: #1a1512;
  --color-table-stripe: #f0ece6;
  --color-table-border: #d5cfc7;
  --color-code-bg: #f0ece6;
  --color-link: #8b5e2f;
  --font-body: "Georgia", "Noto Serif SC", "Source Han Serif SC", "Songti SC", serif;
  --font-mono: "Cascadia Code", "Fira Code", "Consolas", monospace;
  --font-heading: "Georgia", "Noto Serif SC", serif;
}
* { margin:0; padding:0; box-sizing:border-box; }
html, body { height:100%; overflow:hidden; }
body {
  display:flex;
  font-family: var(--font-body);
  font-size: 15px;
  line-height: 1.75;
  color: var(--color-text);
  background: var(--color-bg);
}

/* ── 侧边栏 ── */
#sidebar {
  width: var(--sidebar-w);
  min-width: var(--sidebar-w);
  height: 100vh;
  background: var(--color-sidebar);
  color: var(--color-sidebar-text);
  overflow-y: auto;
  display: flex;
  flex-direction: column;
}
#sidebar h2 {
  color: #e8e0d8;
  font-size: 15px;
  font-weight: 700;
  padding: 20px 20px 14px;
  letter-spacing: 0.04em;
  font-family: var(--font-heading);
}
.sidebar-group-label {
  color: #9a8c7e;
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  padding: 18px 20px 6px;
  font-weight: 600;
  border-top: 1px solid #3d3530;
}
.sidebar-group-label:first-of-type { border-top: none; }
.sidebar-link {
  display: block;
  padding: 7px 20px;
  color: #b8ada2;
  text-decoration: none;
  font-size: 13px;
  line-height: 1.45;
  transition: background 0.15s, color 0.15s;
  cursor: pointer;
  border-left: 3px solid transparent;
}
.sidebar-link:hover {
  background: #3a322e;
  color: #e0d8ce;
}
.sidebar-link.active {
  background: #3d3530;
  color: var(--color-accent);
  border-left-color: var(--color-accent);
}
.sidebar-link .num {
  color: #7a6e62;
  font-size: 11px;
  margin-right: 4px;
  font-family: var(--font-mono);
}
.sidebar-link .short-title {
  display: block;
}

/* ── 搜索框 ── */
#search-box {
  margin: 0 16px 8px;
  padding: 8px 12px;
  border: 1px solid #3d3530;
  border-radius: 4px;
  background: #1f1a17;
  color: #e0d8ce;
  font-size: 13px;
  font-family: var(--font-body);
  outline: none;
}
#search-box::placeholder { color: #6b5f54; }
#search-box:focus { border-color: var(--color-accent); }

/* ── 主内容区 ── */
#main {
  flex: 1;
  height: 100vh;
  overflow-y: auto;
  padding: 40px 48px;
  scroll-behavior: smooth;
}
.paper-pane { display: none; }
.paper-pane.active { display: block; }

/* ── 排版 ── */
.paper-pane h1 { font-size:1.55em; color:var(--color-heading); margin-bottom:0.3em; font-weight:700; line-height:1.3; }
.paper-pane h2 { font-size:1.18em; color:var(--color-heading); margin:2em 0 0.5em; padding-bottom:4px; border-bottom:1px solid #d5cfc7; font-weight:700; }
.paper-pane h3 { font-size:1.05em; color:#4a3f35; margin:1.4em 0 0.4em; font-weight:600; }
.paper-pane h4 { font-size:0.95em; color:#5a4e42; margin:1em 0 0.3em; font-weight:600; }
.paper-pane p { margin:0.6em 0; }
.paper-pane blockquote {
  margin: 1em 0; padding: 10px 18px;
  background: #f3efe8; border-left: 4px solid var(--color-accent);
  color: #5a4e42; font-style: italic;
}
.paper-pane blockquote p { margin:0; }
.paper-pane hr { border:none; border-top:1px solid #d5cfc7; margin:1.5em 0; }
.paper-pane ul { margin:0.5em 0; padding-left:1.5em; }
.paper-pane li { margin:0.15em 0; }
.paper-pane code {
  background: var(--color-code-bg); padding:1px 6px; border-radius:3px;
  font-family: var(--font-mono); font-size:0.88em;
}
.paper-pane pre {
  background: #f0ece6; padding:14px 18px; border-radius:4px;
  overflow-x:auto; font-family:var(--font-mono); font-size:0.82em;
  line-height:1.55; margin:0.8em 0;
}
.paper-pane pre code { background:none; padding:0; }

/* ── 表格 ── */
.paper-pane table {
  width:100%; border-collapse:collapse; margin:0.8em 0;
  font-size:0.9em;
}
.paper-pane th {
  background: #e5ded3; color: #3a3028; padding:8px 12px;
  text-align:left; font-weight:600; border:1px solid var(--color-table-border);
}
.paper-pane td {
  padding:7px 12px; border:1px solid var(--color-table-border);
}
.paper-pane tbody tr:nth-child(even) { background: var(--color-table-stripe); }

.paper-pane .numbered { margin:0.3em 0; padding-left:1em; }
.paper-pane .numbered .num { color:var(--color-accent); font-weight:600; margin-right:4px; }

/* ── 响应式 ── */
@media (max-width: 768px) {
  #sidebar { width:240px; min-width:240px; }
  #main { padding:24px 20px; }
}
</style>
</head>
<body>

<aside id="sidebar">
  <h2>📚 精选25篇</h2>
  <input type="text" id="search-box" placeholder="搜索论文标题或作者..." oninput="filterSidebar()">
  __SIDEBAR__
</aside>

<main id="main">
  __CONTENT__
</main>

<script>
const papers = __PAPERS_JSON__;

// 显示指定论文
function showPaper(id) {
  document.querySelectorAll('.paper-pane').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.sidebar-link').forEach(l => l.classList.remove('active'));
  const pane = document.getElementById('paper-' + id);
  const link = document.getElementById('link-' + id);
  if (pane) pane.classList.add('active');
  if (link) {
    link.classList.add('active');
    link.scrollIntoView({block:'nearest', behavior:'smooth'});
  }
  document.getElementById('main').scrollTop = 0;
  // 更新 URL hash
  window.location.hash = id;
}

// 侧边栏搜索过滤
function filterSidebar() {
  const q = document.getElementById('search-box').value.toLowerCase();
  document.querySelectorAll('.sidebar-link').forEach(link => {
    const text = link.textContent.toLowerCase();
    link.style.display = text.includes(q) ? '' : 'none';
  });
  document.querySelectorAll('.sidebar-group-label').forEach(label => {
    let hasVisible = false;
    let el = label.nextElementSibling;
    while (el && el.classList.contains('sidebar-link')) {
      if (el.style.display !== 'none') hasVisible = true;
      el = el.nextElementSibling;
    }
    label.style.display = hasVisible ? '' : 'none';
  });
}

// 页面加载时恢复 hash 或显示第一篇
(function() {
  const hash = window.location.hash.slice(1);
  if (hash && document.getElementById('paper-' + hash)) {
    showPaper(hash);
  } else {
    showPaper(papers[0].num);
  }
})();
</script>
</body>
</html>
'''


def build_sidebar():
    parts = []
    for item in sidebar_items:
        parts.append(f'<div class="sidebar-group-label">{item["group"]}</div>')
        for p in item['papers']:
            short = p['title'].split('：')[0].split(':')[0]
            # 截短显示名
            m = re.match(r'^[A-Z]\d+\s*[|｜]\s*(.+)$', short)
            if m:
                short = m.group(1)
            if len(short) > 28:
                short = short[:26] + '…'
            parts.append(
                f'<a class="sidebar-link" id="link-{p["num"]}" onclick="showPaper(\'{p["num"]}\')">'
                f'<span class="num">#{p["num"]}</span>'
                f'<span class="short-title">{short}</span>'
                f'</a>'
            )
    return '\n'.join(parts)


def build_content():
    parts = []
    for p in papers_json:
        parts.append(f'<div class="paper-pane" id="paper-{p["num"]}">')
        parts.append(f'<h1>{p["title"]}</h1>')
        parts.append(f'<p><strong>{p["authors"]}</strong></p>')
        parts.append(p['html'])
        parts.append('</div>')
    return '\n'.join(parts)


html = HTML_TEMPLATE.replace('__SIDEBAR__', build_sidebar())
html = html.replace('__CONTENT__', build_content())

# 把 papers_json 嵌入为 JS 变量
import json
html = html.replace('__PAPERS_JSON__', json.dumps(papers_json, ensure_ascii=False))

OUTPUT.write_text(html, encoding='utf-8')
info = f'Done: {OUTPUT}\n  Papers: {len(papers)}, Files: {len(files)}\n  Size: {OUTPUT.stat().st_size / 1024:.0f} KB'
print(info)
# Also write UTF-8 safe output to a temp file
import sys
with open(OUTPUT.parent / '_build_log.txt', 'w', encoding='utf-8') as f:
    f.write(info)
