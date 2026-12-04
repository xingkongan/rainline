# -*- coding: utf-8 -*-
"""推送 E:\\rainline-pages 到 GitHub 并开启 Pages。
前提：用户已把 token 写入 E:\\rainline-pages\\.token.txt（仓库已 .gitignore 该文件）。
"""
import json
import pathlib
import subprocess
import sys
import time
import urllib.error
import urllib.request

TOK_PATH = pathlib.Path(r"E:\rainline-pages\.token.txt")
REPO = "rainline"


def api(tok, method, path, data=None):
    req = urllib.request.Request(
        "https://api.github.com" + path,
        data=json.dumps(data).encode() if data else None,
        method=method,
        headers={
            "Authorization": "Bearer " + tok,
            "Accept": "application/vnd.github+json",
            "User-Agent": "dsh",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        try:
            body = json.loads(body)
        except Exception:
            pass
        return e.code, body


def main():
    if not TOK_PATH.exists():
        print("NO_TOKEN: 先把 token 写进 E:\\rainline-pages\\.token.txt")
        return 0
    tok = TOK_PATH.read_text(encoding="utf-8").strip()
    if not tok.startswith(("ghp_", "github_pat_", "gho_")):
        print("BAD_TOKEN_FORMAT:", tok[:8])
        return 0

    st, me = api(tok, "GET", "/user")
    if st != 200:
        print("AUTH_FAIL:", st, me)
        return 0
    user = me["login"]
    print("whoami:", user)

    st, d = api(tok, "GET", f"/repos/{user}/{REPO}")
    if st == 404:
        st, d = api(tok, "POST", "/user/repos", {
            "name": REPO, "private": False, "auto_init": False,
            "description": "RAINLINE — 雨夜霓虹高架无尽生存赛（单文件网页游戏）",
        })
        print("create:", st, d.get("full_name") if isinstance(d, dict) else d)
    else:
        print("repo exists:", st, d.get("full_name") if isinstance(d, dict) else d)
    if st not in (200, 201):
        return 0

    repo_dir = str(TOK_PATH.parent)
    url = f"https://x-access-token:{tok}@github.com/{user}/{REPO}.git"
    subprocess.run(["git", "-C", repo_dir, "remote", "remove", "origin"], capture_output=True)
    subprocess.run(["git", "-C", repo_dir, "remote", "add", "origin", url], check=False)
    subprocess.run(["git", "-C", repo_dir, "branch", "-M", "main"], check=False)
    r = subprocess.run(["git", "-C", repo_dir, "push", "-f", "origin", "main"],
                       capture_output=True, text=True)
    print("push:", r.returncode, (r.stderr or r.stdout).replace(tok, "***")[-400:])
    if r.returncode != 0:
        return 0

    st, d = api(tok, "POST", f"/repos/{user}/{REPO}/pages",
                {"source": {"branch": "main", "path": "/"}})
    print("pages:", st, d.get("html_url") if isinstance(d, dict) else d)

    site = f"https://{user.lower()}.github.io/{REPO}/"
    for i in range(20):
        time.sleep(10)
        try:
            with urllib.request.urlopen(site, timeout=20) as r2:
                body = r2.read()
                print(f"check {i}: {r2.status} {len(body)}B")
                if r2.status == 200 and len(body) > 100000:
                    print("LIVE:", site)
                    return 0
        except Exception as e:
            print(f"check {i}: {type(e).__name__}")
    print("NOT_LIVE_YET:", site)
    return 0


if __name__ == "__main__":
    sys.exit(main())