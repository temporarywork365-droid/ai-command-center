#!/usr/bin/env python3
"""
24/7 Cloud Cron Job (GitHub Actions / Local Task Scheduler):
1. Runs Daily AI & GitHub Radar
2. Auto-generates today's LinkedIn post & X thread via OpenRouter free models
3. Mirrors data/*.json into docs/data/ for 24/7 live GitHub Pages dashboard
"""

import shutil
from pathlib import Path
from engines import BASE_DIR, DATA_DIR, generate_social_posts, run_daily_radar

DOCS_DATA = BASE_DIR / "docs" / "data"
DOCS_DATA.mkdir(parents=True, exist_ok=True)

if __name__ == "__main__":
    print("[Daily Job] Running AI & GitHub Radar...")
    digest = run_daily_radar()
    print(f"  -> Found {len(digest['trending_repos'])} trending repos, {len(digest['ai_news'])} AI news, {len(digest['hf_models'])} HF models")

    if digest["trending_repos"]:
        top = digest["trending_repos"][0]
        pts = [
            f"{top['name']} ({top['stars']} stars): {top['description']}",
            f"Monetization / Use-Case: {top['monetization_angle']}",
        ]
        if digest["ai_news"]:
            pts.append(f"Today's AI Boom: {digest['ai_news'][0]['title']}")
        draft = generate_social_posts(topic=top["name"], context_points=pts, tone="hinglish")
        print(f"[Daily Job] Generated LinkedIn & X draft: {draft['id']}")

    for jf in DATA_DIR.glob("*.json"):
        shutil.copy2(jf, DOCS_DATA / jf.name)
    print(f"[Daily Job] Synced data/*.json -> {DOCS_DATA}")
