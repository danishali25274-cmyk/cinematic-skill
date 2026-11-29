# Daily documentary queue

Put up to three **complete project folders** in this directory. Each folder must
contain at least:

- `script.json` — researched narration beats in the format used by the
  cinematic-film skill.
- `scene.py` — the Skia scene implementation for that story.

It may also contain `assets/photos/`, `photos.json`, `references/`, and any
other project files expected by the skill. Use the normal project template and
follow `skills/cinematic-film/SKILL.md` before queueing a project.

The scheduled GitHub Action renders the first three ready folders in
alphabetical order, creates a captioned MP4 and SRT for each, and uploads the
results as a workflow artifact. Successful projects are moved under
`daily_queue/completed/<UTC-date>/`; failed projects remain in the queue for
inspection. The runner writes a JSON report in the day's output folder.

**Important:** the schedule runs the rendering pipeline only. It does not
autonomously discover topics, research facts, write scripts/scenes, or create
archive imagery. An AI coding agent or a person must prepare and review the
three project folders before the scheduled run. The built-in scratch voice uses
the available local TTS engine; it is not a premium voice service.
