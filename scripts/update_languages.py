"""Builds a minimal language chart from the owner's own public, non-fork repositories.

Run from the repository root:  python scripts/update_languages.py [username]
A GITHUB_TOKEN environment variable is used if present (it raises the API rate limit).
Real data only: it sums the byte counts GitHub reports for each repository.
"""
import html
import json
import os
import sys
import urllib.request

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "profile")
FONT = "font-family=\"-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif\""

# GitHub's own text colours for each theme.
THEMES = {
    "dark": dict(text="#F0F6FC", muted="#9198A1"),
    "light": dict(text="#1F2328", muted="#59636E"),
}
# The colours GitHub shows next to each language.
COLORS = {
    "Python": "#3572A5", "JavaScript": "#F1E05A", "TypeScript": "#3178C6", "CSS": "#663399",
    "HTML": "#E34C26", "Java": "#B07219", "Jupyter Notebook": "#DA5B0B", "Shell": "#89E051",
    "SCSS": "#C6538C", "C": "#555555", "C++": "#F34B7D", "C#": "#178600", "PHP": "#4F5D95",
    "Go": "#00ADD8", "Rust": "#DEA584", "Kotlin": "#A97BFF", "Dart": "#00B4AB",
    "Solidity": "#AA6746", "Dockerfile": "#384D54",
}
OTHER = "#8B949E"

USER = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GITHUB_REPOSITORY_OWNER", "isaad-ui")
LIMIT = 5


def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-readme"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def collect():
    totals = {}
    repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner")
    for repo in repos:
        if repo.get("fork"):
            continue
        for lang, size in get(repo["languages_url"]).items():
            totals[lang] = totals.get(lang, 0) + size
    return totals


def write(name, theme, text):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f"{name}-{theme}.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def chart(c, rows):
    W = 480
    H = 30 + ((len(rows) - 1) // 3) * 22 + 10
    shown = sum(p for _, p in rows)
    x = 0
    bar, legend = [], []
    for i, (name, pct) in enumerate(rows):
        color = COLORS.get(name, OTHER)
        w = W * pct / shown
        bar.append(f'<rect x="{x:.1f}" y="0" width="{w:.1f}" height="8" fill="{color}"/>')
        x += w
        lx, ly = (i % 3) * 160, 30 + (i // 3) * 22
        legend.append(f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4" fill="{color}"/>'
                      f'<text x="{lx + 15}" y="{ly}" {FONT} font-size="12" font-weight="600" fill="{c["text"]}">'
                      f'{html.escape(name)} <tspan font-weight="400" fill="{c["muted"]}">{pct:.1f}%</tspan></text>')
    label = html.escape(", ".join(f"{n} {p:.1f}%" for n, p in rows))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
            f'aria-label="Languages across my public repositories: {label}">\n'
            f'<clipPath id="bar"><rect width="{W}" height="8" rx="4"/></clipPath>\n'
            f'<g clip-path="url(#bar)">' + "".join(bar) + "</g>\n" + "\n".join(legend) + "\n</svg>\n")


def main():
    totals = collect()
    total = sum(totals.values())
    if not total:
        print("no language data found; leaving the chart unchanged")
        return
    ranked = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)
    top = ranked[:LIMIT]
    rows = [(n, s / total * 100) for n, s in top]
    rest = 100 - sum(p for _, p in rows)
    if rest >= 0.05:
        rows.append(("Other", rest))
    for theme, c in THEMES.items():
        write("languages", theme, chart(c, rows))
    print("languages:", ", ".join(f"{n} {p:.1f}%" for n, p in rows))


if __name__ == "__main__":
    main()
