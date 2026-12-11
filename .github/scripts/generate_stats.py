import math
import os
import urllib.request
import json
from datetime import datetime, timezone

USERNAME = "RyanBadai"
TOKEN = os.environ.get("GITHUB_TOKEN", "")

LANG_COLORS = {
    "Python": "#3572A5",
    "Jupyter Notebook": "#DA5B0B",
    "HTML": "#e34c26",
    "CSS": "#f06292",
    "JavaScript": "#f1e05a",
    "TypeScript": "#a855f7",
    "Rust": "#dea584",
    "C++": "#f34b7d",
    "Shell": "#89e051",
}

def gh_graphql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "GitHub-Profile-Stats",
        },
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))

query = """
query($login: String!) {
  user(login: $login) {
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
    }
    pullRequests {
      totalCount
    }
  }
}
"""

res = gh_graphql(query, {"login": USERNAME})["data"]["user"]
repos = res["repositories"]["totalCount"]
commits = (
    res["contributionsCollection"]["totalCommitContributions"]
    + res["contributionsCollection"]["restrictedContributionsCount"]
)
prs = res["pullRequests"]["totalCount"]
stars = sum(r["stargazerCount"] for r in res["repositories"]["nodes"])

lang_sizes = {}
lang_colors_api = {}
for repo in res["repositories"]["nodes"]:
    for edge in repo["languages"]["edges"]:
        name = edge["node"]["name"]
        lang_sizes[name] = lang_sizes.get(name, 0) + edge["size"]
        if edge["node"]["color"]:
            lang_colors_api[name] = edge["node"]["color"]

sorted_langs = sorted(lang_sizes.items(), key=lambda x: x[1], reverse=True)[:5]
total_bytes = sum(s for _, s in sorted_langs) or 1

langs = []
for name, size in sorted_langs:
    pct = (size / total_bytes) * 100
    color = LANG_COLORS.get(name, lang_colors_api.get(name, "#10b981"))
    langs.append((name, pct, color))

# Radar chart coordinates (center: 230, 205, max radius: 95)
cx, cy, max_r = 230, 205, 95
n = max(len(langs), 3)
angles = [(-math.pi / 2) + (2 * math.pi * i / n) for i in range(n)]

grid_polygons = []
for level in [0.25, 0.5, 0.75, 1.0]:
    pts = [
        f"{cx + max_r * level * math.cos(a):.1f},{cy + max_r * level * math.sin(a):.1f}"
        for a in angles
    ]
    grid_polygons.append(
        f'<polygon points="{" ".join(pts)}" fill="none" stroke="#2d333b" stroke-width="1"/>'
    )

axes_lines = [
    f'<line x1="{cx}" y1="{cy}" x2="{cx + max_r * math.cos(a):.1f}" y2="{cy + max_r * math.sin(a):.1f}" stroke="#2d333b" stroke-width="1"/>'
    for a in angles
]

max_sqrt = max((math.sqrt(l[1]) for l in langs), default=1) or 1
data_pts = []
dots = []
labels = []

for i, (name, pct, _) in enumerate(langs):
    a = angles[i]
    r = (math.sqrt(pct) / max_sqrt) * (max_r * 0.92)
    px = cx + r * math.cos(a)
    py = cy + r * math.sin(a)
    data_pts.append(f"{px:.1f},{py:.1f}")
    dots.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.5" fill="#10e8a6"/>')

    lx = cx + (max_r + 24) * math.cos(a)
    ly = cy + (max_r + 20) * math.sin(a)
    anchor = "middle"
    if math.cos(a) > 0.25:
        anchor = "start"
    elif math.cos(a) < -0.25:
        anchor = "end"
    short_name = "Jupyter" if name == "Jupyter Notebook" else name
    labels.append(
        f'<text x="{lx:.1f}" y="{ly:.1f}" fill="#e6edf3" font-size="13" text-anchor="{anchor}" dominant-baseline="middle">{short_name}</text>'
    )

# Stacked bar + progress bars on right panel (x: 495..890)
bar_x, bar_w = 495, 395
curr_x = bar_x
stacked_segs = []
for name, pct, color in langs:
    seg_w = (pct / 100) * bar_w
    stacked_segs.append(
        f'<rect x="{curr_x:.1f}" y="78" width="{max(seg_w, 2):.1f}" height="8" rx="3" fill="{color}"/>'
    )
    curr_x += seg_w

lang_rows = []
for i, (name, pct, color) in enumerate(langs):
    y = 122 + i * 44
    pct_str = f"{pct:.0f}%" if pct >= 10 else f"{pct:.1f}%"
    fill_w = max((pct / 100) * bar_w, 4)
    lang_rows.append(f"""
    <circle cx="{bar_x + 6}" cy="{y - 4}" r="6" fill="{color}"/>
    <text x="{bar_x + 22}" y="{y}" fill="#e6edf3" font-size="14">{name}</text>
    <text x="{bar_x + bar_w}" y="{y}" fill="#10e8a6" font-size="14" text-anchor="end">{pct_str}</text>
    <rect x="{bar_x}" y="{y + 10}" width="{bar_w}" height="5" rx="2.5" fill="#21262d"/>
    <rect x="{bar_x}" y="{y + 10}" width="{fill_w:.1f}" height="5" rx="2.5" fill="{color}"/>
    """)

today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

svg = f"""<svg width="920" height="465" viewBox="0 0 920 465" fill="none" xmlns="http://www.w3.org/2000/svg">
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
  </style>
  <rect width="920" height="465" rx="12" fill="#0d1117"/>

  <!-- Left Card: Language Radar -->
  <rect x="12" y="12" width="442" height="332" rx="10" fill="#0d1117" stroke="#e6edf3" stroke-width="1.5"/>
  <text x="34" y="46" fill="#10e8a6" font-size="18" font-weight="600">Language radar</text>
  {"".join(grid_polygons)}
  {"".join(axes_lines)}
  <polygon points="{" ".join(data_pts)}" fill="#10e8a6" fill-opacity="0.22" stroke="#10e8a6" stroke-width="2.5"/>
  {"".join(dots)}
  {"".join(labels)}
  <text x="34" y="326" fill="#c9d1d9" font-size="13">Code proportion by language, square root scale</text>

  <!-- Right Card: Top Languages -->
  <rect x="466" y="12" width="442" height="332" rx="10" fill="#0d1117" stroke="#e6edf3" stroke-width="1.5"/>
  <text x="495" y="46" fill="#10e8a6" font-size="18" font-weight="600">Top languages</text>
  {"".join(stacked_segs)}
  {"".join(lang_rows)}
  <text x="495" y="326" fill="#c9d1d9" font-size="13">updated on {today}</text>

  <!-- Bottom Card: Summary Stats -->
  <rect x="12" y="358" width="896" height="95" rx="10" fill="#0d1117" stroke="#e6edf3" stroke-width="1.5"/>

  <text x="36" y="388" fill="#c9d1d9" font-size="13">Repositories</text>
  <text x="36" y="432" fill="#10e8a6" font-size="28" font-weight="600">{repos}</text>
  <line x1="236" y1="376" x2="236" y2="436" stroke="#30363d" stroke-width="1"/>

  <text x="260" y="388" fill="#c9d1d9" font-size="13">Commits this year</text>
  <text x="260" y="432" fill="#10e8a6" font-size="28" font-weight="600">{commits}</text>
  <line x1="460" y1="376" x2="460" y2="436" stroke="#30363d" stroke-width="1"/>

  <text x="484" y="388" fill="#c9d1d9" font-size="13">Pull requests</text>
  <text x="484" y="432" fill="#10e8a6" font-size="28" font-weight="600">{prs}</text>
  <line x1="684" y1="376" x2="684" y2="436" stroke="#30363d" stroke-width="1"/>

  <text x="708" y="388" fill="#c9d1d9" font-size="13">Stars earned</text>
  <text x="708" y="432" fill="#10e8a6" font-size="28" font-weight="600">{stars}</text>
</svg>
"""

os.makedirs("assets", exist_ok=True)
with open("assets/languages-activity.svg", "w", encoding="utf-8") as f:
    f.write(svg)
