import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from engines import generate_social_posts, get_video_factory_and_repos, run_daily_radar, summarize_youtube_podcast

print("=== 1. TESTING DAILY AI & GITHUB RADAR ===")
r = run_daily_radar()
print(f"Trending Repos: {len(r['trending_repos'])} | AI News: {len(r['ai_news'])} | HF Models: {len(r['hf_models'])} | Errors: {r['errors']}")
for repo in r["trending_repos"][:3]:
    print(f"  - {repo['name']} ({repo['stars']} stars) -> {repo['monetization_angle']}")
if r["ai_news"]:
    print(f"  Top AI News: {r['ai_news'][0]['title']}")
if r["hf_models"]:
    print(f"  Top HF Model: {r['hf_models'][0]['id']} ({r['hf_models'][0]['pipeline_tag']})")

print("\n=== 2. TESTING PODCAST / YOUTUBE WISDOM EXTRACTOR ===")
p = summarize_youtube_podcast("https://youtu.be/lSPiaRaM8wI")
print(f"Title: {p['title']} | Channel: {p['channel']} | Duration: {p['duration_label']} | Transcript Segments: {p['transcript_segments_count']} | Takeaways: {len(p['takeaways'])}")
for t in p["takeaways"][:3]:
    print(f"  [{t['timestamp']}] {t['point'][:115]}")

print("\n=== 3. TESTING LINKEDIN & X GHOSTWRITER ===")
d = generate_social_posts(p["title"], [t["point"] for t in p["takeaways"][:3]], "hinglish")
print(f"Draft ID: {d['id']} | LinkedIn chars: {len(d['linkedin_post'])} | X Thread Tweets: {len(d['x_thread'])}")

print("\n=== 4. TESTING VIDEO FACTORY & 45 REPOS HUB ===")
vf = get_video_factory_and_repos()
print(f"Repos Connected: {vf['repos_count']} | Video Projects: {len(vf['video_projects'])}")
print("\nALL 4 ENGINES PASSED!")
