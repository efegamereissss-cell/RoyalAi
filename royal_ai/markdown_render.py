"""Sohbet metnini Qt icin guvenli HTML'e cevirir (kod bloklari + sozdizimi vurgulama)."""
from __future__ import annotations

import html
import re

try:
    import pygments
    from pygments.formatters import HtmlFormatter
    from pygments.lexers import TextLexer, get_lexer_by_name
    from pygments.util import ClassNotFound

    HAS_PYGMENTS = True
except Exception:  # pragma: no cover
    HAS_PYGMENTS = False


CODE_BLOCK_RE = re.compile(r"```([\w+#.\-]*)[ \t]*\n?(.*?)```", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
ITALIC_RE = re.compile(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])")
LINK_RE = re.compile(r"(https?://[^\s<)\]]+)")
TABLE_SEP_RE = re.compile(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?$")
LATEX_BLOCK_RE = re.compile(r"\$\$(.+?)\$\$|\\\[(.+?)\\\]", re.DOTALL)
LATEX_INLINE_RE = re.compile(r"\\\((.+?)\\\)")
LATEX_DOLLAR_RE = re.compile(r"\$\$([^$\n]{1,300}?)\$\$|(?<!\$)\$([^$\n]{1,300}?)\$(?!\$)")

FORMATTER = HtmlFormatter(nowrap=True, style="monokai") if HAS_PYGMENTS else None

TOKEN_STYLES = {
    "n": "color:#e6e9f0;",          # isim
    "na": "color:#7cc4ff;",         # oznitelik
    "nb": "color:#ffb86c;",         # yerlesik
    "nc": "color:#ffd479;",         # sinif
    "nf": "color:#7fd6ff;",         # fonksiyon
    "nn": "color:#ffd479;",
    "s": "color:#a8e07a;",          # metin
    "s1": "color:#a8e07a;",
    "s2": "color:#a8e07a;",
    "mi": "color:#f2a5c0;",         # sayi
    "mf": "color:#f2a5c0;",
    "m": "color:#f2a5c0;",
    "k": "color:#c39bff;font-weight:600;",   # anahtar kelime
    "kc": "color:#c39bff;font-weight:600;",
    "kn": "color:#c39bff;font-weight:600;",
    "o": "color:#8b93a7;",          # operator
    "p": "color:#b8c0d0;",          # noktalama
    "c": "color:#6b7488;font-style:italic;",  # yorum
    "c1": "color:#6b7488;font-style:italic;",
    "cm": "color:#6b7488;font-style:italic;",
    "nd": "color:#e7c168;",         # dekorator
    "gp": "color:#e7c168;",
}

_MONO = "Consolas, 'Cascadia Mono', 'Courier New', monospace"


def _style_span(match: re.Match) -> str:
    cls = match.group(1)
    style = TOKEN_STYLES.get(cls, "")
    if not style:
        return match.group(0)
    return f'<span style="{style}">{match.group(2)}</span>'


def highlight_code(code: str, language: str = "") -> str:
    """Kodu vurgulanmis HTML'e cevirir (satir sonlari <br/>)."""
    if not HAS_PYGMENTS:
        return html.escape(code).replace("\n", "<br/>")
    try:
        lexer = get_lexer_by_name(language) if language else TextLexer()
    except ClassNotFound:
        lexer = TextLexer()
    try:
        raw = pygments.highlight(code, lexer, FORMATTER)
    except Exception:
        return html.escape(code).replace("\n", "<br/>")
    raw = raw.replace("\n", "\u2028")
    raw = re.sub(r'<span class="([\w-]+)">(.*?)</span>', _style_span, raw, flags=re.DOTALL)
    return raw


def code_block_html(code: str, language: str) -> str:
    body = highlight_code(code.rstrip("\n"), language)
    return (
        f'<pre style="margin:0;white-space:pre-wrap;font-family:{_MONO};'
        f'font-size:12.5px;color:#e6e9f0;">{body}</pre>'
    )


def _latex_plain(expr: str) -> str:
    """LaTeX'i okunabilir duz metne cevirir (harici render yok)."""
    out = expr.strip()
    replacements = [
        (r"\\times", "×"), (r"\\cdot", "·"), (r"\\div", "÷"),
        (r"\\pm", "±"), (r"\\le", "≤"), (r"\\leq", "≤"),
        (r"\\ge", "≥"), (r"\\geq", "≥"), (r"\\neq", "≠"),
        (r"\\approx", "≈"), (r"\\infty", "∞"), (r"\\pi", "π"),
        (r"\\alpha", "α"), (r"\\beta", "β"), (r"\\theta", "θ"),
        (r"\\Delta", "Δ"), (r"\\sum", "Σ"), (r"\\sqrt", "√"),
        (r"\\quad", "   "), (r"\\,", " "), (r"\\!", ""),
        (r"\\left", ""), (r"\\right", ""),
        (r"\\text\{([^{}]*)\}", r"\1"), (r"\\mathrm\{([^{}]*)\}", r"\1"),
        (r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"(\1)/(\2)"),
        (r"\^\{([^{}]*)\}", r"^\1"), (r"_\{([^{}]*)\}", r"_\1"),
    ]
    for pat, rep in replacements:
        out = re.sub(pat, rep, out)
    # kalan komutlar: \komut -> komut (tek ters bolu kalmasin)
    out = re.sub(r"\\([A-Za-z]+)", r"\1", out)
    out = out.replace("{", "").replace("}", "").replace("\\", "")
    return re.sub(r"\s+", " ", out).strip()


def _math_html(expr: str, display: bool) -> str:
    cleaned = expr.strip()
    for pre, suf in (("$$", "$$"), ("\\[", "\\]"), ("\\(", "\\)"), ("$", "$")):
        if cleaned.startswith(pre) and cleaned.endswith(suf) and len(cleaned) > len(pre) + len(suf):
            cleaned = cleaned[len(pre): len(cleaned) - len(suf)]
            break
    plain = html.escape(_latex_plain(cleaned))
    if display:
        return (
            '<div style="margin:6px 0;padding:6px 10px;background:#1b1f29;'
            'border-left:2px solid #7c6cff;border-radius:4px;'
            f'font-family:{_MONO};font-size:13px;color:#e7c168;">{plain}</div>'
        )
    return (
        '<span style="background:#1b1f29;color:#e7c168;font-family:'
        f'{_MONO};padding:1px 5px;border-radius:3px;">{plain}</span>'
    )


def _table_html(header: str, sep: str, rows: list[str]) -> str:
    def cells(line: str) -> list[str]:
        line = line.strip().strip("|")
        return [c.strip() for c in line.split("|")]

    head_cells = cells(header)
    out = [
        '<table style="border-collapse:collapse;margin:8px 0;font-size:12.5px;'
        'width:auto;max-width:100%;">'
    ]
    out.append("<tr>")
    for c in head_cells:
        out.append(
            '<th style="border:1px solid #2a2f3a;padding:5px 9px;background:#20242e;'
            f'color:#e7c168;text-align:left;font-weight:600;">{c}</th>'
        )
    out.append("</tr>")
    for row in rows:
        out.append("<tr>")
        for c in cells(row):
            out.append(
                '<td style="border:1px solid #2a2f3a;padding:5px 9px;color:#dfe4ee;">'
                f"{c}</td>"
            )
        out.append("</tr>")
    out.append("</table>")
    return "".join(out)


def _escape_inline(text: str) -> str:
    # LaTeX parcalarini gecici yer tutuculara al (markdown bozmasin)
    store: list[str] = []

    def stash(html_chunk: str) -> str:
        store.append(html_chunk)
        return f"\x00{len(store) - 1}\x00"

    def block_sub(m: re.Match) -> str:
        expr = m.group(1) or m.group(2) or ""
        return stash(_math_html("$$" + expr + "$$", True))

    def inline_sub(m: re.Match) -> str:
        expr = m.group(1) or ""
        return stash(_math_html("\\(" + expr + "\\)", False))

    def dollar_sub(m: re.Match) -> str:
        if m.group(1):
            return stash(_math_html("$$" + m.group(1) + "$$", True))
        return stash(_math_html("\\(" + (m.group(2) or "") + "\\)", False))

    text = LATEX_BLOCK_RE.sub(block_sub, text)
    text = LATEX_INLINE_RE.sub(inline_sub, text)
    text = LATEX_DOLLAR_RE.sub(dollar_sub, text)

    text = html.escape(text)
    text = LINK_RE.sub(r'<a href="\1" style="color:#7cc4ff;">\1</a>', text)
    text = BOLD_RE.sub(r"<b>\1</b>", text)
    text = ITALIC_RE.sub(r"<i>\1</i>", text)
    text = INLINE_CODE_RE.sub(
        '<span style="background:#20242e;color:#f0a5c0;font-family:Consolas,monospace;'
        'padding:1px 4px;">\\1</span>',
        text,
    )
    for i, chunk in enumerate(store):
        text = text.replace(f"\x00{i}\x00", chunk)
    return text


def _render_prose(text: str) -> str:
    escaped = _escape_inline(text)
    out: list[str] = []
    in_list = False
    lines = escaped.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        # markdown tablosu: | a | b | + | --- | --- |
        if (
            stripped.startswith("|")
            and i + 1 < len(lines)
            and TABLE_SEP_RE.match(lines[i + 1].strip())
        ):
            header = stripped
            i += 2
            rows: list[str] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(_table_html(header, lines[i - len(rows) - 1].strip(), rows))
            continue
        i += 1
        bullet = re.match(r"^[-*+]\s+(.*)$", stripped)
        numbered = re.match(r"^(\d+)[.)]\s+(.*)$", stripped)
        if bullet or numbered:
            if not in_list:
                out.append('<ul style="margin:4px 0 4px 16px;">')
                in_list = True
            item = bullet.group(1) if bullet else numbered.group(2)
            out.append(f'<li style="margin:1px 0;">{item}</li>')
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        if stripped.startswith("#"):
            level = len(stripped) - len(stripped.lstrip("#"))
            title = stripped[level:].strip()
            size = {1: 19, 2: 16, 3: 14}.get(level, 13.5)
            out.append(
                f'<div style="font-size:{size}px;font-weight:700;color:#f4f6fb;'
                f'margin:8px 0 4px 0;">{title}</div>'
            )
            continue
        if stripped in ("---", "***"):
            out.append('<hr style="border:none;border-top:1px solid #2a2f3a;margin:8px 0;"/>')
            continue
        if stripped == "":
            out.append("<br/>")
        else:
            out.append(f"{line}<br/>")
    if in_list:
        out.append("</ul>")
    return "".join(out)


def split_segments(text: str) -> list[tuple[str, str, str]]:
    """Metni ('prose'|'code', dil, icerik) parcalarina ayirir."""
    segments: list[tuple[str, str, str]] = []
    pos = 0
    for match in CODE_BLOCK_RE.finditer(text):
        if match.start() > pos:
            segments.append(("prose", "", text[pos : match.start()]))
        segments.append(("code", match.group(1), match.group(2)))
        pos = match.end()
    if pos < len(text):
        segments.append(("prose", "", text[pos:]))
    return segments


def render_markdown(text: str) -> str:
    """Basit markdown -> HTML (kod bloklari <pre> olarak)."""
    if not text:
        return ""
    out: list[str] = []
    for kind, lang, content in split_segments(text):
        if kind == "prose":
            out.append(_render_prose(content))
        else:
            out.append(code_block_html(content, lang))
    return "".join(out)


def extract_code_blocks(text: str) -> list[tuple[str, str]]:
    """(dil, kod) listesi."""
    return [(lang or "kod", content) for kind, lang, content in split_segments(text or "") if kind == "code"]
