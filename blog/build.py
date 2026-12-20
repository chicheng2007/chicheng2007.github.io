#!/usr/bin/env python3
"""blog/build.py —— 纯标准库的极简 Markdown → HTML 生成器。

用法：cd <site repo> && python3 blog/build.py
输入：blog/YYYY-MM-DD-slug.md（第一行 `# 标题`）
输出：blog/<stem>.html + blog/index.html
样式共用站点根的 ../style.css。
支持：#/##/### 标题、``` 代码块、> 引用、- 列表、段落、行内 `code`/**bold**/[text](url)
"""
from __future__ import annotations

import html
import re
from pathlib import Path

BLOG_DIR = Path(__file__).resolve().parent
POST_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-.+\.md$")


def _excerpt(md: str, limit: int = 120) -> str:
    """取正文第一段纯文本做 og/description。"""
    for line in md.splitlines():
        s = line.strip()
        if not s or s.startswith(("#", "```", ">", "- ")):
            continue
        s = re.sub(r"`([^`]+)`", r"\1", s)
        s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
        s = s.replace("**", "")
        return s[:limit]
    return "Cici 与工程笔记"


def page(title: str, body: str, description: str = "", canonical: str = "") -> str:
    desc = description or title
    t = html.escape(title, quote=True)
    d = html.escape(desc, quote=True)
    url = html.escape(canonical, quote=True)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title>
<meta name="description" content="{d}">
<meta name="theme-color" content="#0b0d13" media="(prefers-color-scheme: dark)">
<meta name="theme-color" content="#f7f8fb" media="(prefers-color-scheme: light)">
<link rel="icon" href="/assets/favicon.ico" sizes="any">
<link rel="icon" type="image/svg+xml" href="/assets/cici-icon.svg">
<link rel="apple-touch-icon" href="/assets/cici-icon-transparent-256.png">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:image" content="https://chicheng2007.github.io/assets/og.png">
<meta property="og:url" content="{url}">
<meta property="og:type" content="article">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="../style.css">
</head>
<body>
<div class="wrap">
  <header class="top">
    <span class="who">chicheng2007</span>
    <nav><a href="../">← 首页</a><a href="./">Blog</a><a href="https://github.com/chicheng2007/cici_agent">GitHub</a></nav>
  </header>
{body}
  <footer class="foot">
    <span>© 2026 chicheng2007 · 更新于 2026-12-20</span>
    <span><a href="../">← 首页</a> · <a href="https://github.com/chicheng2007">GitHub</a></span>
  </footer>
</div>
</body>
</html>
"""


def inline(text: str) -> str:
    """先整体 escape，再套行内规则；代码 span 先占位，避免被 bold/link 误伤。"""
    s = html.escape(text, quote=True)
    codes: list[str] = []

    def stash(m: re.Match) -> str:
        codes.append(m.group(1))
        return f"\x00{len(codes) - 1}\x00"

    s = re.sub(r"`([^`]+)`", stash, s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    for i, code in enumerate(codes):
        s = s.replace(f"\x00{i}\x00", f"<code>{code}</code>")
    return s


def _starts_block(s: str) -> bool:
    return (not s or s.startswith("```") or bool(re.match(r"^#{1,3}\s+", s))
            or s.startswith(">") or bool(re.match(r"^-\s+", s)))


def render(md: str) -> str:
    lines = md.splitlines()
    n = len(lines)
    i = 0
    out: list[str] = []
    while i < n:
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if s.startswith("```"):
            lang = s[3:].strip()
            i += 1
            buf: list[str] = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            if i < n:
                i += 1
            cls = f' class="language-{html.escape(lang, quote=True)}"' if lang else ""
            out.append(f"<pre><code{cls}>{html.escape(chr(10).join(buf), quote=False)}</code></pre>")
            continue
        m = re.match(r"^(#{1,3})\s+(.*)$", s)
        if m:
            level = len(m.group(1))
            out.append(f"<h{level}>{inline(m.group(2).strip())}</h{level}>")
            i += 1
            continue
        if s.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip()[1:].strip())
                i += 1
            out.append("<blockquote><p>" + "<br>".join(inline(x) for x in buf) + "</p></blockquote>")
            continue
        if re.match(r"^-\s+", s):
            items = []
            while i < n and re.match(r"^-\s+", lines[i].strip()):
                items.append(inline(re.sub(r"^-\s+", "", lines[i].strip())))
                i += 1
            out.append("<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>")
            continue
        buf = [s]
        i += 1
        while i < n and not _starts_block(lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        out.append("<p>" + "<br>".join(inline(x) for x in buf) + "</p>")
    return "\n".join(out)


def parse_post(path: Path) -> tuple[str, str, str]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    title = path.stem
    body = lines
    for idx, line in enumerate(lines):
        m = re.match(r"^#\s+(.+)$", line)
        if m:
            title = m.group(1).strip()
            body = lines[:idx] + lines[idx + 1:]
            break
    date = path.stem[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", path.stem) else ""
    return title, date, "\n".join(body)


def main() -> int:
    posts: list[tuple[str, str, str]] = []
    for md_path in sorted(BLOG_DIR.glob("*.md"), reverse=True):
        if not POST_RE.match(md_path.name):
            continue
        title, date, body_md = parse_post(md_path)
        body = (f'  <article>\n    <section class="hero">\n'
                f'      <h1>{html.escape(title)}</h1>\n'
                f'      <p class="sub">{html.escape(date)}</p>\n'
                f'    </section>\n{render(body_md)}\n  </article>')
        out = md_path.with_suffix(".html")
        desc = f"{title} — {_excerpt(body_md)}" if _excerpt(body_md) else title
        canonical = f"https://chicheng2007.github.io/blog/{out.name}"
        out.write_text(page(title, body, desc, canonical), encoding="utf-8")
        posts.append((md_path.stem, date, title))
        print(f"wrote {out.relative_to(BLOG_DIR.parent)}")
    rows = "\n".join(
        f'    <a class="row" href="./{stem}.html">\n'
        f'      <div class="row-main">\n'
        f'        <div class="row-title">{html.escape(title)}</div>\n'
        f'        <div class="row-desc">{html.escape(date)}</div>\n'
        f'      </div>\n'
        f'      <span class="row-arrow">→</span>\n'
        f'    </a>'
        for stem, date, title in posts
    )
    body = ('  <section class="hero">\n    <h1>Blog</h1>\n'
            '    <p class="sub">Cici 与工程笔记</p>\n  </section>\n'
            '  <section>\n    <div class="label">Posts</div>\n'
            f'{rows}\n  </section>')
    index = BLOG_DIR / "index.html"
    index.write_text(
        page("Blog — chicheng2007", body, "Cici 与工程笔记",
             "https://chicheng2007.github.io/blog/"),
        encoding="utf-8")
    print(f"wrote {index.relative_to(BLOG_DIR.parent)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
