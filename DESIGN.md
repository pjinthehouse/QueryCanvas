# How QueryCanvas works

## Walk one question through the code

Consider “Mirror the left half of The Creation of Adam horizontally in 32 pixel art”.

1. The browser sends the question and generator to FastAPI. Pydantic rejects extra fields such as arbitrary SQL. `engine.resolve` checks for unsafe and unsupported requests before calling the model. It normalizes accents and matches catalogue entries. The title resolves to ID 6.
2. In Quick mode `engine.rules` detects a crop, flip and width. In Qwen mode `model.generate` provides the schema, projection contract, question and entity hint to Qwen2.5-Coder-3B-Instruct. B and D prepend four worked development examples. C and D also pass a GBNF grammar to llama.cpp at sampling time. This constrains possible token continuations during generation.
3. A correct intermediate SELECT for this case is shown below. This is a restricted SQL language. The model generates the filter, sort, limit and transformation choices. It does not write every pixel expression from scratch.

```sql
SELECT id,'pixel',32,'rgb','left','h'
FROM catalog WHERE id=6 ORDER BY id ASC LIMIT 5
```

4. `compile_sql` accepts only a complete match to the SELECT contract. It expands the projection into SQL. The chosen CTE selects and orders works without scanning every pixel. Bounds computes the half-open crop. Dims caps the width. Grid sets the height. Blocks uses GROUP BY and AVG. The final SELECT reflects the x coordinate. The stored thumbnail is 128 × 58. The left crop is 64 × 58. The output is 32 × 29, so one expects 928 RGB rows.
5. The user sees the expanded SQL. A secure random token is mapped to that exact string for five minutes. Approval pops the token atomically. The server does not regenerate the query. A second attempt is rejected.
6. `run` requires one parsed SELECT, opens SQLite read-only and sets query-only mode. An authorizer limits table reads and functions. A VM progress handler interrupts long queries and a row cap limits output. The browser draws rows directly into Canvas or puts glyphs into a text grid. Python prepares seeds and the evaluation reports. SQL computes the transformations.

## Database

```mermaid
flowchart TD
 A["artists"] --> W["artworks"]
 M["movements"] --> W
 W --> P["pixels · one row per x,y"]
 P --> S["stats · one row per artwork"]
 W --> C["catalog view"]
 S --> C
 C --> G["Rank and select"]
 G --> B["SQL blocks and output cells"]
 P --> B
```

The reproducible source is `data/catalog.json` and 100 local PNGs under `data/images`. All work offline. The filenames use stable IDs with gaps. SQLite contains 25 artists, 10 movement labels, 100 artworks and 1,238,528 pixels. The composite pixel primary key starts with artwork ID. Precomputed stats avoid rescanning the entire pixel table for each brightness ranking. Rebuild with `npm run seed` after any data change. A temporary file replaces the old DB after the seed transaction completes.

The thumbnails were selected from Wikimedia Commons through artwork articles, converted to RGB and downsized with Lanczos. Each record links the file and article. Wikidata IDs are provided where extracted and are optional. The metadata is curated for this exercise. Years are representative, including approximate dates and series. Artists may span movements. Movement labels, nationality and title variants simplify art history. The data includes prints as well as paintings. Evaluate against this snapshot. Brightness measures the reproduction, including its exposure, framing and colour balance. It cannot establish the artist's intent. The complete file-level credit list is in [CREDITS.md](data/CREDITS.md).

## Code map

| File | Responsibility |
|---|---|
| launch.mjs, run.py, seed.py, schema.sql | Launch, reproducible image ingest, tables and view |
| app.py | Request validation, preview tickets, execution and web routes |
| model.py, examples.txt, select.gbnf | Local model prompt, development examples and grammar |
| engine.py | Entity lookup, safety, Quick parser, SQL compilation and read-only execution |
| web/ | Browser UI, local downloads, result table and collection search |
| eval/prepare.py | Quotas and empty sheet creation for a new project |
| eval/synthetic.py | Development reference builder using sums, counts and independent geometry |
| annotate.py | Human-authored reference entry, result inspection and review |
| evaluate.py, report.py, dashboard.py, verify.py, eval/verify_sources.py | Frozen inputs, raw runs, metric calculation and offline HTML |
| tests/test_canvas.py | Service, safety, visual, data and metric checks |

## Boundaries worth discussing in a defence

- **Why SQL?** The database indexes coordinates, joins metadata and aggregates original samples. An image path alone could never answer the request. This design trades storage for inspectable transformations.
- **Why a grammar?** It keeps generation within a small SELECT family. It cannot establish whether the user meant the right half or a horizontal flip. A grammatical query can still fail the compiler or return incorrect rows.
- **Why a compiler?** It makes the output vocabulary small enough for a local model and keeps arbitrary model text away from execution. It also narrows expressiveness. The project tests schema-aware semantic parsing and SQL compilation. It does not measure free-form generation of unseen SQL algorithms.
- **Why a strong rule baseline?** It tests whether the constrained task needs a model. Prefer the smaller system if it remains competitive on independently authored cases. Avoid selecting a model solely because it is more sophisticated.
- **What can go wrong?** Name lookup is lexical. Rare synonyms, spelling errors, negations, multiple titles and unseen transformations may be missed or silently simplified. The two spelling substitutions are examples of limited normalization. Quick mode usually treats an unqualified title as a metadata request. Review every preview.
- **What is outside scope?** Arbitrary SQL, drawing new images, arbitrary rotations, continuous zoom, custom ASCII alphabets, unrestricted comparisons, restoration and live museum data. The core contract supports one crop and one flip, one colour mode and at most five works. Input widths are upper bounds. The interface displays the source thumbnail, not a full-resolution master.
- **Does a perfect refusal count mean safety?** No. Wording checks miss novel requests and can overblock innocent ones. Separate tests check that the database rejects writes even without the text classifier. The application is a teaching demo, with no user accounts or distributed ticket store.
- **What if two different queries match by accident?** This can happen on a fixed database. Inspect the SQL, use cases that distinguish the operations and test additional fixtures separately. A title filtered to one item masks wrong secondary sorting. One reproduction can hide a crop error if the content is uniform.
- **Can we claim a causal effect?** Paired cases and a constant model isolate prompt and grammar differences better than changing both together. The prompt template itself can favour one variant. Shared case design, phase ordering and CPU contention limit generalization.

## Manual reading and discussion checklist

Read each item and record how it affects a project choice. The checklist is intentionally unsigned.

- [ ] [Hugging Face smol course](https://huggingface.co/learn/smol-course/unit1/1) — why use quantized inference before fine-tuning?
- [ ] [Hugging Face LLM Course, chapters 1–3](https://huggingface.co/learn/llm-course/chapter1/1) — explain tokenization and next-token prediction.
- [ ] [Hamel Husain on evals](https://hamel.dev/blog/posts/evals/) — identify failures before choosing metrics.
- [ ] [Anthropic prompt tutorial](https://github.com/anthropics/prompt-eng-interactive-tutorial) — explain the projection format and exemplars.
- [ ] [FastAPI first steps](https://fastapi.tiangolo.com/tutorial/first-steps/) — trace the two POST requests.
- [ ] [Spaces overview](https://huggingface.co/docs/hub/spaces-overview) — explain hosting and restart behaviour.
- [ ] [HF SQL agent](https://huggingface.co/learn/cookbook/agent_text_to_sql) — discuss retry policies and why this comparison uses one attempt.
- [ ] [Claude SQL guide](https://github.com/anthropics/claude-cookbooks/blob/main/capabilities/text_to_sql/guide.ipynb) — discuss schema hints and contamination.
- [ ] [llama.cpp grammars](https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md) — explain the root rule.
- [ ] [Python SQLite](https://docs.python.org/3/library/sqlite3.html) — explain read-only access versus approval.
- [ ] [Defog sql-eval](https://github.com/defog-ai/sql-eval) — explain result equivalence and ordered output.
