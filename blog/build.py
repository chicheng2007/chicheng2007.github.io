#!/usr/bin/env python3
"""blog/build.py —— 纯标准库的极简 Markdown → HTML 生成器。

用法：cd <site repo> && python3 blog/build.py
输入：blog/YYYY-MM-DD-slug.md（第一行 `# 标题`）
输出：blog/<stem>.html + blog/index.html
支持：#/##/### 标题、``` 代码块、> 引用、- 列表、段落、行内 `code`/**bold**/[text](url)
"""
from __future__ import annotations

import html
import re
from pathlib import Path

BLOG_DIR = Path(__file__).resolve().parent
POST_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-.+\.md$")

STYLE = """\
  :root{--bg:#14141f;--bg2:#1a1a2e;--fg:#d7e6f5;--dim:#6b7290;--blue:#7dd3fc;--purple:#c4b5fd}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--fg);
       font:16px/1.65 system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans SC",sans-serif}
  main{max-width:760px;margin:0 auto;padding:64px 20px}
  h1{font-size:34px;margin:0 0 6px}
  h2{font-size:22px;color:var(--purple);margin:36px 0 10px}
  h3{font-size:18px;color:var(--purple);margin:24px 0 8px}
  .tag,.meta{color:var(--dim);margin:0 0 8px;font-size:14px}
  a{color:var(--blue);text-decoration:none} a:hover{text-decoration:underline}
  .nav{margin:0 0 28px;font-size:14px;color:var(--dim)}
  .nav a{margin-right:6px} .nav span{margin:0 6px;color:var(--dim)}
  pre{background:#14141f;border:1px solid #2a2a44;border-radius:8px;
      padding:12px 14px;overflow-x:auto;font-size:14px;line-height:1.55}
  code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
  p code,li code{background:#14141f;padding:1px 5px;border-radius:4px}
  blockquote{border-left:4px solid var(--blue);margin:16px 0;padding:4px 14px;color:var(--dim)}
  ul{padding-left:22px}
  .posts{list-style:none;padding:0}
  .posts li{padding:10px 0;border-bottom:1px solid #2a2a44}
  .posts .date{color:var(--dim);font-size:14px;margin-right:10px}
  footer{margin-top:56px;color:var(--dim);font-size:14px}
"""


def page(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
{STYLE}</style>
</head>
<body>
<main>
  <nav class="nav"><a href="../">← 首页</a><span>·</span><a href="./">Blog</a><span>·</span><a href="https://github.com/chicheng2007/cici_agent">GitHub</a></nav>
{body}
</main>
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
        body = (f'  <article>\n    <h1>{html.escape(title)}</h1>\n'
                f'    <p class="meta">{html.escape(date)}</p>\n'
                f'{render(body_md)}\n  </article>')
        out = md_path.with_suffix(".html")
        out.write_text(page(title, body), encoding="utf-8")
        posts.append((md_path.stem, date, title))
        print(f"wrote {out.relative_to(BLOG_DIR.parent)}")
    items = "\n".join(
        f'    <li><span class="date">{html.escape(date)}</span>'
        f'<a href="./{stem}.html">{html.escape(title)}</a></li>'
        for stem, date, title in posts
    )
    body = ('  <h1>Blog</h1>\n  <p class="tag">Cici 与工程笔记</p>\n'
            f'  <ul class="posts">\n{items}\n  </ul>')
    index = BLOG_DIR / "index.html"
    index.write_text(page("Blog — chicheng2007", body), encoding="utf-8")
    print(f"wrote {index.relative_to(BLOG_DIR.parent)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
