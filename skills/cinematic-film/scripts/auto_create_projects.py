#!/usr/bin/env python3
"""Create up to N researched 60-second projects using a local Ollama model.

Research is fetched from Wikipedia's public API. Ollama runs locally on the
GitHub-hosted runner; no paid inference API or secret key is used.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WIKI_API = "https://en.wikipedia.org/w/api.php"
USER_AGENT = "CinematicSkillDaily/1.0 (open-source documentary automation)"


def request_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=35) as response:
        return json.loads(response.read().decode("utf-8"))


def research_topic(excluded: set[str]) -> dict:
    params = urllib.parse.urlencode({
        "action": "query", "generator": "random", "grnnamespace": 0,
        "grnlimit": 1, "prop": "extracts|info", "explaintext": 1,
        "exsectionformat": "plain", "inprop": "url", "format": "json"
    })
    for _ in range(12):
        data = request_json(WIKI_API + "?" + params)
        pages = (data.get("query") or {}).get("pages") or {}
        if not pages:
            continue
        page = next(iter(pages.values()))
        title = page.get("title", "")
        extract = re.sub(r"\s+", " ", page.get("extract", "")).strip()
        if title.lower() in excluded or len(extract) < 900:
            continue
        return {"title": title, "url": page.get("fullurl", ""), "extract": extract[:11500]}
    raise RuntimeError("Could not find enough long, distinct Wikipedia research pages")


def ollama_generate(model: str, topic: dict) -> dict:
    prompt = f"""
You are a careful documentary writer. Use ONLY the research extract below.
Create one compelling vertical 60-second documentary script.
Return ONLY valid JSON with this exact shape:
{{
 "title":"short documentary title",
 "takes":[
  {{"take":"T01_hook","lines":[
   {{"id":1,"text":"short on-screen narration sentence","spoken":"same sentence with all numbers spelled out","hero":"specific visual card subject","typed":"2-5 word uppercase label"}}
  ]}}
 ],
 "fact_notes":["claim — source URL"]
}}
Rules:
- Exactly 12 narration lines, split into 4 takes of 3 lines each.
- Total spoken length 135 to 165 words; 4 to 15 words per line.
- Every line must be factual, clear, engaging, and understandable aloud.
- IDs must be integers 1 through 12 in order.
- Each line must have non-empty text, spoken, hero and typed fields.
- No invented dialogue, quotations, dates, statistics, motives or causal claims.
- If the extract does not support a detail, omit it.
- Keep the story chronological where dates are involved.
- Add at least 4 fact_notes. Include the source URL in each note.
- Do not mention Wikipedia in the narration.
RESEARCH TITLE: {topic["title"]}
SOURCE URL: {topic["url"]}
RESEARCH EXTRACT:
{topic["extract"]}
"""
    payload = json.dumps({"model": model, "prompt": prompt, "stream": False,
                          "format": "json", "options": {"temperature": 0.35, "num_ctx": 8192}})
    req = urllib.request.Request("http://127.0.0.1:11434/api/generate",
                                 data=payload.encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=240) as response:
        raw = json.loads(response.read().decode()).get("response", "")
    result = json.loads(raw)
    lines = [line for take in result["takes"] for line in take["lines"]]
    if len(lines) != 12 or len(result["takes"]) != 4:
        raise ValueError("Local model did not return exactly 12 lines in four takes")
    words = 0
    for index, line in enumerate(lines, 1):
        if line.get("id") != index or not all(str(line.get(k, "")).strip() for k in ("text", "spoken", "hero", "typed")):
            raise ValueError(f"Invalid or incomplete narration line {index}")
        if re.search(r"\d", line["spoken"]):
            raise ValueError(f"Digits remain in spoken line {index}")
        words += len(line["spoken"].split())
    if not 125 <= words <= 180:
        raise ValueError(f"Script length is {words} words; expected 125-180")
    result["fact_notes"] = list(result.get("fact_notes", [])) + [f"Research source: {topic['url']}"]
    result["research_url"] = topic["url"]
    return result


def write_scene(project: Path) -> None:
    source = '''"""Generic cinematic board scene generated from script.json."""
import json
from pathlib import Path
from engine import BigText, Card, Film

ACCENT = (198, 92, 46)
INK = (34, 32, 30)

def build_film(doc):
    data = json.loads((Path(__file__).parent / "script.json").read_text(encoding="utf-8"))
    lines = [line for take in data["takes"] for line in take["lines"]]
    film = Film(doc.duration, fps=30, look="night")
    film.add(BigText(data.get("title", "DOCUMENTARY").upper(), 0, -1800, 560, 0.0,
                     rgb=(240, 236, 228), shadow=False, grunge=False, type_on=0.8))
    for index, line in enumerate(lines):
        col, row = index % 3, index // 3
        x, y = col * 4800, row * 3400
        label = str(line.get("typed") or line["text"][:30]).upper()[:42]
        body = line["text"]
        film.add(Card(x, y, 3300, 1900, doc.L(line["id"]) + 0.05,
                      title=label, lines=[body], accent=ACCENT,
                      title_size=250, body_size=145))
        film.shot(doc.L(line["id"]) + 0.35, x, y, 0.58)
        film.shot(doc.E(line["id"]) - 0.05, x + 180, y + 80, 0.54)
    film.shot(doc.duration, 4800, 5100, 0.22, radius=18000, strength=0.12)
    return film
'''
    (project / "scene.py").write_text(source, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=3)
    parser.add_argument("--model", default=os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b"))
    parser.add_argument("--queue", type=Path, default=ROOT / "daily_queue")
    args = parser.parse_args()
    args.queue.mkdir(parents=True, exist_ok=True)
    excluded = set()
    made = []
    for slot in range(args.count):
        topic = research_topic(excluded)
        excluded.add(topic["title"].lower())
        project = args.queue / f"{time.strftime('%Y%m%d')}-{slot + 1:02d}-{re.sub(r'[^a-z0-9]+', '-', topic['title'].lower()).strip('-')[:38]}"
        if project.exists():
            print(f"Skip existing project: {project.name}")
            continue
        project.mkdir(parents=True)
        try:
            story = ollama_generate(args.model, topic)
            (project / "script.json").write_text(json.dumps(story, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            (project / "photos.json").write_text(json.dumps({"grade": "natural", "photos": [], "recreations": []}, indent=2) + "\n", encoding="utf-8")
            write_scene(project)
            (project / "RESEARCH.md").write_text(f"# Research\n\nTopic: {topic['title']}\n\nSource: {topic['url']}\n\nThe narration is AI-generated from the extract. Verify claims before publication.\n", encoding="utf-8")
            made.append(project.name)
            print(f"Created: {project.name}")
        except Exception:
            import shutil
            shutil.rmtree(project, ignore_errors=True)
            raise
    print(json.dumps({"created": made, "count": len(made)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
