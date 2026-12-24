#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
從 docs/*.md 產生 pages/*.html。
用法：python3 build.py
需求：pip install markdown
"""
import os
import re
import json
import html
import subprocess
import markdown
from markdown.extensions.toc import slugify_unicode

ROOT = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(ROOT, "docs")
PAGES = os.path.join(ROOT, "pages")
SITE_URL = "https://wayhong0928.github.io/ai-agent-notes/"
REPO_URL = "https://github.com/wayhong0928/ai-agent-notes"

# (檔名, 標題, 一句話說明)
NAV = [
    ("AI Agent 原理", [
        ("agent-basics", "AI Agent 怎麼運作", "代理迴圈、上下文視窗，以及為什麼動手前要先 commit"),
        ("extensions", "SKILL、Plugin、MCP 與 Subagent", "六種擴充機制各自解決什麼問題、常見誤用"),
        ("harness", "把 AI 代理的工作環境設計得可靠", "官方 harness 原則、驗證分級、多代理成本"),
        ("mcp", "MCP 入門與實戰", "MCP 是什麼、scope 怎麼選、安裝前看什麼、Windows 踩坑實錄"),
        ("tools-catalog", "裝第三方工具前怎麼看", "審查 SKILL、plugin、MCP 的步驟，和實際踩過的坑"),
    ]),
    ("實戰協作", [
        ("claude-codex", "Claude Code + Codex 協作", "為什麼要兩個 agent 分工、怎麼分、踩過的坑"),
        ("skill-build", "把教材做成 SKILL", "安裝版與手動版的實作紀錄"),
        ("claude-code-obsidian", "Claude Code 接上 Obsidian", "直接開 vault 資料夾，再用官方 CLI 補改名和搬檔"),
    ]),
    ("軟體開發流程 SDLC", [
        ("sdlc-traditional", "SDLC 與流程模型", "瀑布式、V 模型、螺旋模型、敏捷式各階段在做什麼"),
        ("dev-practices", "開發實踐：TDD、BDD、DDD 與 SDD", "寫程式時的具體方法，以及它們和 AI 代理怎麼搭配"),
        ("sdlc-ai-agent", "AI 代理時代的 SDLC", "規格、計畫、實作、驗證、交付各階段的 AI 分工"),
    ]),
    ("設定與隔離", [
        ("official-config", "Claude Code 設定總覽", "CLAUDE.md 放在哪、怎麼寫，沒照做時怎麼查"),
        ("session-handoff", "跨 session 接力：session_log", "讓下一個對話接得上進度"),
        ("wsl2-isolation", "WSL2 當隔離環境", "WSL2 跟 Windows 的邊界、實驗用 distro、備份與還原"),
    ]),
    ("關於", [
        ("about", "關於這個網站", "定位與更新紀錄"),
    ]),
]

# 2026-12 縮站時刪掉的頁。舊網址仍產生一頁，轉到對題的官方文件。
# 轉址頁不在 NAV 裡，所以不會進導覽、assets/index.json 和閱讀追蹤。
# slug: (原標題, 官方文件名稱, 官方文件網址)
REDIRECTS = {
    "tools-compare": ("AI 介面比較總表", "Claude Code 官方文件的介面比較", "https://code.claude.com/docs/en/platforms"),
    "free-tier": ("免付費區", "Claude 官方方案頁", "https://claude.com/pricing"),
    "paid-tier": ("付費區", "Claude 官方方案頁", "https://claude.com/pricing"),
    "projects": ("Projects 功能", "Claude 說明中心的 Projects 介紹", "https://support.claude.com/en/articles/9517075-what-are-projects"),
    "claude-code-cowork": ("Claude Code + Cowork 並用", "Claude 說明中心的 Cowork 入門", "https://support.claude.com/en/articles/13345190-get-started-with-claude-cowork"),
    "agent-sandbox": ("Coding agent 沙箱：Claude Code 與 Codex", "Claude Code 官方文件的沙箱說明", "https://code.claude.com/docs/en/sandboxing"),
    "commands-cheatsheet": ("新手指令速查", "Claude Code 官方文件的指令清單", "https://code.claude.com/docs/en/commands"),
    "checkpoints-rewind": ("Checkpoints 與 /rewind：哪些能復原、哪些不能", "Claude Code 官方文件的 Checkpointing", "https://code.claude.com/docs/en/checkpointing"),
    "hooks-subagents": ("Hooks 與 Subagent 設定", "Claude Code 官方文件的 hooks 指南", "https://code.claude.com/docs/en/hooks-guide"),
    "subagent": ("Subagent 入門與實戰", "Claude Code 官方文件的 subagent 說明", "https://code.claude.com/docs/en/sub-agents"),
    "mods": ("Mods：在 Claude Code 裡加自己的功能", "Claude Code 官方文件的 mods 總覽", "https://code.claude.com/docs/en/plugins/mods/overview"),
}

SLUG_TITLE = {}
FLAT = []
for _sec, items in NAV:
    for slug, title, desc in items:
        SLUG_TITLE[slug] = title
        FLAT.append((slug, title, desc))


_UPDATED_CACHE = {}


def source_updated(src):
    """取得來源檔最後一次 Git 提交的 Unix 時間戳。

    未安裝 Git、指令失敗或檔案尚無提交紀錄時，改用檔案的
    mtime。結果會在單次建置期間快取，避免每次產生側欄都重複查詢。
    """
    if src in _UPDATED_CACHE:
        return _UPDATED_CACHE[src]

    rel = os.path.relpath(src, ROOT).replace(os.sep, "/")
    updated = None
    try:
        result = subprocess.run(
            ["git", "log", "-1", "--format=%ct", "--", rel],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
        value = result.stdout.strip()
        if result.returncode == 0 and value.isdigit():
            updated = int(value)
    except (OSError, subprocess.TimeoutExpired):
        pass

    if updated is None:
        updated = int(os.stat(src).st_mtime)
    _UPDATED_CACHE[src] = updated
    return updated


def nav_html(active, prefix=""):
    out = ['<nav class="sidenav" id="sidenav" aria-label="全站導覽">']
    out.append(f'<a class="brand" href="{prefix}index.html"><span class="brand-mark">◈</span>'
               f'<span class="brand-text">AI Agent</span></a>')
    out.append('<div class="navsearch"><input type="search" id="navfilter" '
               'placeholder="篩選頁面…" aria-label="篩選頁面"></div>')
    out.append(f'<a class="navread" href="{prefix}reading.html">閱讀追蹤</a>')
    for sec, items in NAV:
        out.append(f'<div class="navsec"><h2>{sec}</h2><ul>')
        for slug, title, _d in items:
            cls = ' class="active"' if slug == active else ""
            updated = source_updated(os.path.join(DOCS, slug + ".md"))
            out.append(f'<li{cls}><a href="{prefix}pages/{slug}.html" '
                       f'data-title="{title}" data-slug="{slug}" '
                       f'data-updated="{updated}">{title}</a></li>')
        out.append("</ul></div>")
    out.append("</nav>")
    return "\n".join(out)


TEMPLATE = """<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}｜AI Agent 筆記</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canonical}">
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>&#128218;</text></svg>">
<link rel="stylesheet" href="../assets/style.css">
<link rel="stylesheet" href="../assets/diagram.css">
</head>
<body>
<a class="skip" href="#main">跳到主要內容</a>
<button class="navtoggle" id="navtoggle" aria-label="開啟導覽">☰</button>
{nav}
<div class="wrap">
<main id="main">
<p class="crumb"><a href="../index.html">首頁</a> ／ {section}</p>
<div class="admonition warning"><p class="admonition-title">這個站已停止定期更新</p><p>方案、版本、指令和設定可能已經改了，照著做之前先看官方文件。</p></div>
<article class="doc" data-updated="{updated}">
{body}
</article>
<nav class="pager">{pager}</nav>
<footer class="foot">
<p>這是個人整理筆記，不是官方文件；工具與方案變動很快，請以官方最新說明為準。</p>
<p><a href="../pages/about.html">關於這個網站</a>　·　<a href="{repo}">GitHub</a></p>
</footer>
</main>
<aside class="toc" id="toc"><h2>本頁目錄</h2>{toc}</aside>
</div>
<script src="../assets/site.js"></script>
{legacy}</body>
</html>
"""


SEC_DESC = {
    "AI Agent 原理": "代理怎麼運作、擴充機制是什麼、裝工具前要看什麼",
    "實戰協作": "多個 AI 工具怎麼分工，以及實際做過的紀錄",
    "軟體開發流程 SDLC": "傳統開發流程，以及 AI 代理加入後的變化",
    "設定與隔離": "說明檔怎麼寫、進度怎麼交接、環境怎麼隔開",
    "關於": "網站定位與更新紀錄",
}

REDIRECT_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}（已移除）｜AI Agent 筆記</title>
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url={url}">
<link rel="canonical" href="{url}">
<link rel="stylesheet" href="../assets/style.css">
</head>
<body>
<main id="main">
<p>「{title}」這一頁已經移除。沒有自動跳轉的話，請點<a href="{url}">{name}</a>。</p>
<p><a href="../index.html">回 AI Agent 筆記首頁</a></p>
</main>
</body>
</html>
"""

INDEX_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI Agent 筆記</title>
<meta name="description" content="Claude、Codex 與 AI 代理工具的整理筆記">
<link rel="canonical" href="{site_url}">
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>&#128218;</text></svg>">
<link rel="stylesheet" href="assets/style.css">
<link rel="stylesheet" href="assets/diagram.css">
<link rel="stylesheet" href="assets/family.css">
</head>
<body>
<a class="skip" href="#main">跳到主要內容</a>
<button class="navtoggle" id="navtoggle" aria-label="開啟導覽">☰</button>
{nav}
<div class="wrap solo">
<main id="main">

<header class="hero">
<h1>AI Agent 筆記</h1>
<p><strong>開始用 Claude Code、Codex 這類 AI 代理工具之前，先弄懂它怎麼運作、怎麼設定，以及哪些事要自己把關。</strong></p>
<p>Claude、Codex 與 AI 代理工具的整理筆記</p>
<p>本站已不再定期更新，各頁開頭寫有查證日期。工具與方案請以官方最新說明為準。</p>
</header>

{loop_fig}

<section class="fam fam-pains" aria-labelledby="fam-pains-h">
<h2 id="fam-pains-h">你是不是卡在這裡</h2>
<div class="fam-pain-grid">
<div class="fam-pain"><b>不知道該用哪一個</b><q>網頁版、桌面版、終端機版差在哪？要不要付錢？</q><p>這些會一直改，直接看官方的介面比較和方案頁。</p><p class="fam-go"><a href="https://code.claude.com/docs/en/platforms">官方介面比較</a><a href="https://claude.com/pricing">官方方案頁</a></p></div>
<div class="fam-pain"><b>每次開新對話都要重講一次</b><q>上次做到哪，能不能讓它自己記得？</q><p>先看 session_log 加 SessionStart hook 的接力做法，要直接套用就裝工作流 template。</p><p class="fam-go"><a href="pages/session-handoff.html">跨 session 接力</a><a href="https://wayhong0928.github.io/claude-workflow-template/">Claude Code 工作流 template</a></p></div>
<div class="fam-pain"><b>怕它改壞檔案</b><q>讓 AI 代理動我的電腦，出事了怎麼退回？</q><p>先看哪些改動 /rewind 退不回去、為什麼動手前要先 commit，再看怎麼用 WSL2 把它隔開。</p><p class="fam-go"><a href="pages/agent-basics.html#動手前先-commitrewind-有些改動退不回去">動手前先 commit</a><a href="pages/wsl2-isolation.html">WSL2 當隔離環境</a></p></div>
</div>
</section>

<section class="fam fam-install" aria-labelledby="fam-install-h">
<h2 id="fam-install-h">怎麼開始</h2>
<div class="fam-box">
<p>本站不用安裝，直接讀。還沒裝過 Claude Code 或 Codex，先照論文指南的<a href="https://wayhong0928.github.io/mis-thesis-guide/pages/ai-quickstart-agent.html">一小時上手</a>裝好，再回來從<a href="pages/agent-basics.html">AI Agent 怎麼運作</a>讀起，要寫說明檔時看<a href="pages/official-config.html">Claude Code 設定總覽</a>。</p>
</div>
</section>

<div class="notice">
<b>閱讀前請先注意</b>
<p>這是個人整理筆記，不是官方文件；工具與方案變動很快，請以官方最新說明為準。</p>
</div>

<div class="homesearch">
<input type="search" id="homefilter" placeholder="搜尋主題…（例如：Codex、MCP、Hooks）" aria-label="搜尋主題">
</div>

{sections}

<!-- family:cards:start -->
<div class="fam fam-cards" role="region" aria-labelledby="fam-cards-h">
<h2 id="fam-cards-h">同一套的工具</h2>
<div class="fam-grid">
<a class="fam-card" href="https://wayhong0928.github.io/mis-thesis-guide/"><small>網站</small><b>論文指南</b><span>研究方法、論文寫作和口試，每一站該怎麼做的說明。</span></a>
<a class="fam-card" href="https://github.com/wayhong0928/mis-thesis-skills"><small>Claude Code 外掛</small><b>thesis-toolkit</b><span>幫你收斂題目、檢查研究問題的 SKILL。</span></a>
<a class="fam-card" href="https://wayhong0928.github.io/thesis-notes-template/"><small>Obsidian 範本</small><b>論文筆記庫範本</b><span>文獻筆記、構念卡和假說推導放在同一個筆記庫，寫第二、三章時直接取材。</span></a>
<a class="fam-card" href="https://wayhong0928.github.io/md-to-slides/"><small>簡報工具</small><b>md-to-slides</b><span>用 Markdown 寫簡報，挑場合和主題就有一份範例可以改。</span></a>
<a class="fam-card" href="https://wayhong0928.github.io/claude-workflow-template/"><small>Claude Code 設定</small><b>Claude Code 工作流 template</b><span>開場接上次進度，產出交給另一個 agent 驗收，論文跨很多 session 也不會斷。</span></a>
<div class="fam-card fam-here" aria-current="page"><small>網站</small><b>AI Agent 筆記</b><span>Claude、Codex 這類 AI 代理工具的概念、設定和協作方式。</span><em class="fam-tag">你在這裡</em></div>
</div>
</div>
<script src="assets/family.js" defer></script>
<!-- family:cards:end -->

<footer class="foot">
<p>這是個人整理筆記，不是官方文件；工具與方案變動很快，請以官方最新說明為準。</p>
<p><a href="pages/about.html">關於這個網站</a>　·　<a href="{repo}">GitHub</a></p>
</footer>

</main>
</div>
<script src="assets/site.js"></script>
</body>
</html>
"""


def build_redirects():
    """刪掉的頁各產生一頁轉址，舊網址不會變成 404。"""
    for slug, (title, name, url) in REDIRECTS.items():
        out = REDIRECT_TEMPLATE.format(title=html.escape(title), name=html.escape(name),
                                       url=html.escape(url, quote=True))
        with open(os.path.join(PAGES, slug + ".html"), "w", encoding="utf-8") as f:
            f.write(out)
        print("  ✓ %s.html（轉址到 %s）" % (slug, url))


def build_index():
    parts = []
    for i, (sec, items) in enumerate(NAV, start=1):
        cards = []
        for slug, title, desc in items:
            cards.append(f'<a class="card" href="pages/{slug}.html">'
                         f'<h3>{title}</h3><p>{desc}</p></a>')
        parts.append(
            f'<section class="mapsec"><h2>{sec}</h2>'
            f'<p class="secdesc">{SEC_DESC.get(sec, "")}</p>'
            f'<div class="cards">{"".join(cards)}</div></section>')
    out = INDEX_TEMPLATE.format(nav=nav_html(None, prefix=""), loop_fig=loop_figure(), sections="\n".join(parts),
                                site_url=SITE_URL, repo=REPO_URL)
    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8") as f:
        f.write(out)
    print("  ✓ index.html")


def section_of(slug):
    for sec, items in NAV:
        for s, _t, _d in items:
            if s == slug:
                return sec
    return ""


# 2026-10 錨點改由標題文字決定（slugify_unicode）。舊網址 #_5 這類自動編號錨點
# 靠 reports/anchor-map.json 的對照，在每頁內嵌一小段 JS 轉到新錨點。
ANCHOR_MAP = os.path.join(ROOT, "reports", "anchor-map.json")


def legacy_anchor_script(slug, body):
    if not os.path.exists(ANCHOR_MAP):
        return ""
    rows = json.load(open(ANCHOR_MAP, encoding="utf-8")).get(slug, [])
    ids = set(re.findall(r'\sid="([^"]*)"', body))
    m = {}
    for r in rows:
        if r["old"] == r["new"] or r["old"] in ids:
            continue
        if r["new"] not in ids:
            print("  ! %s：舊錨點 #%s 的對照目標 #%s 已不存在（標題改過？）" % (slug, r["old"], r["new"]))
            continue
        m[r["old"]] = r["new"]
    if not m:
        return ""
    data = json.dumps(m, ensure_ascii=False, separators=(",", ":"))
    return ("<script>(function(){var m=%s;function f(){var h=decodeURIComponent(location.hash.slice(1));"
            "if(h&&m[h]&&!document.getElementById(h)){var n=m[h];history.replaceState(null,\"\",\"#\"+encodeURIComponent(n));"
            "var g=function(){var e=document.getElementById(n);if(e)e.scrollIntoView();};"
            "document.readyState===\"complete\"?g():addEventListener(\"load\",g);}}"
            "f();addEventListener(\"hashchange\",f);})();</script>\n" % data)


def wrap_tables(body):
    """每張表包一層可左右捲動的外框；內容長的欄在表頭加 col-w，樣式給最小寬度，避免擠成一行一兩個字。"""
    def width(cell):
        t = html.unescape(re.sub(r"<[^>]+>", "", cell)).strip()
        return sum(1 if ord(c) > 0x2E7F else .55 for c in t)

    def one(m):
        table = m.group(0)
        rows = [re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, flags=re.S)
                for r in re.findall(r"<tr[^>]*>(.*?)</tr>", table, flags=re.S)]
        wide = {i for r in rows[1:] for i, c in enumerate(r) if width(c) >= 5}
        n = iter(range(len(rows[0]) if rows else 0))
        head, sep, rest = table.partition("</tr>")
        head = re.sub(r"<th(?=[ >])", lambda _: '<th class="col-w"' if next(n) in wide else "<th", head)
        return '<div class="tablewrap">' + head + sep + rest + "</div>"
    return re.sub(r"<table[^>]*>.*?</table>", one, body, flags=re.S)


def build():
    os.makedirs(PAGES, exist_ok=True)
    md = markdown.Markdown(extensions=["extra", "toc", "sane_lists", "admonition"],
                           extension_configs={"toc": {"toc_depth": "2-3",
                                                  "slugify": slugify_unicode}})
    for i, (slug, title, desc) in enumerate(FLAT):
        src = os.path.join(DOCS, slug + ".md")
        if not os.path.exists(src):
            print("  ! 缺少", src)
            continue
        md.reset()
        text = open(src, encoding="utf-8").read()
        # 移除 Markdown 檔開頭的 H1（HTML 由樣板統一呈現）
        text = re.sub(r"\A#\s+.*\n", "", text)
        body = wrap_tables(md.convert(text))
        # 內部連結：docs/*.md → 同目錄的 *.html
        body = re.sub(r'href="(?!https?:|#|\.\./)([A-Za-z0-9\-_]+)\.md(#[^"]*)?"',
                      lambda m: 'href="%s.html%s"' % (m.group(1), m.group(2) or ""), body)
        body = f"<h1>{title}</h1>\n<p class='lede'>{desc}</p>\n" + body
        # 讓 - [ ] 變成可勾選
        body = body.replace("<li>[ ] ", '<li class="chk"><input type="checkbox"> ')
        body = body.replace("<li>[x] ", '<li class="chk"><input type="checkbox" checked> ')
        prev_ = FLAT[i - 1] if i > 0 else None
        next_ = FLAT[i + 1] if i < len(FLAT) - 1 else None
        pager = ""
        if prev_:
            pager += f'<a class="prev" href="{prev_[0]}.html">← {prev_[1]}</a>'
        if next_:
            pager += f'<a class="next" href="{next_[0]}.html">{next_[1]} →</a>'
        toc = md.toc.replace('<div class="toc">', '<div class="toc-body">')
        out = TEMPLATE.format(title=title, desc=html.escape(desc, quote=True),
                              nav=nav_html(slug, prefix="../"), body=body,
                              toc=toc, pager=pager, section=section_of(slug),
                              legacy=legacy_anchor_script(slug, body),
                              updated=source_updated(src), canonical=SITE_URL + "pages/" + slug + ".html",
                              repo=REPO_URL)
        with open(os.path.join(PAGES, slug + ".html"), "w", encoding="utf-8") as f:
            f.write(out)
        print("  ✓", slug + ".html")

    # 給首頁搜尋用的索引
    idx = [{"slug": s, "title": t, "desc": d, "section": section_of(s)} for s, t, d in FLAT]
    with open(os.path.join(ROOT, "assets", "index.json"), "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False, indent=1)


def loop_figure():
    """首頁的迴圈圖直接取用「AI Agent 怎麼運作」那一張，連結改成從首頁算起，圖只維護一份。"""
    with open(os.path.join(DOCS, "agent-basics.md"), encoding="utf-8") as f:
        text = f.read()
    fig = re.search(r'<figure class="diagram">.*?</figure>', text, re.S).group(0)
    fig = re.sub(r'<figcaption>.*?</figcaption>',
                 '<figcaption>AI 代理做事的基本迴圈。橘色是它自己重複跑的部分，完整說明見'
                 '<a href="pages/agent-basics.html">AI Agent 怎麼運作</a>。</figcaption>', fig, flags=re.S)
    fig = re.sub(r'<text [^>]*>↗</text>', '', fig).replace('；標 ↗ 的會打開另一頁。', '。')
    fig = re.sub(r'<a href="#', '<a href="pages/agent-basics.html#', fig)
    return re.sub(r'<a href="(?!pages/)([\w-]+\.html)', r'<a href="pages/\1', fig)


READING_BODY = """
<header class="hero">
<h1>閱讀追蹤</h1>
<p>本站的文章頁都列在下面，讀完一頁就勾起來，沒勾的就是還沒讀的。勾過的頁面之後如果改版，會出現在「讀後有更新」。</p>
</header>

<div id="reading" class="rd" data-site="aan"></div>

<div class="notice">
<b>紀錄存在哪裡</b>
<p>勾選紀錄只存在你這台裝置的這個瀏覽器，不會上傳，別人也看不到。換瀏覽器、換電腦或清除網站資料後就會不見，想保留的話，先匯出成 JSON 檔，需要時再匯入。匯入會跟現有紀錄合併。</p>
<p class="rd-io"><button type="button" id="rd-export">匯出紀錄</button> <button type="button" id="rd-import">匯入紀錄</button><input type="file" id="rd-file" accept="application/json,.json" hidden> <span id="rd-io-msg" role="status"></span></p>
</div>
"""


def build_reading():
    """閱讀追蹤頁：頁框沿用首頁模板，頁面清單由 assets/reading.js 從側邊選單讀出。"""
    head, rest = INDEX_TEMPLATE.split('<main id="main">', 1)
    tail = rest.split('</main>', 1)[1]
    page = head + '<main id="main">\n' + READING_BODY + '\n</main>' + tail
    page = page.replace('{nav}', nav_html(None, prefix=""))
    page = page.replace('{site_url}', SITE_URL + 'reading.html')
    page = re.sub(r'<title>([^<]*)</title>', lambda m: '<title>閱讀追蹤｜' + m.group(1) + '</title>', page, count=1)
    page = re.sub(r'<meta name="description" content="[^"]*">',
                  '<meta name="description" content="勾選讀過的頁面，看本站還有哪些頁面沒讀。">', page, count=1)
    page = page.replace('<script src="assets/site.js"></script>',
                        '<script src="assets/site.js"></script>\n<script src="assets/reading.js"></script>')
    with open(os.path.join(ROOT, "reading.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print("  ✓ reading.html")


if __name__ == "__main__":
    build()
    build_redirects()
    build_index()
    build_reading()
    print("完成。")
