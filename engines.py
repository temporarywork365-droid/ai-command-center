#!/usr/bin/env python3
"""
Core Engines for Personal AI Command Center:
  1. Daily AI & GitHub Radar (Live GitHub API + Hacker News API + Hugging Face API)
  2. Podcast & YouTube Wisdom Extractor (Local yt-dlp + Fabric extract_wisdom + Zero-Key/Free-LLM)
  3. LinkedIn & X Ghostwriter + Composio Auto-Poster
  4. Video Factory + 45 Local Repos Hub
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CONFIG_DIR = BASE_DIR / "config"
DATA_DIR.mkdir(parents=True, exist_ok=True)
CONFIG_DIR.mkdir(parents=True, exist_ok=True)

REPOS_ROOT = Path("C:/Users/Asus/.gemini/antigravity/scratch/github-repos")
VIDEO_FACTORY_ROOT = Path("C:/Users/Asus/.gemini/antigravity/scratch/video-factory")
KEYS_FILE = CONFIG_DIR / "keys.json"


def load_keys() -> dict:
    keys = {
        "openrouter_api_key": os.environ.get("OPENROUTER_API_KEY", ""),
        "openrouter_model": os.environ.get("OPENROUTER_MODEL", "openrouter/free"),
        "gemini_api_key": os.environ.get("GEMINI_API_KEY", ""),
        "groq_api_key": os.environ.get("GROQ_API_KEY", ""),
        "composio_api_key": os.environ.get("COMPOSIO_API_KEY", ""),
        "author_name": "Creator",
    }
    if KEYS_FILE.exists():
        try:
            saved = json.loads(KEYS_FILE.read_text(encoding="utf-8"))
            for k, v in saved.items():
                if v:
                    keys[k] = v
        except Exception:
            pass
    return keys


def save_keys(new_keys: dict) -> dict:
    cur = load_keys()
    for k in ("openrouter_api_key", "openrouter_model", "gemini_api_key", "groq_api_key", "composio_api_key", "author_name"):
        if k in new_keys:
            cur[k] = str(new_keys[k]).strip()
    KEYS_FILE.write_text(json.dumps(cur, indent=2), encoding="utf-8")
    return cur


def http_get_json(url: str, headers=None, timeout=15):
    hdrs = {"User-Agent": "AI-Command-Center/1.0"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def call_free_llm(prompt: str, max_tokens: int = 1200) -> str | None:
    """Uses OpenRouter free models (preferred), Free Gemini API, or Free Groq API if configured."""
    keys = load_keys()
    if keys.get("openrouter_api_key"):
        candidates = [
            keys.get("openrouter_model") or "nvidia/nemotron-3.5-lightning:free",
            "nvidia/nemotron-3.5-lightning:free",
            "z-ai/glm-5.3:free",
            "openrouter/free",
        ]
        seen_m = set()
        for model in candidates:
            if model in seen_m:
                continue
            seen_m.add(model)
            try:
                url = "https://openrouter.ai/api/v1/chat/completions"
                payload = json.dumps({
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": max_tokens,
                    "temperature": 0.6,
                }).encode("utf-8")
                req = urllib.request.Request(
                    url,
                    data=payload,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {keys['openrouter_api_key']}",
                        "HTTP-Referer": "https://temporarywork365-droid.github.io/ai-command-center/",
                        "X-Title": "Personal AI Command Center",
                    },
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=40) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    msg = data["choices"][0]["message"]
                    txt = (msg.get("content") or "").strip()
                    if txt:
                        return txt
            except Exception:
                continue

    if keys.get("gemini_api_key"):
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={keys['gemini_api_key']}"
            payload = json.dumps({
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.6},
            }).encode("utf-8")
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            pass

    if keys.get("groq_api_key"):
        try:
            url = "https://api.groq.com/openai/v1/chat/completions"
            payload = json.dumps({
                "model": "llama-3.3-70b-versatile",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": max_tokens,
                "temperature": 0.6,
            }).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=payload,
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {keys['groq_api_key']}"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["choices"][0]["message"]["content"]
        except Exception:
            pass

    return None


# =====================================================================
# ENGINE 1: DAILY AI & GITHUB RADAR
# =====================================================================
def classify_monetization(desc: str, topics: list[str]) -> str:
    txt = f"{desc} {' '.join(topics)}".lower()
    if any(w in txt for w in ["agent", "mcp", "workflow", "automation"]):
        return "AI Automation Agency / Client Workflow SaaS"
    if any(w in txt for w in ["video", "audio", "tts", "voice", "dub", "subtitle"]):
        return "Creator SaaS / Faceless YouTube & Dubbing Agency"
    if any(w in txt for w in ["ui", "web", "react", "next", "css", "design"]):
        return "High-Ticket Freelance Websites & Template Store"
    if any(w in txt for w in ["llm", "model", "inference", "rag", "local"]):
        return "Private AI Setup for Businesses (Zero-Cloud Cost)"
    return "Developer Tooling / Micro-SaaS Product"


def run_daily_radar() -> dict:
    since = (datetime.utcnow() - timedelta(days=30)).strftime("%Y-%m-%d")
    trending_repos = []
    ai_news = []
    hf_models = []
    errors = []

    # 1. GitHub Trending AI / Agent / Video Repos (live API)
    try:
        q = urllib.parse.quote(f"topic:ai created:>{since} stars:>100")
        gh_url = f"https://api.github.com/search/repositories?q={q}&sort=stars&order=desc&per_page=10"
        gh_data = http_get_json(gh_url, headers={"Accept": "application/vnd.github+json"})
        for r in gh_data.get("items", [])[:8]:
            desc = r.get("description") or "No description provided."
            topics = r.get("topics") or []
            trending_repos.append({
                "name": r["full_name"],
                "stars": r["stargazers_count"],
                "language": r.get("language") or "Multi",
                "url": r["html_url"],
                "description": desc,
                "monetization_angle": classify_monetization(desc, topics),
            })
    except Exception as exc:
        errors.append(f"GitHub API: {exc}")

    # 2. Hacker News Top AI Stories (live API)
    try:
        top_ids = http_get_json("https://hacker-news.firebaseio.com/v0/topstories.json")[:45]
        ai_kw = ("ai", "llm", "claude", "opus", "sonnet", "gpt", "gemini", "model", "agent", "mcp", "deepseek", "qwen", "llama", "video", "voice", "open source", "github")
        for sid in top_ids:
            if len(ai_news) >= 8:
                break
            try:
                item = http_get_json(f"https://hacker-news.firebaseio.com/v0/item/{sid}.json", timeout=5)
                title = (item or {}).get("title") or ""
                if any(k in title.lower() for k in ai_kw):
                    ai_news.append({
                        "title": title,
                        "score": item.get("score", 0),
                        "comments": item.get("descendants", 0),
                        "url": item.get("url") or f"https://news.ycombinator.com/item?id={sid}",
                    })
            except Exception:
                continue
    except Exception as exc:
        errors.append(f"HackerNews API: {exc}")

    # 3. Hugging Face Latest Trending Models (live API)
    try:
        hf = http_get_json("https://huggingface.co/api/models?sort=trendingScore&direction=-1&limit=8")
        for m in hf[:6]:
            hf_models.append({
                "id": m.get("id"),
                "likes": m.get("likes", 0),
                "downloads": m.get("downloads", 0),
                "pipeline_tag": m.get("pipeline_tag") or "multimodal",
                "url": f"https://huggingface.co/{m.get('id')}",
            })
    except Exception as exc:
        errors.append(f"HuggingFace API: {exc}")

    digest = {
        "generated_at": datetime.now().isoformat(),
        "date_label": datetime.now().strftime("%d %b %Y, %I:%M %p"),
        "trending_repos": trending_repos,
        "ai_news": ai_news,
        "hf_models": hf_models,
        "errors": errors,
    }
    (DATA_DIR / "radar_latest.json").write_text(json.dumps(digest, indent=2), encoding="utf-8")
    return digest


# =====================================================================
# ENGINE 2: PODCAST & YOUTUBE WISDOM EXTRACTOR (yt-dlp + Fabric pattern)
# =====================================================================
def parse_vtt_to_segments(vtt_text: str) -> list[dict]:
    """Parses VTT subtitle file into clean timestamped speech segments."""
    segments = []
    time_re = re.compile(r"(\d{2}):(\d{2}):(\d{2})\.\d+\s*-->\s*(\d{2}):(\d{2}):(\d{2})\.\d+")
    lines = vtt_text.splitlines()
    cur_sec = 0
    cur_buf = []
    seen = set()

    def flush():
        if not cur_buf:
            return
        txt = re.sub(r"<[^>]+>", "", " ".join(cur_buf))
        txt = re.sub(r"\s+", " ", txt).strip()
        if txt and txt not in seen and len(txt) > 15:
            seen.add(txt)
            segments.append({"sec": cur_sec, "text": txt})

    for line in lines:
        m = time_re.search(line)
        if m:
            flush()
            cur_buf = []
            h, mn, s = int(m.group(1)), int(m.group(2)), int(m.group(3))
            cur_sec = h * 3600 + mn * 60 + s
        elif line.strip() and not line.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")):
            cur_buf.append(line.strip())
    flush()
    return segments


def format_mmss(sec: int) -> str:
    h = sec // 3600
    m = (sec % 3600) // 60
    s = sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def extract_wisdom_offline(title: str, segments: list[dict], url: str) -> dict:
    """Zero-API-key extractive wisdom engine (scores high-signal insight sentences across the whole timeline)."""
    # Group into ~30-second readable chunks
    chunks = []
    if segments:
        bucket = []
        bucket_start = segments[0]["sec"]
        for seg in segments:
            if seg["sec"] - bucket_start > 35 and bucket:
                chunks.append({"sec": bucket_start, "text": " ".join(bucket)})
                bucket = [seg["text"]]
                bucket_start = seg["sec"]
            else:
                bucket.append(seg["text"])
        if bucket:
            chunks.append({"sec": bucket_start, "text": " ".join(bucket)})

    signal_words = (
        "important", "secret", "mistake", "rule", "lesson", "money", "business", "growth",
        "habit", "mindset", "strategy", "framework", "first", "never", "always", "focus",
        "build", "learn", "truth", "biggest", "reason", "key", "remember", "ai", "model",
        "paise", "paisa", "zaroori", "galti", "seekho", "formula", "step", "percent", "million", "crore"
    )

    scored = []
    for idx, ch in enumerate(chunks):
        low = ch["text"].lower()
        score = sum(2 for w in signal_words if w in low) + (1 if len(ch["text"]) > 120 else 0)
        scored.append((score, idx, ch))

    # Pick top 10 evenly spread across the video
    scored.sort(key=lambda x: x[0], reverse=True)
    picked = sorted(scored[:10], key=lambda x: x[1])

    takeaways = []
    quotes = []
    for _, _, ch in picked:
        clean = ch["text"][:260].strip()
        if len(ch["text"]) > 260:
            clean += "..."
        ts_str = format_mmss(ch["sec"])
        sep = "&" if "?" in url else "?"
        jump = f"{url}{sep}t={ch['sec']}s"
        takeaways.append({"timestamp": ts_str, "sec": ch["sec"], "jump_url": jump, "point": clean})
        if len(quotes) < 5:
            quotes.append({"timestamp": ts_str, "jump_url": jump, "quote": clean[:180]})

    actions = [
        f"Pick 1 key idea from '{title[:55]}' and test it for the next 7 days.",
        "Turn the top 3 timestamped insights into a LinkedIn carousel & Twitter thread.",
        "Save the highest-impact timestamp clips to reuse as hooks in your next YouTube video.",
    ]
    return {"mode": "zero-key-extractive", "takeaways": takeaways, "quotes": quotes, "actions": actions}


def summarize_youtube_podcast(url: str) -> dict:
    yt_dlp_repo = REPOS_ROOT / "yt-dlp"
    env = os.environ.copy()
    env["PYTHONPATH"] = str(yt_dlp_repo) + os.pathsep + env.get("PYTHONPATH", "")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        # 1. Fetch metadata
        meta_proc = subprocess.run(
            [sys.executable, "-m", "yt_dlp", "--dump-single-json", "--no-warnings", url],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, timeout=45,
        )
        if meta_proc.returncode != 0 or not meta_proc.stdout.strip():
            raise RuntimeError(f"Could not fetch YouTube video: {meta_proc.stderr.strip()[:200]}")
        meta = json.loads(meta_proc.stdout)
        title = meta.get("title") or "Untitled Podcast"
        channel = meta.get("uploader") or "YouTube Creator"
        duration = int(meta.get("duration") or 0)
        chapters = meta.get("chapters") or []

        # 2. Download subtitles only (match en-orig, en-IN, hi, etc.)
        subprocess.run(
            [
                sys.executable, "-m", "yt_dlp",
                "--skip-download", "--write-auto-sub", "--write-sub",
                "--sub-lang", "en.*,hi.*", "--sub-format", "vtt",
                "--no-warnings", "-o", str(tmp_path / "sub"), url,
            ],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, timeout=45,
        )
        vtt_files = sorted(tmp_path.glob("*.vtt"))
        segments = []
        if vtt_files:
            segments = parse_vtt_to_segments(vtt_files[0].read_text(encoding="utf-8", errors="ignore"))

        # Fallback: if YouTube captions are unavailable, extract structured insights from chapters + description
        if not segments:
            for ch in chapters:
                ch_title = (ch.get("title") or "").strip()
                if ch_title and not ch_title.startswith("<Untitled"):
                    segments.append({"sec": int(ch.get("start_time") or 0), "text": f"Chapter: {ch_title}"})
            desc_lines = [ln.strip() for ln in (meta.get("description") or "").splitlines() if len(ln.strip()) > 35 and not ln.strip().startswith("http")]
            for i, ln in enumerate(desc_lines[:8]):
                segments.append({"sec": min(duration, i * max(15, duration // 10)), "text": ln})

        # 3. Try Free LLM (Fabric extract_wisdom style) if key exists, else zero-key engine
        llm_summary = None
        if segments:
            transcript_sample = "\n".join(f"[{format_mmss(s['sec'])}] {s['text']}" for s in segments[:220])[:12000]
            fabric_prompt = (
                f"You are Fabric's extract_wisdom engine. Summarize this YouTube video/podcast in crisp Hinglish/English:\n"
                f"Title: {title} by {channel}\n\n"
                f"Return clean bullet points with:\n"
                f"1) Top 8 Most Important Insights (with [MM:SS] timestamps)\n"
                f"2) 3 Best Memorable Quotes\n"
                f"3) 3 Actionable Steps\n\nTranscript:\n{transcript_sample}"
            )
            llm_summary = call_free_llm(fabric_prompt)

        extracted = extract_wisdom_offline(title, segments, url)
        result = {
            "url": url,
            "title": title,
            "channel": channel,
            "duration_sec": duration,
            "duration_label": format_mmss(duration),
            "chapters": chapters[:15],
            "transcript_segments_count": len(segments),
            "llm_wisdom": llm_summary,
            "takeaways": extracted["takeaways"],
            "quotes": extracted["quotes"],
            "actions": extracted["actions"],
            "fabric_repo": str(REPOS_ROOT / "fabric"),
            "generated_at": datetime.now().isoformat(),
        }
        # Save to history
        hist_file = DATA_DIR / "podcast_history.json"
        hist = json.loads(hist_file.read_text(encoding="utf-8")) if hist_file.exists() else []
        hist.insert(0, result)
        hist_file.write_text(json.dumps(hist[:12], indent=2), encoding="utf-8")
        return result


# =====================================================================
# ENGINE 3: LINKEDIN & X GHOSTWRITER + COMPOSIO AUTO-POSTER
# =====================================================================
def generate_social_posts(topic: str, context_points: list[str] = None, tone: str = "hinglish") -> dict:
    keys = load_keys()
    author = keys.get("author_name") or "Creator"
    pts = context_points or [
        "AI tools ab sirf chat tak limited nahi rahe — full autonomous workflows chal rahe hain.",
        "Jo log aaj in open-source GitHub repos ko master kar rahe hain, wahi 2026–27 mein agency aur SaaS build karenge.",
        "Best part: 90% stack bilkul free open-source tools se chal sakta hai.",
    ]

    llm_out = call_free_llm(
        f"Write 1 high-converting LinkedIn post and 1 punchy 5-tweet X thread in {tone} style for {author}.\n"
        f"Topic: {topic}\nKey Points:\n" + "\n".join(f"- {p}" for p in pts[:6]) +
        "\nReturn valid JSON with keys: linkedin_post (string) and x_thread (array of 5 strings under 260 chars each)."
    )
    linkedin_post = None
    x_thread = None
    if llm_out:
        try:
            m = re.search(r"\{.*\}", llm_out, re.S)
            if m:
                parsed = json.loads(m.group(0))
                linkedin_post = parsed.get("linkedin_post")
                x_thread = parsed.get("x_thread")
        except Exception:
            pass

    if not linkedin_post:
        bullet_block = "\n".join(f"→ {p[:180]}" for p in pts[:4])
        linkedin_post = (
            f"Most people are sleeping on {topic}.\n\n"
            f"Aaj mainne isko deep-dive kiya aur ye takeaways game-changing hain:\n\n"
            f"{bullet_block}\n\n"
            f"2026 mein advantage unka nahi hai jo sirf AI news padhte hain — advantage unka hai jo isse apna daily system aur workflow automate karte hain.\n\n"
            f"Agar tumhe iska full breakdown ya GitHub setup chahiye, comment 'AI' aur main share kar dunga!\n\n"
            f"#AI #Automation #GitHub #BuildInPublic #TechIndia"
        )
    if not x_thread:
        x_thread = [
            f"1/ Most people are completely missing what just happened with {topic}.\n\nHere's the 60-second breakdown that can save you hours every week 🧵👇",
            f"2/ Key insight #1:\n{pts[0][:210]}",
            f"3/ Key insight #2:\n{(pts[1] if len(pts) > 1 else pts[0])[:210]}",
            f"4/ How to actually use this (and monetize it):\n{(pts[2] if len(pts) > 2 else 'Turn this workflow into a repeatable client service or micro-SaaS.')[:200]}",
            f"5/ Bookmark this thread so you don't lose it.\n\nFollow for daily AI Radar, viral GitHub repos, and automation breakdowns. 🚀",
        ]

    draft = {
        "id": f"draft-{int(datetime.now().timestamp())}",
        "topic": topic,
        "tone": tone,
        "linkedin_post": linkedin_post,
        "x_thread": x_thread,
        "status": "DRAFT_READY",
        "created_at": datetime.now().isoformat(),
    }
    drafts_file = DATA_DIR / "social_drafts.json"
    drafts = json.loads(drafts_file.read_text(encoding="utf-8")) if drafts_file.exists() else []
    drafts.insert(0, draft)
    drafts_file.write_text(json.dumps(drafts[:25], indent=2), encoding="utf-8")
    return draft


def get_video_factory_and_repos() -> dict:
    repos = sorted([d.name for d in REPOS_ROOT.iterdir() if d.is_dir()]) if REPOS_ROOT.exists() else []
    projects = []
    vf_projects = VIDEO_FACTORY_ROOT / "projects"
    if vf_projects.exists():
        for d in sorted(vf_projects.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
            sf = d / "factory_summary.json"
            if sf.exists():
                projects.append(json.loads(sf.read_text(encoding="utf-8")))
    return {"repos_count": len(repos), "repos": repos, "video_projects": projects}
