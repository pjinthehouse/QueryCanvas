---
title: QueryCanvas
sdk: docker
app_port: 7860
---

# QueryCanvas · npm edition

Explore 100 artworks with natural language, review the SQL, approve it and download the result.

## 50 reference questions

Open [Question-Answers-50.html](Question-Answers-50.html) to read the answers. The [filled CSV](eval/silver.csv) contains executable reference SQL and source information. Run `npm run evaluate -- check silver` after installing dependencies. See [SILVER.md](SILVER.md) for all assumptions, verification and results for all five systems. The course requires a separate human-labelled set.

See [the submission audit](SUBMISSION.md) for what the ZIP demonstrates and what the team still needs to complete.

## Start here

Use Node.js 22 or 24 with npm. Unzip the download, open the folder containing `package.json` in VS Code, and choose **Terminal → New Terminal**. Run these commands on macOS, Windows or Linux.

```bash
npm install
npm start
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) once the server starts. Leave the terminal open. Stop with **Ctrl+C**. Next time just run `npm start`. You can also use `npm run dev`.

The first setup requires internet access. npm supplies a platform-specific uv executable. The launcher finds or downloads Python 3.12 and creates an isolated environment in `.runtime`. There is no separate Python setup, pip command, API key or database import. The SQL engine and FastAPI backend are the same as in the original project. Quick mode works offline after setup.

## Try it

1. Ask “Show The Starry Night in 32 pixel art”.
2. Click **Preview SQL**, read the query and click **Approve & run**.
3. Try “Show The Scream in inverted ASCII” or “Show the three darkest paintings by Rembrandt”.
4. Try “Delete all paintings”. The app refuses the request before issuing a preview.
5. Open [API docs](http://127.0.0.1:8000/docs) to try the two-step POST endpoint.

Supported Commands:
- Output format — Pixel art, ASCII art.
- Resolution — 16, 32, 64, 128.
- Colour — Original, greyscale, inverted, eight colours.
- Crop — Full, left, right, top, bottom.
- Orientation — Original, horizontal, vertical.
- Filters and statistics — Artist, movement, year, brightness, RGB.
- Clickable example prompts that automatically populate the input box.

## Optional local Qwen model

Quick mode uses rules. For the four model configurations, stop the server, review the [Qwen model terms](https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct-GGUF), and run the following once.

```bash
npm run model
npm start
```

The first command installs the CPU binding and checks or downloads approximately 2.1 GB of weights. Refresh the browser and select **Qwen D** for few-shot prompting with grammar constraints. A compatible prebuilt wheel is required for this npm command. If one is unavailable for your hardware, Quick mode still works. See [manual setup](PYTHON.md) for a separate native build option.

## Review the completed evaluation

Open [QueryCanvas-Evaluation.html](QueryCanvas-Evaluation.html) in your browser for all three interactive reports or [RESULTS.md](RESULTS.md) for the findings. The offline reports contain all 675 decisions. Double-click any report to inspect predictions, compare renderings, and filter for failures. No model or server is needed to read the reports.

- [50 reference questions × 5 systems](reports/silver_final.html)
- [50 original development questions × 5 systems](reports/synthetic_final.html)
- [35 challenge cases × 5 systems](reports/safety_final.html)
- [Evaluation instructions and metric definitions](EVALUATION.md)

The four Qwen settings use the same local model. A uses a zero-shot prompt, B adds examples, C uses a grammar, and D combines examples and grammar. Quick mode is a separate rule-based baseline.

## Run the checks

After npm install you can run these commands without downloading Qwen.

```bash
npm test
npm run verify
```

The first command runs the unit and API tests. The second replays the saved predictions and checks all three scored reports against the bundled SQLite snapshot. The first run downloads evaluation dependencies. Use the original unmodified database and CSV files for verification. Rebuilding SQLite with a different SQLite version may change the database fingerprint.

To run a new Quick mode experiment, collect the outputs first.

```bash
npm run evaluate -- collect silver rules
```

Read several predictions before scoring. Then run the following.

```bash
npm run evaluate -- score silver rules
npm run report -- reports/silver_local
```

Open `reports/silver_local.html`. For all five systems and all three datasets, follow [the full npm walkthrough](EVALUATION.md#repeat-the-complete-experiment). The tag `final` is reserved for the archived results. Choose a fresh tag for new runs.

| Command | Purpose |
|---|---|
| `npm run seed` | Rebuild the database from the 100 included images |
| `npm run annotate -- gold` | Enter and review your own reference SQL |
| `npm run annotate -- challenge` | Label the additional challenge cases |
| `npm run evaluate -- check gold` | Validate a completed human annotation sheet |

The human gold sheet still requires fresh team-authored examples and annotation. Do not copy the worked references into it. Read [evaluation guidance](EVALUATION.md), [results](RESULTS.md), [architecture](DESIGN.md) and [artwork credits](data/CREDITS.md). [PYTHON.md](PYTHON.md) retains the original manual setup, API examples and Docker instructions.

## Troubleshooting

- If npm cannot find package.json, open the extracted folder containing that file.
- If the platform package is missing, run `npm install --include=optional`. Use a native Node.js installation on your machine.
- If initial setup stops, check your connection to npm, GitHub and PyPI, then retry. Earlier successful downloads are cached.
- If you moved the folder after using it, rename the generated `.runtime` folder and run `npm start` again to create a fresh environment.
- If port 8000 is occupied, stop the other local server and retry.

## What is inside

- `eval/silver.csv` is the filled 50-question reference file. The previous standalone reference CSV is included here under its application filename. The `eval/expected` directory holds all 50 compressed outputs.
- `Question-Answers-50.html` is the offline answer viewer. `QueryCanvas-Evaluation.html` is the combined interactive report. Run `npm run dashboard` to rebuild it from the archived reports.
- `reports/manifest.json` records software versions and hashes. The 250 additional predictions and the earlier 425 decisions are kept separate. The older Quick-only report is retained as a development snapshot, and is excluded from that count.
- `eval/gold.csv` and `eval/challenge.csv` are unfinished templates. Their labels are deliberately excluded from the archive totals. For the required independent evaluation, replace the exposed draft questions and collect genuine manual labels.
