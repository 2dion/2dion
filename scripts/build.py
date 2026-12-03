"""2dion 프로필 README용 SVG 생성기.

라이트/다크 두 벌의 SVG를 assets/light, assets/dark 에 만든다.
쓰인 글자만 잘라낸 웹폰트를 SVG 안에 base64로 넣기 때문에
GitHub(이미지로 렌더링)에서도 같은 글꼴로 보인다.

준비:
    npm i @fontsource/inter-tight @fontsource/jetbrains-mono @fontsource/doto pretendard
    pip install fonttools brotli
실행:
    FONT_DIR=./node_modules python3 scripts/build.py
"""
import base64
import io
import math
import os
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
NM = Path(os.environ.get("FONT_DIR", "/home/claude/fonts/node_modules"))

FONTS = {
    "G": NM / "@fontsource/inter-tight/files/inter-tight-latin-500-normal.woff2",
    "M": NM / "@fontsource/jetbrains-mono/files/jetbrains-mono-latin-400-normal.woff2",
    "D": NM / "@fontsource/doto/files/doto-latin-700-normal.woff2",
    "K": NM / "pretendard/dist/web/static/woff2/Pretendard-Regular.woff2",
}
STACKS = {"g": ["G", "K"], "m": ["M", "K"], "d": ["D", "M"], "k": ["K", "M"]}

THEMES = {
    "light": dict(
        ink="#0B0B0C", muted="#6E6E73", faint="#A1A1A6", rule="#D6D6DA", ghost="#E6E6EA",
        accent="#5B4BFF", onaccent="#FFFFFF", paper="#FFFFFF", bg1="#F6F6F4", bg2="#E9EAEE",
    ),
    "dark": dict(
        ink="#EDEDEF", muted="#9A9AA3", faint="#62626B", rule="#2C2D33", ghost="#1C1D22",
        accent="#8F85FF", onaccent="#0B0B0C", paper="#121318", bg1="#121318", bg2="#0A0B0D",
    ),
}

_tt = {k: TTFont(str(p)) for k, p in FONTS.items()}
_cmap = {k: f.getBestCmap() for k, f in _tt.items()}
_upm = {k: f["head"].unitsPerEm for k, f in _tt.items()}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def width(s, stack, size, ls=0.0):
    w = 0.0
    for ch in s:
        for k in STACKS[stack]:
            if ord(ch) in _cmap[k]:
                g = _cmap[k][ord(ch)]
                w += _tt[k]["hmtx"][g][0] * size / _upm[k]
                break
        else:
            w += size * 0.5
        w += ls
    return w


def wrap(s, stack, size, maxw):
    lines, cur = [], ""
    for word in s.split(" "):
        test = (cur + " " + word).strip()
        if width(test, stack, size) <= maxw or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


BASE_CSS = """
.g{font-family:G,K,sans-serif;font-weight:500}
.m{font-family:M,K,monospace}
.d{font-family:D,M,monospace}
.k{font-family:K,sans-serif}
.draw{stroke-dasharray:var(--len,1200);stroke-dashoffset:var(--len,1200);animation:draw 1.4s cubic-bezier(.6,0,.2,1) forwards}
@keyframes draw{to{stroke-dashoffset:0}}
.rise{opacity:0;animation:rise .8s cubic-bezier(.2,.7,.2,1) forwards}
@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
.fade{opacity:0;animation:fade .7s ease forwards}
@keyframes fade{to{opacity:1}}
.blink{animation:blink 1.1s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
.pulse{animation:pulse 2.2s ease-in-out infinite}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.25}}
.spin{transform-box:fill-box;transform-origin:center;animation:spin 40s linear infinite}
.spinr{transform-box:fill-box;transform-origin:center;animation:spin 26s linear infinite reverse}
@keyframes spin{to{transform:rotate(360deg)}}
.flow{stroke-dasharray:4 6;animation:flow 1.2s linear infinite}
@keyframes flow{to{stroke-dashoffset:-20}}
@media (prefers-reduced-motion:reduce){
 .draw,.rise,.fade,.blink,.pulse,.spin,.spinr,.flow{animation:none!important}
 .draw{stroke-dashoffset:0}.rise,.fade{opacity:1}
}
"""


class SVG:
    def __init__(self, w, h, label, theme):
        self.w, self.h, self.label, self.t = w, h, label, THEMES[theme]
        self.els, self.chars = [], {k: set() for k in FONTS}
        self.defs = []

    def c(self, name):
        return f"var(--{name})"

    def text(self, x, y, s, font="m", size=12, fill="ink", anchor=None, ls=0, cls="", delay=None, extra=""):
        for k in STACKS[font]:
            self.chars[k].update(s)
        a = f' text-anchor="{anchor}"' if anchor else ""
        l = f' letter-spacing="{ls}"' if ls else ""
        st = f' style="animation-delay:{delay}s"' if delay is not None else ""
        self.els.append(
            f'<text class="{font} {cls}" x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{self.c(fill)}"{a}{l}{st}{extra}>{esc(s)}</text>'
        )

    def raw(self, s):
        self.els.append(s)

    def plus(self, x, y, r=5, col="faint"):
        self.raw(f'<path d="M{x-r} {y}H{x+r}M{x} {y-r}V{y+r}" stroke="{self.c(col)}" stroke-width="1"/>')

    def hline(self, x1, x2, y, col="rule", dash=None, draw=True, delay=0):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        if draw and not dash:
            L = abs(x2 - x1)
            self.raw(f'<line class="draw" style="--len:{L:.0f};animation-delay:{delay}s" x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{self.c(col)}" stroke-width="1"/>')
        else:
            self.raw(f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{self.c(col)}" stroke-width="1"{d}/>')

    def pill(self, x, y, s, size=11, fill=False, col="ink", pad=8, h=22, anchor_end=False, font="m"):
        w = width(s, font, size, 0.5) + pad * 2
        if anchor_end:
            x -= w
        if fill:
            self.raw(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" fill="{self.c(col)}"/>')
            self.text(x + pad, y + h / 2 + size * 0.36, s, font, size, "onaccent", ls=0.5)
        else:
            self.raw(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" fill="none" stroke="{self.c(col)}" stroke-width="1"/>')
            self.text(x + pad, y + h / 2 + size * 0.36, s, font, size, "ink" if col == "ink" else col, ls=0.5)
        return w

    def font_css(self):
        out = []
        for k, chars in self.chars.items():
            chars = {ch for ch in chars if ord(ch) in _cmap[k]}
            if not chars:
                continue
            f = TTFont(str(FONTS[k]), recalcTimestamp=False)
            opt = Options()
            opt.flavor = "woff2"
            opt.layout_features = ["kern", "liga", "calt"]
            opt.name_IDs = []
            opt.notdef_outline = False
            ss = Subsetter(opt)
            ss.populate(unicodes=sorted(ord(ch) for ch in chars))
            ss.subset(f)
            buf = io.BytesIO()
            f.flavor = "woff2"
            f.recalcTimestamp = False
            f.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode()
            out.append(f"@font-face{{font-family:{k};src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
        return "\n".join(out)

    def render(self):
        vars_ = ";".join(f"--{k}:{v}" for k, v in self.t.items())
        defs = f"<defs>{''.join(self.defs)}</defs>" if self.defs else ""
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" fill="none" role="img" aria-label="{esc(self.label)}">'
            f"<style>svg{{{vars_}}}\n{self.font_css()}\n{BASE_CSS}</style>{defs}\n"
            + "\n".join(self.els)
            + "</svg>"
        )


# ---------------------------------------------------------------- pieces

def hero(theme):
    W, H = 1000, 540
    s = SVG(W, H, "2dion — Hello, I'm 2dion from Daejeon", theme)
    s.defs.append(
        '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="var(--bg1)"/><stop offset="1" stop-color="var(--bg2)"/></linearGradient>'
        '<pattern id="dots" width="20" height="20" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="var(--faint)"/></pattern>'
        '<radialGradient id="fadeR" cx=".85" cy=".75" r=".55"><stop offset="0" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        '<mask id="m"><rect width="1000" height="540" fill="url(#fadeR)"/></mask>'
    )
    s.raw('<rect width="1000" height="540" fill="url(#bg)"/>')
    s.raw('<rect width="1000" height="540" fill="url(#dots)" mask="url(#m)"/>')
    for x in (20, 980):
        for y in (20, 520):
            s.plus(x, y)
    s.plus(500, 20); s.plus(500, 520)

    # top nav — 목차 역할
    s.raw(f'<g class="fade" style="animation-delay:.1s"><rect x="40" y="38" width="15" height="15" fill="{s.c("ink")}"/><rect x="44.5" y="42.5" width="6" height="6" fill="{s.c("accent")}"/></g>')
    nav = ["[01] WHOAMI", "[02] FEATURED", "[03] SYSTEM", "[04] TELEMETRY", "[05] ROUTE", "[06] STACK"]
    x = 68
    for i, n in enumerate(nav):
        s.text(x, 50, n, "m", 12, "ink", cls="fade", delay=0.15 + i * 0.06)
        x += width(n, "m", 12) + 18
    s.text(960, 50, "36.35° N · 127.38° E", "m", 12, "muted", anchor="end", cls="fade", delay=0.5)

    # headline
    s.text(36, 196, "Hello, I'm 2dion", "g", 104, "ink", ls=-4.5, cls="rise", delay=0.25)
    w1 = width("from ", "g", 104, -4.5)
    s.text(36, 300, "from", "g", 104, "ink", ls=-4.5, cls="rise", delay=0.45)
    s.text(36 + w1 + 6, 300, "Daejeon", "d", 104, "ink", ls=-2, cls="rise", delay=0.6)
    wd = width("Daejeon", "d", 104, -2)
    s.raw(f'<rect class="blink" x="{36 + w1 + 6 + wd + 10:.1f}" y="226" width="14" height="76" fill="{s.c("accent")}"/>')

    # paragraph
    para = "AI와 함께 아이디어를 실제로 돌아가는 서비스로 옮기는 개발자 이동인입니다. 대전의 영화 시간표, 돌봄 기록 앱, Git 학습 사이트를 만들고 직접 운영합니다."
    for i, line in enumerate(wrap(para, "k", 21, 600)):
        s.text(40, 368 + i * 33, line, "k", 21, "ink", ls=-0.3, cls="fade", delay=0.9 + i * 0.1)

    # generative art — Fig. 01
    cx, cy = 850, 400
    s.text(745, 312, "/ FIG. 01 — ORBIT", "m", 11, "muted", ls=1, cls="fade", delay=1.0)
    for x in (745, 955):
        for y in (322, 486):
            s.plus(x, y, 4)
    g = [f'<g class="fade" style="animation-delay:1.1s">']
    g.append(f'<circle cx="{cx}" cy="{cy}" r="74" stroke="{s.c("rule")}"/>')
    g.append(f'<g class="spin"><circle cx="{cx}" cy="{cy}" r="60" stroke="{s.c("ink")}" stroke-dasharray="1.5 5.5"/></g>')
    g.append(f'<g class="spinr"><ellipse cx="{cx}" cy="{cy}" rx="74" ry="22" stroke="{s.c("faint")}" transform="rotate(-24 {cx} {cy})"/>'
             f'<ellipse cx="{cx}" cy="{cy}" rx="74" ry="22" stroke="{s.c("faint")}" transform="rotate(36 {cx} {cy})"/></g>')
    dots = []
    for i in range(70):
        a = i * 0.42
        r = 6 + i * 0.68
        dots.append(f'<circle cx="{cx + r*math.cos(a):.1f}" cy="{cy + r*math.sin(a):.1f}" r="{0.6 + i*0.012:.2f}" fill="{s.c("ink")}"/>')
    g.append(f'<g class="spin">{"".join(dots)}</g>')
    g.append(f'<g class="spinr"><circle cx="{cx+74}" cy="{cy}" r="4" fill="{s.c("accent")}"/></g>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="3" fill="{s.c("accent")}"/>')
    g.append("</g>")
    s.raw("".join(g))

    s.hline(40, 960, 502, "rule", delay=1.0)
    s.text(40, 526, "/ AI-NATIVE DEVELOPER — CODYSSEY DAEJEON", "m", 11, "muted", ls=1, cls="fade", delay=1.2)
    s.text(960, 526, "INDEX Nº 001 — UPDATED 2026.12", "m", 11, "muted", anchor="end", ls=1, cls="fade", delay=1.2)
    return s


def section(theme, num, title, path):
    s = SVG(1000, 100, f"{num} — {title}", theme)
    s.text(36, 70, title, "g", 54, "ink", ls=-2.2, cls="rise", delay=0.05)
    tw = width(title, "g", 54, -2.2)
    s.text(36 + tw + 8, 40, f"({num})", "m", 15, "accent", cls="fade", delay=0.3)
    s.text(960, 66, path, "m", 12, "muted", anchor="end", cls="fade", delay=0.3)
    s.hline(40, 960, 88, "ink", delay=0.1)
    s.plus(40, 88, 5, "ink"); s.plus(960, 88, 5, "ink")
    return s


def stats(theme):
    s = SVG(1000, 76, "Statistics", theme)
    s.text(40, 18, "/ STATISTICS", "m", 11, "muted", ls=1, cls="fade")
    s.hline(40, 960, 30, "rule", delay=0)
    items = [("PUBLIC REPOS", "5"), ("LIVE SERVICES", "4"), ("AWARD", "대전시장상"), ("GUILD RANK", "#1 · 2026.09"), ("CRAWL", "DAILY")]
    x, y = 40, 46
    for i, (k, v) in enumerate(items):
        g0 = len(s.els)
        s.text(x, y + 15, k + ":", "m", 12, "ink")
        x += width(k + ":", "m", 12) + 8
        x += s.pill(x, y, v, 12, h=22)
        if i < len(items) - 1:
            x += 12
            s.raw(f'<line x1="{x:.1f}" y1="{y}" x2="{x:.1f}" y2="{y+22}" stroke="{s.c("rule")}"/>')
            x += 12
        chunk = s.els[g0:]
        del s.els[g0:]
        s.raw(f'<g class="fade" style="animation-delay:{0.1 + i*0.12:.2f}s">{"".join(chunk)}</g>')
    assert x < 965, x
    return s


def whoami(theme):
    rows = [
        ("NAME", "이동인 — 2dion"),
        ("BASE", "대전, 대한민국"),
        ("LEARNING", "코디세이 대전 AI 올인원 과정 1기"),
        ("ALUMNI", "AI 네이티브 1기 · 최종 프로젝트 최우수상"),
        ("ROLE", "오로라 길드장 · 대전 길드장 대표 ‘기장’"),
        ("WRITES", "2dion.com — 직접 운영하는 서버의 블로그"),
    ]
    RH = 48
    H = 16 + len(rows) * RH + 12
    s = SVG(1000, H, "Whoami — about 2dion", theme)
    for i, (k, v) in enumerate(rows):
        y = 16 + i * RH
        g0 = len(s.els)
        s.text(40, y + 30, k, "m", 12, "muted", ls=1.5)
        s.text(160, y + 31, v, "k", 18, "ink", ls=-0.2)
        s.hline(40, 600, y + RH, "rule", dash="2 4", draw=False)
        chunk = s.els[g0:]; del s.els[g0:]
        s.raw(f'<g class="rise" style="animation-delay:{0.05 + i*0.08:.2f}s">{"".join(chunk)}</g>')
        assert 160 + width(v, "k", 18) < 600, v
    # NOW card
    x0, y0, x1, y1 = 640, 16, 960, 16 + len(rows) * RH
    s.raw(f'<rect class="fade" style="animation-delay:.3s" x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="{s.c("paper")}" stroke="{s.c("rule")}"/>')
    for x in (x0, x1):
        for y in (y0, y1):
            s.plus(x, y, 5, "ink")
    s.raw(f'<circle class="pulse" cx="{x0+26}" cy="{y0+30}" r="4" fill="{s.c("accent")}"/>')
    s.text(x0 + 38, y0 + 34, "NOW", "m", 12, "ink", ls=2, cls="fade", delay=0.4)
    s.text(x1 - 20, y0 + 34, "~/status", "m", 11, "muted", anchor="end", cls="fade", delay=0.4)
    s.hline(x0 + 20, x1 - 20, y0 + 52, "rule", delay=0.4)
    now = [
        "AI 올인원 과정 미션을 진행하고 있어요",
        "cine-daejeon을 매일 자동 갱신하며 운영 중",
        "2027년 1월 CES · 실리콘밸리 연수 준비",
    ]
    y = y0 + 88
    for i, item in enumerate(now):
        lines = wrap(item, "k", 16, 250)
        g0 = len(s.els)
        s.text(x0 + 22, y, "→", "m", 14, "accent")
        for j, ln in enumerate(lines):
            s.text(x0 + 44, y + j * 24, ln, "k", 16, "ink", ls=-0.2)
        chunk = s.els[g0:]; del s.els[g0:]
        s.raw(f'<g class="fade" style="animation-delay:{0.6 + i*0.15:.2f}s">{"".join(chunk)}</g>')
        y += len(lines) * 24 + 22
    assert y < y1 + 10, y
    return s


PROJECTS = [
    ("CareBridge", "외국인 돌봄 인력이 모국어로 말하면 한국어 돌봄 기록이 완성되는 앱", "Next.js · Supabase · Claude", "AWARD"),
    ("cine-daejeon", "대전 모든 영화관의 상영 시간표를 매일 자동으로 모아 한눈에", "FastAPI · React · Docker", "LIVE"),
    ("commit-rescue", "코디세이 미션으로 만든 Git 학습 웹사이트 ‘커밋구조대’", "Web · Vercel", "LIVE"),
    ("2dion.com", "개인 리눅스 서버에서 직접 호스팅하는 워드프레스 블로그", "WordPress · Linux", "BLOG"),
    ("codyssey-daejeon", "AI 네이티브 · AI 올인원 1기 미션 기록 저장소", "Python · HTML", "LOG"),
]


def featured(theme):
    RH = 78
    H = 40 + len(PROJECTS) * RH + 8
    s = SVG(1000, H, "Featured projects", theme)
    cols = [(40, "/ Nº"), (120, "/ NAME"), (618, "/ STACK"), (838, "/ TYPE")]
    for x, t in cols:
        s.text(x, 22, t, "m", 11, "muted", ls=1, cls="fade")
    s.hline(40, 960, 36, "ink", delay=0)
    for i, (name, desc, stack, typ) in enumerate(PROJECTS):
        y = 36 + i * RH
        g0 = len(s.els)
        s.raw(f'<rect x="40" y="{y+25}" width="8" height="8" fill="{s.c("accent" if typ == "AWARD" else "ink")}"/>')
        s.text(56, y + 34, f"{i+1:02d}", "m", 13, "ink")
        s.text(118, y + 37, name, "g", 28, "ink", ls=-0.9)
        nw = width(name, "g", 28, -0.9)
        ax, ay = 118 + nw + 8, y + 17
        s.raw(f'<path d="M{ax} {ay+16}L{ax+14} {ay+2}M{ax+4} {ay+2}H{ax+14}V{ay+12}" stroke="{s.c("ink")}" stroke-width="2"/>')
        s.text(120, y + 61, desc, "k", 15, "muted", ls=-0.2)
        assert 120 + width(desc, "k", 15) < 605, desc
        s.text(618, y + 40, stack, "m", 12, "muted")
        assert 618 + width(stack, "m", 12) < 830, stack
        s.pill(838, y + 23, typ, 11, fill=(typ == "AWARD"), col="accent" if typ == "AWARD" else "ink")
        s.plus(952, y + 34, 5, "ink")
        s.hline(40, 960, y + RH, "rule", dash="2 4", draw=False)
        chunk = s.els[g0:]; del s.els[g0:]
        s.raw(f'<g class="rise" style="animation-delay:{0.1 + i*0.1:.2f}s">{"".join(chunk)}</g>')
    return s


def system(theme):
    W, H = 1000, 380
    s = SVG(W, H, "System map — one Linux server running cine-daejeon backend and 2dion.com", theme)
    s.text(40, 22, "/ FIG. 02 — ONE SERVER, TWO SITES", "m", 11, "muted", ls=1, cls="fade")
    s.text(960, 22, "cine-daejeon data flow · daily", "m", 11, "muted", anchor="end", cls="fade")

    def node(x, y, w, h, title, sub, delay, accent=False, dashed=False):
        dash = ' stroke-dasharray="3 4"' if dashed else ""
        col = "accent" if accent else "ink"
        g = [f'<g class="rise" style="animation-delay:{delay}s">',
             f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{s.c("paper")}" stroke="{s.c(col)}"{dash}/>']
        s.raw("".join(g))
        s.text(x + 14, y + 26, title, "g", 18, "ink", ls=-0.3)
        for i, ln in enumerate(sub):
            s.text(x + 14, y + 46 + i * 17, ln, "m", 11, "muted")
        s.raw("</g>")

    s.defs.append(
        '<marker id="ha" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L8 4L0 8z" fill="var(--accent)"/></marker>'
        '<marker id="hf" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L8 4L0 8z" fill="var(--faint)"/></marker>'
    )

    def arrow(d, delay, label=None, lx=0, ly=0, accent=True):
        col = s.c("accent" if accent else "faint")
        mk = "ha" if accent else "hf"
        s.raw(f'<path class="flow" d="{d}" stroke="{col}" stroke-width="1.5" marker-end="url(#{mk})" style="animation-delay:{delay}s"/>')
        if label:
            s.text(lx, ly, label, "m", 10, "muted", ls=0.5, anchor="middle", cls="fade", delay=delay)

    # 서버 컨테이너
    sx0, sy0, sx1, sy1 = 220, 52, 720, 356
    s.raw(f'<rect class="fade" x="{sx0}" y="{sy0}" width="{sx1-sx0}" height="{sy1-sy0}" fill="none" stroke="{s.c("rule")}" stroke-dasharray="6 5"/>')
    s.text(sx0 + 14, sy0 + 22, "LINUX SERVER — DOCKER COMPOSE", "m", 11, "ink", ls=1.5, cls="fade", delay=0.2)
    for x in (sx0, sx1):
        for y in (sy0, sy1):
            s.plus(x, y, 5, "ink")

    node(40, 110, 150, 96, "Open APIs", ["KOBIS · TMDB", "KMDB · YouTube"], 0.2, dashed=True)
    node(244, 110, 136, 96, "Crawler", ["Playwright", "BeautifulSoup4", "schedule: daily"], 0.35)
    node(408, 110, 136, 96, "PostgreSQL", ["psycopg2", "screenings", "posters"], 0.5)
    node(572, 110, 128, 96, "FastAPI", ["uvicorn", "slowapi limit"], 0.65)
    node(244, 252, 300, 80, "WordPress → 2dion.com", ["personal blog · same host"], 0.8)
    node(790, 110, 170, 96, "Vercel", ["React 19 + Vite", "Leaflet map", "global CDN"], 0.95, accent=True)
    node(790, 252, 170, 80, "cine-daejeon", [".vercel.app", "대전 상영 시간표"], 1.1)

    arrow("M190 158H242", 0.4, "fetch", 216, 150)
    arrow("M380 158H406", 0.55)
    arrow("M544 158H570", 0.7)
    arrow("M700 140H788", 0.9, "deploy hook", 745, 132)
    arrow("M790 176H702", 1.0, "JSON API", 745, 192, accent=False)
    arrow("M875 206V250", 1.15)
    return s


STACK = [
    ("FRONTEND", ["React 19", "Vite", "Next.js 16", "TypeScript", "Tailwind CSS", "Leaflet"]),
    ("BACKEND", ["Python", "FastAPI", "Uvicorn", "Node.js"]),
    ("DATA", ["PostgreSQL", "Supabase", "Playwright", "BeautifulSoup4"]),
    ("INFRA", ["Docker Compose", "Linux server", "Vercel", "WordPress"]),
    ("AI", ["Claude", "Codyssey API", "Groq Whisper"]),
    ("WORKFLOW", ["Git", "GitHub", "AGENTS.md", "PR review"]),
]


def stack(theme):
    RH = 50
    H = 12 + len(STACK) * RH + 8
    s = SVG(1000, H, "Technical stack", theme)
    for i, (cat, items) in enumerate(STACK):
        y = 12 + i * RH
        g0 = len(s.els)
        s.text(40, y + 30, cat, "m", 12, "muted", ls=1.5)
        x = 200
        for j, it in enumerate(items):
            x += s.pill(x, y + 12, it, 13, h=28, pad=10, col="accent" if j == 0 else "ink") + 10
        assert x < 970, (cat, x)
        s.hline(40, 960, y + RH, "rule", dash="2 4", draw=False)
        chunk = s.els[g0:]; del s.els[g0:]
        s.raw(f'<g class="rise" style="animation-delay:{0.05 + i*0.08:.2f}s">{"".join(chunk)}</g>')
    return s


ROUTE = [
    ("2026", "코디세이 대전 AI 네이티브 1기 합류", "START", "done"),
    ("2026", "Git 학습 사이트 ‘커밋구조대’ 공개", "SHIP", "done"),
    ("2026.08", "오로라 길드장 · 대전 길드장 대표 ‘기장’", "LEAD", "done"),
    ("2026.09", "오로라 길드 9월 랭킹 1위", "RANK #1", "done"),
    ("2026", "cine-daejeon 오픈 — 매일 자동 크롤링", "SHIP", "done"),
    ("2026", "CareBridge 최우수상 · 대전시장상", "AWARD", "done"),
    ("2026", "코디세이 대전 AI 올인원 과정 1기", "NOW", "now"),
    ("2027.01", "CES 참관 · 베이 에어리어 테크 기업 연수", "NEXT", "next"),
]


def route(theme):
    RH = 52
    H = 14 + len(ROUTE) * RH + 6
    s = SVG(1000, H, "The route — development timeline", theme)
    lx = 52
    top, bot = 14 + RH / 2, 14 + (len(ROUTE) - 1) * RH + RH / 2
    s.raw(f'<line x1="{lx}" y1="{top}" x2="{lx}" y2="{bot}" stroke="{s.c("rule")}" stroke-dasharray="2 4"/>')
    now_i = [i for i, r in enumerate(ROUTE) if r[3] == "now"][0]
    ny = 14 + now_i * RH + RH / 2
    s.raw(f'<line class="draw" style="--len:{ny-top:.0f};animation-duration:2.2s" x1="{lx}" y1="{top}" x2="{lx}" y2="{ny}" stroke="{s.c("accent")}" stroke-width="2"/>')
    for i, (d, ev, tag, st) in enumerate(ROUTE):
        y = 14 + i * RH + RH / 2
        g0 = len(s.els)
        if st == "done":
            s.raw(f'<rect x="{lx-4}" y="{y-4}" width="8" height="8" fill="{s.c("ink")}"/>')
        elif st == "now":
            s.raw(f'<rect class="pulse" x="{lx-7}" y="{y-7}" width="14" height="14" fill="{s.c("accent")}"/>')
        else:
            s.raw(f'<rect x="{lx-5}" y="{y-5}" width="10" height="10" fill="{s.c("paper")}" stroke="{s.c("accent")}" stroke-dasharray="2 2"/>')
        s.text(84, y + 5, d, "m", 13, "muted")
        s.text(184, y + 6, ev, "k", 18, "ink" if st != "next" else "muted", ls=-0.2)
        s.pill(960, y - 11, tag, 11, fill=(st == "now"), col="accent" if st != "done" else "ink", anchor_end=True)
        if i < len(ROUTE) - 1:
            s.hline(84, 960, y + RH / 2, "rule", dash="2 4", draw=False)
        chunk = s.els[g0:]; del s.els[g0:]
        s.raw(f'<g class="rise" style="animation-delay:{0.1 + i*0.1:.2f}s">{"".join(chunk)}</g>')
    return s


def footer(theme):
    W, H = 1000, 230
    s = SVG(W, H, "Current status — online, building in Daejeon", theme)
    s.hline(40, 960, 14, "ink", delay=0)
    s.plus(40, 14, 5, "ink"); s.plus(960, 14, 5, "ink")
    s.raw(f'<circle class="blink" cx="46" cy="44" r="5" fill="{s.c("accent")}"/>')
    s.text(60, 48, "ONLINE — currently building in Daejeon, KR", "m", 12, "ink", ls=1, cls="fade", delay=0.2)
    s.text(960, 48, "END OF INDEX Nº 001", "m", 12, "muted", anchor="end", ls=1, cls="fade", delay=0.2)
    s.text(30, 196, "2dion", "d", 190, "ghost", ls=-4, cls="rise", delay=0.3)
    s.text(960, 196, "© 2026 2dion — 2dion.com", "m", 11, "muted", anchor="end", ls=1, cls="fade", delay=0.6)
    return s


def telemetry(theme):
    import datetime as dt
    import json

    days = json.loads((ROOT / "data" / "contributions.json").read_text())
    W, H = 1000, 318
    s = SVG(W, H, "Contribution telemetry — last 12 months", theme)
    first = dt.date.fromisoformat(days[0][0])
    last = dt.date.fromisoformat(days[-1][0])
    total = sum(d[1] for d in days)
    active = sum(1 for d in days if d[1] > 0)
    best = max(days, key=lambda d: d[1])
    longest = cur = 0
    for d in days:
        cur = cur + 1 if d[1] > 0 else 0
        longest = max(longest, cur)
    streak = 0
    for d in reversed(days):
        if d[1] > 0:
            streak += 1
        elif d[0] != days[-1][0]:
            break

    s.text(40, 18, "/ CONTRIBUTION TELEMETRY — LAST 12 MONTHS", "m", 11, "muted", ls=1, cls="fade")
    s.text(960, 18, f"SYNCED {last.strftime('%Y.%m.%d')} · DAILY", "m", 11, "muted", anchor="end", ls=1, cls="fade")
    s.hline(40, 960, 30, "rule", delay=0)
    s.text(36, 112, f"{total:,}", "g", 92, "ink", ls=-4, cls="rise", delay=0.1)
    tw = width(f"{total:,}", "g", 92, -4)
    s.text(36 + tw + 12, 76, "contributions", "m", 13, "ink", ls=0.5, cls="fade", delay=0.3)
    s.text(36 + tw + 12, 96, "in the last year", "m", 13, "muted", ls=0.5, cls="fade", delay=0.35)

    bd = dt.date.fromisoformat(best[0]).strftime("%Y.%m.%d")
    items = [("ACTIVE DAYS", str(active)), ("BEST DAY", f"{best[1]} · {bd}"),
             ("LONGEST STREAK", f"{longest}d"), ("CURRENT", f"{streak}d")]
    x, y = 960, 92
    for i, (k, v) in reversed(list(enumerate(items))):
        g0 = len(s.els)
        pw = s.pill(x, y - 15, v, 12, h=22, anchor_end=True, col="accent" if k == "CURRENT" else "ink")
        x -= pw + 8
        s.text(x, y + 1, k + ":", "m", 11, "muted", anchor="end", ls=0.5)
        x -= width(k + ":", "m", 11, 0.5) + 18
        chunk = s.els[g0:]; del s.els[g0:]
        s.raw(f'<g class="fade" style="animation-delay:{0.3 + i*0.1:.2f}s">{"".join(chunk)}</g>')
        if i == 2:
            x, y = 960, 62
    gx, gy = 40, 142
    cols = (last - first).days // 7 + 1
    pitch = (920 - 12) / (cols - 1)
    size = {1: 6, 2: 8.5, 3: 10.5, 4: 12}
    month_seen = set()
    for d in days:
        date = dt.date.fromisoformat(d[0])
        c = (date - first).days // 7
        r = (date.weekday() + 1) % 7
        cx, cy = gx + 6 + c * pitch, gy + 6 + r * pitch
        delay = 0.2 + c * 0.018
        if d[2] == 0:
            s.raw(f'<circle class="fade" style="animation-delay:{delay:.2f}s" cx="{cx:.1f}" cy="{cy:.1f}" r="1.4" fill="{s.c("faint")}"/>')
        else:
            z = size[d[2]]
            col = "accent" if d[2] == 4 else "ink"
            s.raw(f'<rect class="fade" style="animation-delay:{delay:.2f}s" x="{cx - z/2:.1f}" y="{cy - z/2:.1f}" width="{z}" height="{z}" fill="{s.c(col)}"/>')
        if date.day <= 7 and r == 0 and (date.year, date.month) not in month_seen and c > 0:
            month_seen.add((date.year, date.month))
            lab = date.strftime("%b").upper() if date.month != 1 else date.strftime("%Y")
            s.text(cx - 4, gy + 7 * pitch + 18, lab, "m", 10, "muted", ls=1, cls="fade", delay=delay)
    s.text(40, 310, "LESS", "m", 10, "muted", ls=1)
    lx = 80
    s.raw(f'<circle cx="{lx}" cy="306.5" r="1.4" fill="{s.c("faint")}"/>')
    lx += 14
    for lv in (1, 2, 3, 4):
        z = size[lv]
        s.raw(f'<rect x="{lx - z/2:.1f}" y="{306.5 - z/2:.1f}" width="{z}" height="{z}" fill="{s.c("accent" if lv == 4 else "ink")}"/>')
        lx += 18
    s.text(lx, 310, "MORE", "m", 10, "muted", ls=1)
    s.text(960, 310, "github.com/2dion", "m", 10, "muted", anchor="end", ls=1)
    return s


SECTIONS = [
    ("01", "Whoami", "~/01-whoami"),
    ("02", "Featured", "~/02-featured"),
    ("03", "System map", "~/03-system"),
    ("04", "Telemetry", "~/04-telemetry"),
    ("05", "The route", "~/05-route"),
    ("06", "Stack", "~/06-stack"),
]


def main():
    for theme in THEMES:
        out = ROOT / "assets" / theme
        out.mkdir(parents=True, exist_ok=True)
        files = {
            "hero": hero(theme), "stats": stats(theme), "whoami": whoami(theme),
            "featured": featured(theme), "system": system(theme), "stack": stack(theme),
            "route": route(theme), "footer": footer(theme), "telemetry": telemetry(theme),
        }
        for num, title, path in SECTIONS:
            files[f"s{num}"] = section(theme, num, title, path)
        for name, svg in files.items():
            (out / f"{name}.svg").write_text(svg.render(), encoding="utf-8")
    print("ok")


if __name__ == "__main__":
    main()
