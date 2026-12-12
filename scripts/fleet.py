#!/usr/bin/env python3
"""Agent Fleet: profile README game + live terminal SVG. Stdlib only.

Visitors open an issue titled "deploy|<role>"; the workflow adds their agent
to data/fleet.json and re-renders assets/terminal.svg and the README sections.
"""
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request
from xml.etree import ElementTree as ET

USER = "hkaanturgut"
FLEET = "data/fleet.json"
SVG = "assets/terminal.svg"
README = "README.md"
ROLES = {  # role -> colour
    "planner": "#a78bfa", "coder": "#38bdf8", "reviewer": "#f472b6",
    "tester": "#facc15", "sre": "#f87171", "finops": "#4ade80", "security": "#fb923c",
}
TITLE_RE = re.compile(r"^deploy\|(" + "|".join(ROLES) + r")$")
LOGIN_RE = re.compile(r"^[A-Za-z0-9-]{1,39}$")


def gh(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": USER}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request("https://api.github.com" + path, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def load():
    try:
        with open(FLEET) as f:
            return json.load(f)
    except FileNotFoundError:
        return {"agents": []}


def deploy(fleet, title, login):
    m = TITLE_RE.match(title.strip().lower())
    if not m or not LOGIN_RE.match(login):
        return ""
    role = m.group(1)
    fleet["agents"] = [a for a in fleet["agents"] if a["user"] != login]
    fleet["agents"].append({"user": login, "role": role,
                            "at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")})
    return role


def stats():
    try:
        u = gh(f"/users/{USER}")
        repos = [r for r in gh(f"/users/{USER}/repos?per_page=100&type=owner")
                 if not r["fork"] and r["name"] != USER]
        latest = max(repos, key=lambda r: r["pushed_at"])["name"]
        return {"followers": u["followers"], "repos": u["public_repos"],
                "stars": sum(r["stargazers_count"] for r in repos), "latest": latest}
    except Exception as e:  # keep rendering even if the API hiccups
        print("stats failed:", e, file=sys.stderr)
        return None


def posts(n=3):
    try:
        with urllib.request.urlopen("https://hkaanturgut.com/rss.xml", timeout=20) as r:
            root = ET.parse(r).getroot()
        return [(i.findtext("title"), i.findtext("link")) for i in root.iter("item")][:n]
    except Exception as e:
        print("rss failed:", e, file=sys.stderr)
        return None


def splice(text, tag, body):
    start, end = f"<!-- {tag}:START -->", f"<!-- {tag}:END -->"
    return re.sub(re.escape(start) + ".*?" + re.escape(end),
                  lambda _: f"{start}\n{body}\n{end}", text, flags=re.S)


def render_svg(fleet, s):
    agents = fleet["agents"]
    last = agents[-1] if agents else None
    P, C, D, G = "#4ade80", "#e5e7eb", "#94a3b8", "#38bdf8"
    lines = [
        [("kaan@toronto:~$ ", P), ("whoami", C)],
        [("Kaan Turgut · Forward Deployed Engineer @ Lenovo · Microsoft AI MVP", G)],
        [("kaan@toronto:~$ ", P), ("agent status --live", C)],
        [("✔ mission   ", P), ("take AI from demo to production", C)],
        [("✔ builds    ", P), ("agents · MCP · Foundry · Claude · Copilot · Terraform", C)],
        [("✔ stage     ", P), ("25+ talks & workshops · every session ships with code", C)],
        [("✔ github    ", P), (f"{s['followers']} followers · {s['stars']} stars · {s['repos']} repos", C)],
        [("✔ shipping  ", P), (s["latest"], "#facc15")],
        [("kaan@toronto:~$ ", P), ("fleet ls", C)],
        [(f"{len(agents)} agents deployed by visitors", C),
         (f"  · last: @{last['user']} ({last['role']})" if last else "  · be the first!", D)],
    ]
    y0, lh = 62, 25
    out = []
    for i, parts in enumerate(lines):
        spans = "".join(f'<tspan fill="{c}">{html.escape(t)}</tspan>' for t, c in parts)
        out.append(f'<text x="24" y="{y0 + i * lh}" class="l" '
                   f'style="animation-delay:{0.35 + i * 0.45:.2f}s">{spans}</text>')
    gy = y0 + len(lines) * lh - 8
    gd = 0.35 + len(lines) * 0.45
    shown = agents[-40:]
    for k in range(40):
        a = shown[k] if k < len(shown) else None
        fill = ROLES[a["role"]] if a else "none"
        cls = "p" if a is not None and a is last else "g"
        out.append(f'<rect x="{24 + k * 20}" y="{gy}" width="14" height="14" rx="3" '
                   f'fill="{fill}" stroke="#334155" class="{cls}" '
                   f'style="animation-delay:{gd + k * 0.03:.2f}s"/>')
    cy = gy + 44
    out.append(f'<text x="24" y="{cy}" class="l" style="animation-delay:{gd + 1.4:.2f}s">'
               f'<tspan fill="{P}">kaan@toronto:~$ </tspan>'
               f'<tspan class="c" fill="{C}">█</tspan></text>')
    h = cy + 26
    css = ("text{font:15px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre}"
           ".l,.g{opacity:0;animation:in .35s ease-out forwards}"
           ".p{opacity:1;animation:pulse 1.6s ease-in-out infinite}"
           ".c{animation:blink 1s steps(1) infinite}"
           "@keyframes in{to{opacity:1}}@keyframes pulse{0%,100%{opacity:1}50%{opacity:.3}}"
           "@keyframes blink{50%{opacity:0}}")
    head = (f'<rect width="860" height="{h}" rx="12" fill="#0b1120" stroke="#1e293b"/>'
            '<circle cx="22" cy="20" r="6" fill="#f87171"/>'
            '<circle cx="42" cy="20" r="6" fill="#facc15"/>'
            '<circle cx="62" cy="20" r="6" fill="#4ade80"/>'
            '<text x="430" y="25" text-anchor="middle" fill="#64748b" '
            'style="font-size:13px">kaan@toronto — agent fleet</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="860" height="{h}" '
            f'viewBox="0 0 860 {h}"><style>{css}</style>{head}\n'
            + "\n".join(out) + "\n</svg>\n")


def render_readme(text, fleet, blog):
    agents = fleet["agents"]
    counts = {r: sum(a["role"] == r for a in agents) for r in ROLES}
    top = max(counts, key=counts.get) if agents else None
    crew = " ".join(f'<a href="https://github.com/{a["user"]}" title="@{a["user"]} · {a["role"]}">'
                    f'<img src="https://github.com/{a["user"]}.png?size=64" width="36" height="36"/></a>'
                    for a in reversed(agents[-12:]))
    body = (f"**{len(agents)}** agents deployed"
            + (f" · most wanted role: **{top}** ({counts[top]})" if top else "")
            + (f"<br/>\n{crew}" if crew else "<br/>\n_No agents yet. Be the first one!_"))
    text = splice(text, "FLEET", body)
    if blog:
        text = splice(text, "BLOG", "\n".join(f"- [{html.escape(t)}]({l})" for t, l in blog))
    return text


def main():
    fleet = load()
    if len(sys.argv) == 4 and sys.argv[1] == "deploy":
        role = deploy(fleet, sys.argv[2], sys.argv[3])
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write(f"role={role}\n")
    s = stats()
    if s:
        fleet["stats"] = s
    s = fleet.get("stats") or {"followers": "?", "stars": "?", "repos": "?", "latest": "?"}
    with open(SVG, "w") as f:
        f.write(render_svg(fleet, s))
    with open(README) as f:
        text = f.read()
    with open(README, "w") as f:
        f.write(render_readme(text, fleet, posts()))
    with open(FLEET, "w") as f:
        json.dump(fleet, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main()
