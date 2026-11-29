#!/usr/bin/env python3
"""Render up to N prepared cinematic-film projects from a queue directory.

This runner automates rendering, audio, and captions. It does not research
stories or author scene.py/script.json; an AI coding agent or human must place
complete, reviewed project folders in the queue first.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG = ROOT / "daily_config.json"


def run(command: list[str], cwd: Path, timeout: int) -> None:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=cwd, check=True, timeout=timeout)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--date", help="UTC date label (defaults to today)")
    args = parser.parse_args()

    config = json.loads(args.config.read_text(encoding="utf-8"))
    count = int(config["videos_per_day"])
    queue = ROOT / config["queue_directory"]
    output_root = ROOT / config["output_directory"]
    scripts = ROOT / "skills" / "cinematic-film" / "scripts"
    date_label = args.date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    timeout = int(config.get("project_timeout_minutes", 90)) * 60

    if not queue.is_dir():
        print(f"Queue directory not found: {queue}", file=sys.stderr)
        return 2

    projects = sorted(p for p in queue.iterdir() if p.is_dir() and not p.name.startswith("."))
    projects = [p for p in projects if (p / "script.json").is_file() and (p / "scene.py").is_file()]
    projects = projects[:count]
    if not projects:
        print("No ready projects. Each queued folder must contain script.json and scene.py.")
        return 0

    daily_output = output_root / date_label
    daily_output.mkdir(parents=True, exist_ok=True)
    results = []
    for project in projects:
        started = time.time()
        project_out = daily_output / project.name
        project_out.mkdir(parents=True, exist_ok=True)
        try:
            run([sys.executable, str(scripts / "check_setup.py")], ROOT, timeout)
            run([sys.executable, str(scripts / "get_fonts.py"), "--project", str(project)], ROOT, timeout)
            run([sys.executable, str(scripts / "make_beats.py"), "--project", str(project)], ROOT, timeout)
            run([sys.executable, str(scripts / "tts_say.py"), "--project", str(project)], ROOT, timeout)
            run([sys.executable, str(scripts / "split_takes.py"), "--project", str(project)], ROOT, timeout)
            run([sys.executable, str(scripts / "build_narration.py"), "--project", str(project)], ROOT, timeout)
            run([sys.executable, str(scripts / "prep_assets.py"), "--project", str(project)], ROOT, timeout)
            run([sys.executable, str(scripts / "render.py"), "--project", str(project), "--cues"], ROOT, timeout)
            run([sys.executable, str(scripts / "build_sfx.py"), "--project", str(project)], ROOT, timeout)
            run([sys.executable, str(scripts / "mix_soundtrack.py"), "--project", str(project)], ROOT, timeout)
            raw_video = project_out / "documentary.mp4"
            run([
                sys.executable, str(scripts / "render.py"), "--project", str(project),
                "--size", str(config.get("render_size", "720x1280")),
                "--workers", str(config.get("render_workers", 2)),
                "--out", str(raw_video), "--audio", "audio/mix.m4a"
            ], ROOT, timeout)
            final_video = project_out / "documentary_captioned.mp4"
            run([
                sys.executable, str(scripts / "burn_captions.py"), "--project", str(project),
                "--video", str(raw_video), "--audio", "audio/mix.m4a",
                "--style", str(config.get("caption_style", "highlighter")),
                "--workers", str(config.get("render_workers", 2)),
                "--out", str(final_video)
            ], ROOT, timeout)
            run([sys.executable, str(scripts / "burn_captions.py"), "--project", str(project),
                 "--srt-only", "--out", str(project_out / "documentary.srt")], ROOT, timeout)
            if not final_video.is_file() or final_video.stat().st_size == 0:
                raise RuntimeError("Captioned MP4 was not created")
            results.append({"project": project.name, "status": "success", "video": str(final_video),
                            "seconds": round(time.time() - started, 1)})
            # Move a successful project out of the active queue to avoid rerendering tomorrow.
            completed = queue / "completed" / date_label
            completed.mkdir(parents=True, exist_ok=True)
            shutil.move(str(project), str(completed / project.name))
        except Exception as exc:  # keep processing the remaining daily slots
            results.append({"project": project.name, "status": "failed", "error": str(exc),
                            "seconds": round(time.time() - started, 1)})

    report = {"date_utc": date_label, "target_count": count, "processed_count": len(projects),
              "results": results}
    (daily_output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 1 if any(item["status"] == "failed" for item in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
