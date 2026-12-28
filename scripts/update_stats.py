"""Builds a GitHub stats card with a grade from the owner's public activity.

Run from the repository root:  python scripts/update_stats.py [username]
A GITHUB_TOKEN environment variable is used if present (it raises the API rate limit).

The grade uses the formula from the github-readme-stats project
(https://github.com/anuraghazra/github-readme-stats). It is not an official GitHub score.
"""
import datetime
import json
import math
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

from update_languages import FONT, THEMES, USER, write

ACCENT = {"light": "#FB8C00", "dark": "#1F6FEB"}
TRACK = {"light": "#EAEEF2", "dark": "#21262D"}
GRADES = [(1, "S"), (12.5, "A+"), (25, "A"), (37.5, "A-"), (50, "B+"), (62.5, "B"), (75, "B-"), (87.5, "C+"), (100, "C")]


def get(path):
    req = urllib.request.Request("https://api.github.com/" + path,
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-readme"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def count(kind, query):
    result = get(f"search/{kind}?per_page=1&q=" + urllib.parse.quote(query))
    if result.get("incomplete_results"):
        raise ValueError(f"GitHub returned incomplete results for: {query}")
    return result["total_count"]


def collect():
    year_ago = datetime.date.today() - datetime.timedelta(days=365)
    repos = get(f"users/{USER}/repos?per_page=100&type=owner")
    return {
        "stars": sum(r["stargazers_count"] for r in repos if not r["fork"]),
        "commits": count("commits", f"author:{USER} author-date:>={year_ago}"),
        "prs": count("issues", f"author:{USER} type:pr"),
        "issues": count("issues", f"author:{USER} type:issue"),
        "reviews": count("issues", f"reviewed-by:{USER} -author:{USER} type:pr"),
        "followers": get(f"users/{USER}")["followers"],
    }


def grade(s):
    """Returns (grade, percentile). A lower percentile is better: 10 means top 10%."""
    def exponential(x):
        return 1 - 2 ** -x

    def log_normal(x):
        return x / (1 + x)

    score = (2 * exponential(s["commits"] / 250) + 3 * exponential(s["prs"] / 50) + exponential(s["issues"] / 25)
             + exponential(s["reviews"] / 2) + 4 * log_normal(s["stars"] / 50) + log_normal(s["followers"] / 10)) / 12
    percentile = (1 - score) * 100
    return next(g for limit, g in GRADES if percentile <= limit), percentile


def card(theme, c, s, level, percentile):
    rows = [("Total stars", s["stars"]), ("Commits (last year)", s["commits"]), ("Pull requests", s["prs"]),
            ("Issues", s["issues"]), ("Followers", s["followers"])]
    text = "".join(
        f'<text x="24" y="{62 + i * 27}" {FONT} font-size="14" fill="{c["muted"]}">{name}</text>'
        f'<text x="270" y="{62 + i * 27}" {FONT} font-size="14" font-weight="700" text-anchor="end" fill="{c["text"]}">{value:,}</text>\n'
        for i, (name, value) in enumerate(rows))
    around = 2 * math.pi * 48
    filled = around * (100 - percentile) / 100
    label = f"GitHub grade {level}. " + ", ".join(f"{n}: {v}" for n, v in rows)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 495 195" width="495" height="195" role="img" aria-label="{label}">\n'
            f'<text x="24" y="30" {FONT} font-size="16" font-weight="700" fill="{ACCENT[theme]}">My GitHub grade</text>\n{text}'
            f'<circle cx="390" cy="92" r="48" fill="none" stroke="{TRACK[theme]}" stroke-width="7"/>\n'
            f'<circle cx="390" cy="92" r="48" fill="none" stroke="{ACCENT[theme]}" stroke-width="7" stroke-linecap="round" '
            f'stroke-dasharray="{filled:.1f} {around:.1f}" transform="rotate(-90 390 92)"/>\n'
            f'<text x="390" y="104" {FONT} font-size="34" font-weight="800" text-anchor="middle" fill="{c["text"]}">{level}</text>\n'
            f'<text x="390" y="170" {FONT} font-size="12" text-anchor="middle" fill="{c["muted"]}">S is the top grade, C the lowest</text>\n</svg>\n')


def main():
    try:
        s = collect()
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        print(f"could not read GitHub stats, leaving the card unchanged: {error}", file=sys.stderr)
        return
    level, percentile = grade(s)
    for theme, c in THEMES.items():
        write("stats", theme, card(theme, c, s, level, percentile))
    print(f"grade {level} (percentile {percentile:.1f})", s)


if __name__ == "__main__":
    main()
