#!/usr/bin/env python3
"""Update bilingual public repository tables in the GitHub profile README."""

import json
import os
import re
import sys
import urllib.request

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "CreweMin")
PROFILE_REPO = USERNAME.lower()
README_PATH = os.environ.get("README_PATH", "README.md")
TOKEN = os.environ.get("GITHUB_TOKEN", "")


def fetch_public_repos(username: str) -> list[dict]:
    url = (
        f"https://api.github.com/users/{username}/repos"
        "?type=public&sort=pushed&direction=desc&per_page=100"
    )
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{username}-profile-updater",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        repos = json.loads(resp.read().decode("utf-8"))

    return [
        repo
        for repo in repos
        if not repo.get("fork")
        and not repo.get("archived")
        and repo.get("name", "").lower() != PROFILE_REPO
    ]


def escape_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()


def build_table(repos: list[dict], lang: str) -> str:
    if lang == "ja":
        header = "| リポジトリ | 説明 | 言語 | 更新日 |\n| --- | --- | --- | --- |"
        empty = "_現在表示できる公開リポジトリはありません。_"
    else:
        header = "| Repository | Description | Language | Updated |\n| --- | --- | --- | --- |"
        empty = "_No public repositories found yet._"

    if not repos:
        return empty

    rows = [header]
    for repo in repos:
        name = repo["name"]
        html_url = repo["html_url"]
        desc = escape_cell(repo.get("description") or "") or "—"
        language = escape_cell(repo.get("language") or "") or "—"
        pushed_at = (repo.get("pushed_at") or repo.get("updated_at") or "")[:10] or "—"
        rows.append(f"| [{name}]({html_url}) | {desc} | {language} | {pushed_at} |")

    return "\n".join(rows)


def replace_section(content: str, marker: str, body: str) -> str:
    start = f"<!-- {marker}:START -->"
    end = f"<!-- {marker}:END -->"
    pattern = re.compile(
        rf"({re.escape(start)}\n).*?(\n{re.escape(end)})",
        re.DOTALL,
    )
    if not pattern.search(content):
        raise ValueError(f"Markers {start} / {end} not found in {README_PATH}")
    return pattern.sub(lambda m: f"{m.group(1)}{body}{m.group(2)}", content, count=1)


def main() -> int:
    repos = fetch_public_repos(USERNAME)
    with open(README_PATH, "r", encoding="utf-8") as f:
        original = f.read()

    updated = replace_section(original, "PROJECTS_EN", build_table(repos, "en"))
    updated = replace_section(updated, "PROJECTS_JA", build_table(repos, "ja"))

    if updated == original:
        print("README.md is already up to date.")
        return 0

    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(updated)

    print(f"Updated {README_PATH} with {len(repos)} public repository(ies).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
