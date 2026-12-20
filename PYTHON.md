---
title: QueryCanvas
sdk: docker
app_port: 7860
---

# QueryCanvas

Ask questions about 100 works of art. Review the SQL, approve it and view the result as a table, pixel image or ASCII drawing. This is a local FastAPI project for [NLP brief 17](https://i-yam.github.io/nlp_milestones/).

**For a two-minute demo**, start in Quick mode. **For the NLP experiment**, install Qwen and compare all four configurations. The interface names the selected generator. Quick mode uses deterministic rules and never calls an LLM.

## 1. Start on macOS

Use Python 3.12. Unzip the project. Open Terminal in the folder containing this README. If the archive is in Downloads, the first command will usually take you there.

```bash
cd ~/Downloads/QueryCanvas
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Leave Terminal running. The first launch builds SQLite if needed. No API key, account or model download is needed for Quick mode. Use Control+C to stop.

If `python3.12` is missing, install [Python 3.12](https://www.python.org/downloads/) or use `python3` if `python3 --version` already says 3.12. If your download folder differs, type `cd ` and drag the unzipped QueryCanvas folder into Terminal.

### Windows PowerShell

Open the folder containing this file in PowerShell. These commands do not change the execution policy.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

For later commands on Windows, replace `python` with `.\.venv\Scripts\python.exe`. On Linux follow the macOS steps from the project directory.

### Next time

From the same directory on a Mac run the following.

```bash
source .venv/bin/activate
python run.py
```

## 2. Try the application

1. Ask **Show The Starry Night in 32 pixel art**. Select **Preview SQL**. The first request returns SQL and a five-minute approval token. It reads no pixel results.
2. Read the query. The first CTE selects artworks. The remaining CTEs crop, group pixels and compute channel values. Click **Approve & run**. Compare the source thumbnail with the result. Download the PNG or all SQL rows.
3. Try **Mirror the left half of The Creation of Adam horizontally in 32 pixel art**. Watch how the output coordinates change.
4. Ask **Show the three darkest paintings by Rembrandt**. Check the ascending mean brightness. Then add **in grayscale** for a gallery.
5. Try **Delete all paintings**. The service must refuse without creating SQL or an approval token.
6. Open **Collection** to browse the available titles. The **API docs** link opens the interactive FastAPI documentation.

More examples include “Show The Scream as inverted ASCII”, “Show French Impressionist paintings before 1880” and “Compare the palettes of Monet and Van Gogh”. The last example is a Quick mode extension that compares mean RGB values with equal weight per painting.

## 3. Install Qwen for the actual model experiments

Stop the server. Keep the environment active. Allow approximately 2.1 GB for model weights plus runtime memory. Review the [Qwen model card and licence](https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct-GGUF) before use. The project does not redistribute weights.

```bash
python -m pip install llama-cpp-python==0.3.38 --only-binary=:all: --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
python download.py
python run.py
```

If no matching wheel exists, install the native compiler tools for your OS and run `python -m pip install llama-cpp-python==0.3.38` instead. On a Mac the compiler tools are available through `xcode-select --install`. On Apple Silicon a native build can use `CMAKE_ARGS="-DGGML_METAL=on" python -m pip install llama-cpp-python==0.3.38`. The shipped inference settings target CPU.

The download script checks the file hash. For a manual download place the exact file `qwen2.5-coder-3b-instruct-q4_k_m.gguf` in this directory under the name `model.gguf` and run `python download.py` to verify it. Refresh the browser. Choose **Qwen D** in the dropdown and preview a question. The model loads on first use. Check [health](http://127.0.0.1:8000/health) if model choices are missing. It tests file presence. A corrupt file or missing Python binding can still prevent loading.

| Variant | Schema and entity hints | Examples | GBNF during sampling |
|---|---|---|---|
| A · zero-shot | Yes | No | No |
| B · few-shot | Yes | Yes | No |
| C · constrained | Yes | No | Yes |
| D · combined | Yes | Yes | Yes |

All four share the compiler and execution guard. A rejected plan counts as a miss. There is no silent fallback to Quick mode. A model can produce a valid query with the wrong crop or width. Inspect the results.

## 4. Reproduce the evaluation

Open [RESULTS.md](RESULTS.md) for measured development results. Double-click `reports/synthetic_final.html` to inspect model predictions offline. The new primary comparison is in `reports/silver_final.html`. The corresponding challenge report is `reports/safety_final.html`. All three reports include Quick mode and all four Qwen variants. Each report has raw JSONL predictions, per-case CSV scores and a JSON summary next to it.

```bash
python -m pip install -r requirements-eval.txt
python seed.py
python -m pytest -q
python evaluate.py collect synthetic rules
```

Inspect the printed SQL plans and sample rows, especially any failures. Then run the following.

```bash
python evaluate.py score synthetic rules
python report.py reports/synthetic_local
python evaluate.py collect safety rules
```

After reviewing the safety outputs, run `python evaluate.py score safety rules`. For the full comparison install Qwen as above. Stop any other inference process and run the four systems sequentially.

```bash
python evaluate.py collect synthetic A B C D --tag repeat
```

Read several outputs in `reports/synthetic_repeat.jsonl`. Record your observations before scoring.

```bash
python evaluate.py score synthetic A B C D --tag repeat
python report.py reports/synthetic_repeat
```

Change `synthetic` to `safety` in those commands to run the four systems on the 35 extra synthetic checks. Pick a fresh tag for each run. Reusing the same dataset and tag overwrites the earlier output. The scoring stage verifies the dataset and DB hashes. Recollect after reseeding on another machine if the database bytes differ.

**Course submission still requires human work.** The 50 candidate questions in `eval/gold.csv` and 35 extra prompts in `eval/challenge.csv` are AI-written drafts. They intentionally have no answer labels. Read [EVALUATION.md](EVALUATION.md) before using them. A perfect synthetic score cannot establish the gold score. The team must also read the course material, understand the implementation and publish its own repository and service. This copy has not been published.

## 5. Call the API

With the server running, use [Swagger UI](http://127.0.0.1:8000/docs) or another Terminal window. The same endpoint handles two distinct requests.

```bash
curl -X POST http://127.0.0.1:8000/query -H 'Content-Type: application/json' -d '{"question":"Show The Scream as ASCII","variant":"rules"}'
```

Inspect the returned `sql`. Copy the approval value into the second request only if the preview is correct.

```bash
curl -X POST http://127.0.0.1:8000/query -H 'Content-Type: application/json' -d '{"approval":"PASTE_THE_RETURNED_VALUE_HERE"}'
```

Success returns `status`, the identical `sql`, `result.columns`, `result.rows` and `execution_ms`. The client cannot submit SQL. Reusing a token returns 409. Invalid payloads return 422. Refusals, clarification requests, unsupported tasks and invalid model output return explicit statuses without approval. Use one worker because the token store is in memory. Restarting clears it. Cancel in the browser discards the token locally. It expires on the server.

## 6. Run with Docker or host later

```bash
docker build -t querycanvas .
docker run --rm -p 127.0.0.1:7860:7860 querycanvas
```

Open [http://127.0.0.1:7860](http://127.0.0.1:7860). The default Docker image runs Quick mode only. Docker was not available in the build workspace. Test it before presenting. For a [Docker Space](https://huggingface.co/docs/hub/spaces-sdks-docker), copy the repository contents into the Space root, preserving the YAML header and Dockerfile. Test the public health endpoint, a preview, an approved query and a refusal. A Quick-only service demonstrates the compiler and safety flow. Demonstrate Qwen separately or install the binding and licensed model on a suitably provisioned host for a live model demo. Apply rate limits before opening a model endpoint to public traffic.

## Troubleshooting

- If port 8000 is occupied, run `python seed.py`, then `python -m uvicorn app:app --port 8010`.
- If a request is ambiguous, select a single exact title in Collection. For uncommon requests use the documented vocabulary.
- On a slow CPU, run one model at a time. Set `THREADS=2 python run.py` to try fewer threads.
- If the project was moved, recreate the virtual environment. Virtual environments contain absolute paths.
- If a dependency install fails, verify 64-bit Python 3.12. The core app, evaluation libraries and optional llama.cpp binding are separate installs.

See [DESIGN.md](DESIGN.md) for the architecture and demo defence, [data/CREDITS.md](data/CREDITS.md) for all 100 source links and [EVALUATION.md](EVALUATION.md) for the scoring contract.

### Optional model-enabled container

After checking the model terms, use `docker build --build-arg WITH_MODEL=1 -t querycanvas-qwen .` and `docker run --rm -p 127.0.0.1:7860:7860 querycanvas-qwen` on a host with a matching CPU wheel. This downloads weights inside the build and creates a much larger private image. Avoid publishing that image without checking redistribution rights. A host that builds directly from the Dockerfile can set the WITH_MODEL build argument to 1. This path was prepared but has not been tested with a Docker engine.
