"""Draw one project card per repo: description, a language ring and chips, stars
and last push, all from GitHub's API so the ring and chips always agree.

Usage: python cards.py <out-dir>   (needs GITHUB_TOKEN)
"""
import json
import math
import os
import sys
import textwrap
import urllib.request
from datetime import datetime, timezone
from html import escape

USER = "ManveerAnand"
# (output name, repo, accent from the README palette)
CARDS = [("voicelink", "VoiceLink", "779dff"), ("bolbot", "BOLBOT", "5eead4"),
         ("asha-didi", "asha-didi", "fcca1b"), ("articulate3d", "articulate3D", "c084fc")]
INK, DIM = "#edf4ff", "#93a6c4"
W, H = 406, 174
R, CIRC = 25, 2 * math.pi * 25
MONO = "'JetBrains Mono',ui-monospace,'SF Mono',Consolas,monospace"


def fetch():
    parts = " ".join(
        f'r{i}: repository(owner:"{USER}", name:"{repo}") {{ name description stargazerCount pushedAt '
        "languages(first:10, orderBy:{field:SIZE, direction:DESC}) "
        "{ totalSize edges { size node { name color } } } }"
        for i, (_, repo, _) in enumerate(CARDS))
    req = urllib.request.Request(
        "https://api.github.com/graphql", json.dumps({"query": "{" + parts + "}"}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-readme-cards"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)["data"]
    out = {}
    for i, (_, repo, _) in enumerate(CARDS):
        d = data[f"r{i}"]
        total = d["languages"]["totalSize"] or 1
        d["langs"] = [(e["node"]["name"], e["node"]["color"] or "#8b949e", e["size"] / total)
                      for e in d["languages"]["edges"]]
        out[repo] = d
    return out


def ago(iso, now):
    days = (now - datetime.fromisoformat(iso.replace("Z", "+00:00"))).days
    if days < 1:
        return "today"
    if days < 30:
        return f"{days}d ago"
    if days < 365:
        return f"{days // 30}mo ago"
    return f"{days // 365}y ago"


def ring(cx, cy, langs):
    shown = langs[:4]
    rest = 1 - sum(s for _, _, s in shown)
    if rest > 0.005:
        shown = shown + [("Other", "#6e7681", rest)]
    out = [f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="#1e2a44" stroke-width="8"/>']
    start = 0.0
    for i, (_, color, share) in enumerate(shown):
        seg = share * CIRC
        out.append(
            f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{color}" stroke-width="8" '
            f'stroke-dasharray="{seg:.2f} {CIRC - seg:.2f}" transform="rotate({start * 360 - 90:.2f} {cx} {cy})">'
            f'<animate attributeName="stroke-dasharray" from="0 {CIRC:.2f}" to="{seg:.2f} {CIRC - seg:.2f}" '
            f'dur=".6s" begin="{0.4 + i * 0.15:.2f}s" fill="freeze"/></circle>')
        start += share
    top = langs[0] if langs else ("", "#8b949e", 0)
    out.append(f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" font-family="{MONO}" font-size="11" '
               f'font-weight="700" fill="{INK}">{top[2] * 100:.0f}%</text>'
               f'<text x="{cx}" y="{cy + 43}" text-anchor="middle" font-family="{MONO}" fill="{DIM}">'
               f'<tspan font-size="10" font-weight="700">{escape(top[0])}</tspan>'
               f'<tspan x="{cx}" dy="11" font-size="8" fill-opacity=".7">top language</tspan></text>')
    return "".join(out)


def chips(x0, y, langs):
    langs = [lang for lang in langs if lang[2] >= 0.005]  # "0%" chips say nothing
    out, x = [], x0
    for i, (name, color, share) in enumerate(langs):
        label = f"{name} {share * 100:.0f}%"
        w = 22 + 5.1 * len(label)
        more = f"+{len(langs) - i} more"
        # Leave room for a "+N more" chip unless this is the last language.
        limit = x0 + 282 - (0 if i == len(langs) - 1 else 8 + 5.1 * len(more))
        if x + w > limit:
            out.append(f'<text x="{x + 4:.1f}" y="{y + 12.5}" font-family="{MONO}" font-size="8.5" '
                       f'fill="{DIM}">{more}</text>')
            break
        out.append(
            f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="18" rx="9" fill="{color}" fill-opacity=".14" '
            f'stroke="{color}" stroke-opacity=".55"/>'
            f'<circle cx="{x + 10:.1f}" cy="{y + 9}" r="3.5" fill="{color}" stroke="{INK}" stroke-width=".6"/>'
            f'<text x="{x + 17:.1f}" y="{y + 12.5}" font-family="{MONO}" font-size="8.5" fill="{INK}">'
            f'{escape(label)}</text>')
        x += w + 5
    return "".join(out)


def card(repo, accent, delay, now):
    langs = repo["langs"]
    accent = "#" + accent
    lines = textwrap.wrap(repo["description"] or "", 37)[:2]
    if len(textwrap.wrap(repo["description"] or "", 37)) > 2:
        lines[1] = lines[1][:36].rstrip() + "…"
    desc = "".join(f'<text x="24" y="{85 + 16 * i}" font-family="{MONO}" font-size="11.5" fill="{DIM}">'
                   f'{escape(t)}</text>' for i, t in enumerate(lines))
    fresh = (now - datetime.fromisoformat(repo["pushedAt"].replace("Z", "+00:00"))).days < 7
    dot = "#8ed345" if fresh else DIM
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">
<title>{escape(repo["name"])}</title>
<defs><radialGradient id="glow" cx="90%" cy="0%" r="95%"><stop offset="0" stop-color="{accent}" stop-opacity=".22"/><stop offset="1" stop-color="{accent}" stop-opacity="0"/></radialGradient></defs>
<style>.cur{{animation:blink 1s steps(1) infinite}}@keyframes blink{{50%{{opacity:0}}}}
.in{{animation:in .6s ease-out {delay}s both}}@keyframes in{{from{{opacity:0;transform:translateY(6px)}}}}
.edge{{animation:glow 3s ease-in-out {delay}s infinite}}@keyframes glow{{0%,100%{{stroke-opacity:.5}}50%{{stroke-opacity:1}}}}
@media (prefers-reduced-motion:reduce){{.cur,.in,.edge{{animation:none}}}}</style>
<rect width="{W}" height="{H}" fill="#0d1117"/>
<g class="in">
<rect x="6" y="6" width="394" height="162" rx="13" fill="#0f1424"/>
<rect x="6" y="6" width="394" height="162" rx="13" fill="url(#glow)"/>
<rect class="edge" x="7" y="7" width="392" height="160" rx="12" fill="none" stroke="{accent}" stroke-width="2"/>
<line x1="7" y1="38" x2="399" y2="38" stroke="{accent}" stroke-opacity=".35"/>
<text x="22" y="26" font-family="{MONO}" font-size="10.5" fill="{DIM}"><tspan fill="{accent}">• </tspan>{USER}/{escape(repo["name"])}</text>
<circle cx="384" cy="22" r="4" fill="{dot}" fill-opacity="{1 if fresh else .5}"/>
<text x="24" y="64" font-family="{MONO}" font-size="16.5" font-weight="700" fill="{INK}">{escape(repo["name"])}<tspan class="cur" fill="{accent}"> _</tspan></text>
{desc}
{chips(24, 118, langs)}
<text x="24" y="156" font-family="{MONO}" font-size="11" fill="{DIM}"><tspan fill="{accent}">★</tspan> {repo["stargazerCount"]}<tspan fill-opacity=".7" dx="12">updated {ago(repo["pushedAt"], now)}</tspan></text>
{ring(354, 88, langs)}
</g>
</svg>'''


def build(repos, out_dir, now=None):
    now = now or datetime.now(timezone.utc)
    for i, (name, repo, accent) in enumerate(CARDS):
        with open(os.path.join(out_dir, f"card-{name}.svg"), "w", encoding="utf-8") as f:
            f.write(card(repos[repo], accent, i * 0.2, now))
        print(f"card-{name}.svg  " + ", ".join(f"{n} {s * 100:.0f}%" for n, _, s in repos[repo]["langs"]))


if __name__ == "__main__":
    d = sys.argv[1] if len(sys.argv) > 1 else "dist"
    os.makedirs(d, exist_ok=True)
    build(fetch(), d)
