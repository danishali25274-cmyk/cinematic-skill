# Daily 3 × 60-second documentary workflow

This repository now includes a scheduled batch renderer targeting three
approximately 60-second documentaries per day.

## What is automated

GitHub Actions runs daily at 02:00 UTC and can also be started manually from
**Actions → Daily cinematic documentaries → Run workflow**. It installs
FFmpeg, espeak-ng and the Python dependencies, then processes up to three
prepared projects from `daily_queue/`. For each project it creates scratch
narration and timing, prepares assets, renders the film, mixes sound effects,
burns captions, and writes an SRT. Results and a JSON report are uploaded as a
workflow artifact for 14 days.

Default output is 720×1280 portrait with highlighter captions. Edit
`daily_config.json` to change the daily count, dimensions, caption style,
workers, or timeout.

## What still needs an AI agent

A GitHub scheduled workflow is not itself a research or script-writing agent.
Before each run, an AI coding agent or a human must prepare up to three complete
project folders in `daily_queue/`, including `script.json` and `scene.py`,
and follow the cinematic-film skill's fact-checking, rights, beat-table and
visual-review rules. The current workflow does **not** call a paid AI API or
claim to generate new stories by itself. Its local scratch voice depends on
espeak-ng and is not a premium neural voice.

## Queue and outputs

See `daily_queue/README.md` for the required project layout. Successful
projects move to `daily_queue/completed/<UTC-date>/` so they are not rendered
again. Failed projects remain in the queue and are listed in
`daily_output/<UTC-date>/report.json`. Download the workflow artifact from the
Actions run to retrieve MP4 and SRT files.

## Manual local run

Install the dependencies from `requirements.txt` and FFmpeg, then run:

```bash
python skills/cinematic-film/scripts/run_daily_batch.py
```

The batch runner processes only projects already prepared in the queue. It
does not change the original skill's interactive approval gates.
