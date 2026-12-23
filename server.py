#!/usr/bin/env python3
"""
Personal AI Command Center — Web Server (http://127.0.0.1:8888)
Tabs:
  1. Daily AI & GitHub Radar
  2. Podcast & YouTube Wisdom Extractor (yt-dlp + Fabric)
  3. LinkedIn & X Auto-Post Studio (Ghostwriter + Composio)
  4. Video Factory & 45 Cloned Repos Hub
  5. Free API Keys (Gemini / Groq / Composio) & 24/7 Cloud Settings
"""

import json
import mimetypes
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from engines import (
    BASE_DIR,
    DATA_DIR,
    VIDEO_FACTORY_ROOT,
    generate_social_posts,
    get_video_factory_and_repos,
    load_keys,
    run_daily_radar,
    save_keys,
    summarize_youtube_podcast,
)

UI_DIR = BASE_DIR / "ui"


class CommandCenterHandler(BaseHTTPRequestHandler):
    def _json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _file(self, path: Path):
        if not path.exists() or not path.is_file():
            self.send_error(404, "Not Found")
            return
        mime, _ = mimetypes.guess_type(str(path))
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = urllib.parse.unquote(parsed.path)

        if path in ("/", "/index.html"):
            return self._file(UI_DIR / "index.html")

        if path == "/api/bootstrap":
            radar_f = DATA_DIR / "radar_latest.json"
            pod_f = DATA_DIR / "podcast_history.json"
            soc_f = DATA_DIR / "social_drafts.json"
            keys = load_keys()
            masked = {
                "has_gemini": bool(keys.get("gemini_api_key")),
                "has_groq": bool(keys.get("groq_api_key")),
                "has_composio": bool(keys.get("composio_api_key")),
                "author_name": keys.get("author_name", "Creator"),
            }
            return self._json({
                "radar": json.loads(radar_f.read_text(encoding="utf-8")) if radar_f.exists() else None,
                "podcasts": json.loads(pod_f.read_text(encoding="utf-8")) if pod_f.exists() else [],
                "drafts": json.loads(soc_f.read_text(encoding="utf-8")) if soc_f.exists() else [],
                "factory": get_video_factory_and_repos(),
                "keys": masked,
            })

        if path.startswith("/vf-projects/"):
            rel = path[len("/vf-projects/"):]
            target = (VIDEO_FACTORY_ROOT / "projects" / rel).resolve()
            if str(target).startswith(str((VIDEO_FACTORY_ROOT / "projects").resolve())):
                return self._file(target)

        self.send_error(404, "Not Found")

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")

        try:
            if self.path == "/api/radar/scan":
                return self._json({"ok": True, "radar": run_daily_radar()})

            if self.path == "/api/podcast/summarize":
                url = (body.get("url") or "").strip()
                if not url:
                    return self._json({"ok": False, "error": "Please enter a YouTube URL"}, status=400)
                return self._json({"ok": True, "result": summarize_youtube_podcast(url)})

            if self.path == "/api/social/generate":
                topic = (body.get("topic") or "").strip() or "AI Agents & Open Source Repos"
                pts = body.get("points") or None
                tone = body.get("tone") or "hinglish"
                return self._json({"ok": True, "draft": generate_social_posts(topic, pts, tone)})

            if self.path == "/api/keys/save":
                saved = save_keys(body)
                return self._json({
                    "ok": True,
                    "keys": {
                        "has_gemini": bool(saved.get("gemini_api_key")),
                        "has_groq": bool(saved.get("groq_api_key")),
                        "has_composio": bool(saved.get("composio_api_key")),
                        "author_name": saved.get("author_name", "Creator"),
                    },
                })
        except Exception as exc:
            return self._json({"ok": False, "error": str(exc)}, status=500)

        self.send_error(404, "Not Found")


if __name__ == "__main__":
    host, port = "127.0.0.1", 8888
    print(f"Personal AI Command Center running at http://{host}:{port}")
    ThreadingHTTPServer((host, port), CommandCenterHandler).serve_forever()
