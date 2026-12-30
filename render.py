#!/usr/bin/env python3
"""Render animated SVG profile cards (dark/light x EN/PT) from config.json.
No JS in cards; CSS keyframes only; resting state = finished card."""
import hashlib, html, json, random
from pathlib import Path

ROOT = Path(__file__).parent
CFG = json.loads((ROOT / "config.json").read_text())
OUT = ROOT / "cards"
OUT.mkdir(exist_ok=True)
ICONS = json.loads((ROOT / "icons.json").read_text())  # simple-icons paths+brand colors, embedded offline

# Purple palette rebuilt from a violet base (#7C3AED light / #8B5CF6 dark accent)
THEMES = {
    "light": dict(card="#FAF7FF", border="#DDD0F5", text="#1E1033", sub="#6B5B8F",
                  on_accent="#F5F0FF",
                  sq=["#EDE7FA", "#D8C7F7", "#B794F6", "#7C3AED", "#5B21B6"]),
    "dark": dict(card="#120A1F", border="#2E1A4D", text="#F5F0FF", sub="#A99BC7",
                 on_accent="#F5F0FF",
                 sq=["#1E1233", "#3B1D6E", "#5B21B6", "#8B5CF6", "#C4B5FD"]),
}
FONT = "'JetBrains Mono','DejaVu Sans Mono','Noto Sans Mono',monospace"
LOOP = 12  # seconds

def esc(s): return html.escape(str(s), quote=True)

def style():
    return f"""<style>
.sq{{transform-box:fill-box;transform-origin:center;animation:pop {LOOP}s ease-in-out infinite;animation-fill-mode:backwards}}
.fd{{animation:fade {LOOP}s ease-in-out infinite;animation-fill-mode:backwards}}
@keyframes pop{{0%{{opacity:0;transform:scale(.2)}}4%{{opacity:1;transform:scale(1)}}90%{{opacity:1;transform:scale(1)}}97%,100%{{opacity:0;transform:scale(.2)}}}}
@keyframes fade{{0%{{opacity:0}}5%{{opacity:1}}90%{{opacity:1}}97%,100%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.sq,.fd{{animation:none}}}}
text{{font-family:{FONT}}}
</style>"""

def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">'
            f"<title>{esc(title)}</title>{style()}{body}</svg>")

def frame(t, w, h):
    return (f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18" fill="{t["card"]}" '
            f'stroke="{t["border"]}" stroke-width="2"/>')

def rect(x, y, s, fill, delay, r=3):
    return (f'<rect class="sq" style="animation-delay:{delay:.2f}s" x="{x:.1f}" y="{y:.1f}" '
            f'width="{s}" height="{s}" rx="{r}" fill="{fill}"/>')

def text(x, y, s, size, fill, delay=0.0, weight="400", anchor="start"):
    return (f'<text class="fd" style="animation-delay:{delay:.2f}s" x="{x}" y="{y}" '
            f'font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}">{esc(s)}</text>')

# ---------- pixel font 5x7 ----------
GLYPH = {
    "V": ["10001","10001","10001","10001","10001","01010","00100"],
    "I": ["01110","00100","00100","00100","00100","00100","01110"],
    "T": ["11111","00100","00100","00100","00100","00100","00100"],
    "U": ["10001","10001","10001","10001","10001","10001","01110"],
    "A": ["01110","10001","10001","11111","10001","10001","10001"],
    "L": ["10000","10000","10000","10000","10000","10000","11111"],
}

def header(t, lang):
    W, H = 1280, 392
    b = [frame(t, W, H)]
    rng = random.Random(42)
    # seeded contribution-grid background across the whole card (subtle)
    bg_cell, bg_step = 17, 26
    for gy in range(int(H / bg_step)):
        for gx in range(int(W / bg_step)):
            # keep the text band under the name clean
            if 14 + gy * bg_step > 238 and 90 < 14 + gx * bg_step < W - 110:
                continue
            lvl = rng.choices([0, 1, 2], weights=[82, 14, 4])[0]
            b.append(rect(14 + gx * bg_step, 14 + gy * bg_step, bg_cell,
                          t["sq"][lvl], rng.uniform(0, 0.5), r=4))
    # name in big 5x7 pixel font, centered
    name = CFG["headerName"]
    cols = len(name) * 6 - 1
    cell, gap = 20, 5
    step = cell + gap
    name_w = cols * step - gap
    nx = (W - name_w) / 2
    ny = 58
    lit = set()
    for i, ch in enumerate(name):
        for gy, row in enumerate(GLYPH[ch]):
            for gx, bit in enumerate(row):
                if bit == "1":
                    lit.add((i * 6 + gx, gy))
    for gy in range(7):
        for gx in range(cols):
            x, y = nx + gx * step, ny + gy * step
            if (gx, gy) in lit:
                b.append(rect(x, y, cell, t["sq"][3] if (gx + gy) % 5 else t["sq"][4],
                              0.4 + gx * 0.04, r=4))
            else:
                lvl = rng.choices([0, 1], weights=[75, 25])[0]
                b.append(rect(x, y, cell, t["sq"][lvl], rng.uniform(0, 0.4), r=4))
    ty = ny + 7 * step - gap
    b.append(text(W / 2, ty + 56, CFG["role"][lang], 32, t["text"], 1.7, "700", anchor="middle"))
    b.append(text(W / 2, ty + 96, CFG["tagline"][lang], 24, t["sub"], 2.0, anchor="middle"))
    b.append(text(W / 2, ty + 132, CFG["location"][lang] + "  ·  github.com/" + CFG["username"],
                  21, t["sub"], 2.3, anchor="middle"))
    return svg(W, H, "".join(b), f"{name} — {CFG['role'][lang]}")

def about(t, lang):
    W, H = 1280, 316
    b = [frame(t, W, H)]
    b.append(text(48, 58, "$ " + CFG["aboutTitle"][lang], 24, t["sub"], 0.1))
    x0, y0, dy = 84, 118, 52
    b.append(f'<line class="fd" style="animation-delay:.3s" x1="{x0}" y1="{y0-8}" x2="{x0}" '
             f'y2="{y0 + dy*3}" stroke="{t["sq"][2]}" stroke-width="3"/>')
    for i, c in enumerate(CFG["about"]):
        y = y0 + i * dy
        hsh = hashlib.sha1(c["text"]["en"].encode()).hexdigest()[:7]
        d = 0.4 + i * 0.45
        b.append(rect(x0 - 9, y - 9, 18, t["sq"][3], d, r=5))
        label = f"({ 'HEAD -> main' }) " if c.get("head") else ""
        b.append(text(x0 + 36, y + 8, hsh, 22, t["sq"][3] if lang == "en" or True else t["text"], d + 0.1, "700"))
        b.append(text(x0 + 150, y + 8, label + c["text"][lang], 22, t["text"], d + 0.2))
        b.append(text(W - 48, y + 8, c["date"][lang], 20, t["sub"], d + 0.3, anchor="end"))
    return svg(W, H, "".join(b), "About — git log")

def monogram(name):
    parts = [p for p in name.replace(".", " ").split() if p]
    if len(parts) > 1:
        return (parts[0][0] + parts[1][0]).upper()
    return name[:2].upper() if name[1:2].islower() else name[:1].upper()

def stack(t, lang):
    W, H = 1280, 308
    b = [frame(t, W, H)]
    b.append(text(48, 56, "$ ls ~/stack", 24, t["sub"], 0.1))
    cols, tw, th, gx, gy = 8, 140, 92, 12, 16
    ox = (W - (cols * tw + (cols - 1) * gx)) / 2
    oy = 84
    for i, name in enumerate(CFG["stack"]):
        cx = ox + (i % cols) * (tw + gx)
        cy = oy + (i // cols) * (th + gy)
        d = 0.3 + i * 0.09
        b.append(f'<rect class="fd" style="animation-delay:{d:.2f}s" x="{cx}" y="{cy}" width="{tw}" '
                 f'height="{th}" rx="14" fill="none" stroke="{t["border"]}" stroke-width="2"/>')
        # real brand logo (simple-icons), original color; near-black logos
        # (Next.js) take the theme text color so they read on dark
        icon = ICONS.get(name)
        if icon:
            fill = t["text"] if icon["hex"].lower() in ("#000000", "#111111") else icon["hex"]
            s = 36 / 24
            b.append(f'<g class="fd" style="animation-delay:{d + 0.1:.2f}s" '
                     f'transform="translate({cx + tw/2 - 18:.1f} {cy + 12}) scale({s:.3f})">'
                     f'<path d="{icon["path"]}" fill="{fill}"/></g>')
        else:
            # no simple-icons logo (Zustand): monogram in an accent tile
            b.append(rect(cx + tw/2 - 18, cy + 12, 36, t["sq"][3], d + 0.1, r=9))
            b.append(text(cx + tw/2, cy + 38, name[0], 24, t["on_accent"], d + 0.15, "700", anchor="middle"))
        b.append(text(cx + tw/2, cy + 74, name, 19 if len(name) <= 11 else 16,
                      t["text"], d + 0.2, "700", anchor="middle"))
    return svg(W, H, "".join(b), "Stack")

def wrap(s, n):
    words, lines, cur = s.split(), [], ""
    for w_ in words:
        if len(cur) + len(w_) + 1 > n and cur:
            lines.append(cur); cur = w_
        else:
            cur = (cur + " " + w_).strip()
    if cur: lines.append(cur)
    return lines[:3]

def project(t, lang, p, idx):
    W, H = 630, 216
    b = [frame(t, W, H)]
    for k in range(4):
        b.append(rect(40 + k * 20, 34, 14, t["sq"][1 + (k % 3)], 0.2 + idx * 0.15 + k * 0.06, r=3))
    name = p["name"]
    size = 27 if len(name) <= 26 else 21
    b.append(text(40, 92, name, size, t["text"], 0.4 + idx * 0.15, "700"))
    for i, line in enumerate(wrap(p["desc"][lang], 52)):
        b.append(text(40, 128 + i * 30, line, 20, t["sub"], 0.6 + idx * 0.15 + i * 0.1))
    b.append(f'<circle class="fd" style="animation-delay:.9s" cx="48" cy="{H-34}" r="8" fill="#3178c6"/>')
    b.append(text(66, H - 27, p["language"], 19, t["text"], 0.95))
    tx = 196
    for tag in p["tags"]:
        wtag = 16 + len(tag) * 9.2
        if tx + wtag > W - 20: break
        b.append(f'<rect class="fd" style="animation-delay:1s" x="{tx}" y="{H-52}" width="{wtag}" '
                 f'height="34" rx="17" fill="none" stroke="{t["border"]}" stroke-width="2"/>')
        b.append(text(tx + wtag/2, H - 29, tag, 15, t["sub"], 1.05, anchor="middle"))
        tx += wtag + 8
    return svg(W, H, "".join(b), p["name"])

def link_btn(t, lang, link, idx):
    W, H = 300, 88
    b = [frame(t, W, H)]
    b.append(rect(24, 26, 36, t["sq"][3], 0.3 + idx * 0.12, r=9))
    b.append(text(42, 52, link["glyph"], 20, t["on_accent"], 0.45 + idx * 0.12, "700", anchor="middle"))
    label = link["label"]
    size = 20 if len(label) <= 14 else (17 if len(label) <= 20 else 14)
    b.append(text(76, 53, label, size, t["text"], 0.55 + idx * 0.12, "700"))
    return svg(W, H, "".join(b), label)

def footer(t, lang):
    W, H = 1280, 140
    b = [frame(t, W, H)]
    b.append(text(48, 60, "$ " + CFG["footer"]["command"], 24, t["text"], 0.2, "700"))
    n, s, gap = 44, 16, 6
    ox, oy = 48, 84
    for i in range(n):
        lvl = 1 + (i * 3 // n)
        b.append(rect(ox + i * (s + gap), oy, s, t["sq"][min(4, lvl)], 0.5 + i * 0.035, r=3))
    b.append(text(ox + n * (s + gap) + 24, oy + 15, CFG["footer"]["done"][lang], 21, t["sub"], 2.2))
    return svg(W, H, "".join(b), CFG["footer"]["command"])

def readme(lang):
    other = "pt" if lang == "en" else "en"
    flag = ("🇺🇸 **English** · 🇧🇷 [Português](README.pt-BR.md)" if lang == "en"
            else "🇺🇸 [English](README.md) · 🇧🇷 **Português**")
    def pic(name, alt, width):
        return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="cards/{name}-{lang}-dark.svg">'
                f'<img alt="{alt}" src="cards/{name}-{lang}-light.svg" width="{width}"></picture>')
    lines = [f'<p align="right">{flag}</p>', "",
             pic("header", "VITUALI — " + CFG["role"][lang], "100%"), "",
             pic("about", "About as a git log", "100%"), "",
             pic("stack", "Stack", "100%"), "",
             f"### {CFG['projectsTitle'][lang]}", ""]
    for i in range(0, 4, 2):
        row = []
        for p in CFG["projects"][i:i+2]:
            row.append(f'<a href="{p["url"]}">' + pic("project-" + p["name"], p["name"], "49%") + "</a>")
        lines += [" ".join(row), ""]
    row = []
    for i, l in enumerate(CFG["links"]):
        row.append(f'<a href="{l["url"]}">' + pic(f"link-{i}", l["label"], "23%") + "</a>")
    lines += [" ".join(row), "", pic("footer", "git push origin main — everything up-to-date", "100%"), ""]
    return "\n".join(lines)

def preview():
    sections = []
    for lang, lname in [("en", "English"), ("pt", "Português")]:
        for theme in ["dark", "light"]:
            bg = "#0d1117" if theme == "dark" else "#ffffff"
            fg = "#e6edf3" if theme == "dark" else "#1f2328"
            items = [f'<img src="cards/header-{lang}-{theme}.svg" width="100%">',
                     f'<img src="cards/about-{lang}-{theme}.svg" width="100%">',
                     f'<img src="cards/stack-{lang}-{theme}.svg" width="100%">']
            for i in range(0, 4, 2):
                items.append(" ".join(
                    f'<img src="cards/project-{p["name"]}-{lang}-{theme}.svg" width="49%">'
                    for p in CFG["projects"][i:i+2]))
            items.append(" ".join(f'<img src="cards/link-{i}-{lang}-{theme}.svg" width="23%">'
                                   for i in range(4)))
            items.append(f'<img src="cards/footer-{lang}-{theme}.svg" width="100%">')
            sections.append(
                f'<section style="background:{bg};color:{fg};padding:28px 0 40px">'
                f'<div style="width:880px;margin:0 auto;font-family:monospace">'
                f'<h2>{lname} · {theme}</h2>' + "<br>".join(items) + "</div></section>")
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'>"
            "<title>Vituali profile cards — preview</title></head>"
            "<body style='margin:0'>" + "".join(sections) + "</body></html>")

def main():
    count = 0
    for theme, t in THEMES.items():
        for lang in ["en", "pt"]:
            cards = {"header": header(t, lang), "about": about(t, lang),
                     "stack": stack(t, lang), "footer": footer(t, lang)}
            for i, p in enumerate(CFG["projects"]):
                cards["project-" + p["name"]] = project(t, lang, p, i)
            for i, l in enumerate(CFG["links"]):
                cards[f"link-{i}"] = link_btn(t, lang, l, i)
            for name, content in cards.items():
                (OUT / f"{name}-{lang}-{theme}.svg").write_text(content)
                count += 1
    (ROOT / "README.md").write_text(readme("en"))
    (ROOT / "README.pt-BR.md").write_text(readme("pt"))
    (ROOT / "preview.html").write_text(preview())
    print(f"{count} SVGs + README.md + README.pt-BR.md + preview.html")

if __name__ == "__main__":
    main()
