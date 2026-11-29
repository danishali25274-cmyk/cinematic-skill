# Daily 3 × 60-second documentary workflow

The scheduled workflow now attempts the complete pipeline: public-source topic
discovery, local-model script writing, cinematic project creation, narration,
rendering, sound effects, captions and SRT output.

## Daily run

GitHub Actions runs daily at 02:00 UTC and can also be started manually from
**Actions → Daily cinematic documentaries → Run workflow**.

1. The workflow installs Ollama on a temporary GitHub-hosted Linux runner.
2. It downloads the open model `qwen2.5:1.5b` and uses it locally on that runner.
3. The generator retrieves distinct random English Wikipedia article extracts
   and asks the local model to create three 12-line documentary scripts.
4. It creates a generic cinematic card-board scene for each script.
5. The batch renderer creates scratch narration with espeak-ng, timing, sound
   effects, mixed audio, portrait MP4, burned-in captions and SRT files.
6. MP4s and a JSON report are uploaded as a GitHub Actions artifact for 14 days.

No paid inference API key or subscription is configured. GitHub Actions usage
is still subject to the account's included minutes and usage limits; this is
not a promise of unlimited free compute.

## Important quality and reliability limits

- Research is currently based on English Wikipedia extracts only. It is a
  starting point, not independent multi-source fact verification.
- The local 1.5B model can make mistakes, produce weak scripts, or fail JSON
  validation. Failed generation stops the run rather than silently publishing
  an invalid project.
- The voice is local espeak-ng scratch narration, not a premium neural voice.
- Visuals are generated cinematic information cards, not automatically sourced
  archival footage or AI-generated photorealistic scenes.
- The 60-second duration is approximate. Narration speed and sentence length
  affect the final runtime.
- GitHub-hosted runners are CPU-based for this workflow. Model download and
  three portrait renders may be slow; a 300-minute job timeout applies.
- Every video should be reviewed for factual accuracy, pronunciation, visual
  quality and licensing before public release. The workflow does not publish
  directly to YouTube.

## Settings and outputs

Edit `daily_config.json` to change the daily count, render dimensions,
caption style, workers or timeout. The current target is three vertical
720×1280 videos per run.

Successful project folders move to
`daily_queue/completed/<UTC-date>/`. MP4 and SRT files plus
`report.json` are placed under `daily_output/<UTC-date>/` and uploaded as
the workflow artifact. Artifacts are retained for 14 days.

## Manual run

Open the repository's **Actions** tab, choose **Daily cinematic
documentaries**, and tap **Run workflow**. The workflow runs on GitHub's
computer; your Android phone does not need to stay on.
