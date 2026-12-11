"""Rewrite the "Latest work" section of README.md from the owner's public repos.

Runs in GitHub Actions. Uses only the standard library.
Env: GITHUB_TOKEN (optional, raises the rate limit), OWNER, LIMIT, EXCLUDE.
"""

import json
import os
import re
import urllib.request

OWNER = os.environ.get("OWNER", "AEX0TIC")
LIMIT = int(os.environ.get("LIMIT", "4"))
# Repos already shown under "Featured projects" (comma-separated, case-insensitive).
EXCLUDE = {n.strip().lower() for n in os.environ.get("EXCLUDE", "").split(",") if n.strip()}
README = "README.md"
START, END = "<!-- LATEST-WORK:START -->", "<!-- LATEST-WORK:END -->"


def fetch_repos():
    url = f"https://api.github.com/users/{OWNER}/repos?per_page=100&sort=pushed&type=owner"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def render(repos):
    keep = [
        r for r in repos
        if not r["fork"] and not r["archived"] and not r["private"]
        and r["name"].lower() != OWNER.lower()
        and r["name"].lower() not in EXCLUDE
    ][:LIMIT]
    lines = []
    for r in keep:
        line = f"- **[{r['name']}]({r['html_url']})**"
        desc = (r.get("description") or "").strip().replace("|", "/")
        if desc:
            if len(desc) > 90:
                desc = desc[:87].rstrip() + "..."
            line += f": {desc}"
        if r.get("language"):
            line += f" · `{r['language']}`"
        if r.get("stargazers_count"):
            line += f" · ★ {r['stargazers_count']}"
        lines.append(line)
    return "\n".join(lines)


def main(repos=None):
    body = render(repos if repos is not None else fetch_repos())
    if not body:
        print("No repositories found; leaving README unchanged.")
        return
    with open(README, encoding="utf-8") as f:
        text = f.read()
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    if not pattern.search(text):
        raise SystemExit("Markers not found in README.md")
    new = pattern.sub(lambda _: f"{START}\n{body}\n{END}", text)
    if new != text:
        with open(README, "w", encoding="utf-8") as f:
            f.write(new)
        print("README updated.")
    else:
        print("README already up to date.")


if __name__ == "__main__":
    main()
