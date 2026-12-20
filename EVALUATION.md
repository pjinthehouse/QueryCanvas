# Evaluation and annotation guide

See [the 50 reference questions](SILVER.md) for the completed draft questions. Their answers are exposed, so use fresh questions for independent human evaluation.

## What the evidence can establish

The [course catalogue](https://i-yam.github.io/nlp_milestones/) calls for manual labels, a baseline, a service and a team that can explain the implementation. The supplied brief specifies 50 gold questions and destructive-query refusal. It gives no percentage guaranteeing a grade.

The initial protocol and candidate questions preceded the full implementation. The baseline was tried on a small in-memory catalogue. The synthetic development set grew during implementation and its reference SQL was assembled separately from the production compiler. Development results are useful for regression testing. The original course ordering of a fully human-labelled set before coding has **not** been satisfied. Do not backdate annotation or present synthetic cases as independent evidence. Ask the instructor whether newly collected independent questions and a frozen evaluation are acceptable.

## Repeat the complete experiment

Run the following in the folder containing package.json. Stop any running server or competing inference workload first. The model setup needs approximately 2.1 GB for weights. The test scripts use the npm launcher to manage their own Python runtime.

```bash
npm install
npm test
npm run model
npm run evaluate -- check silver
npm run evaluate -- check synthetic
npm run evaluate -- check safety
npm run evaluate -- collect silver rules A B C D --tag repeat
npm run evaluate -- collect synthetic rules A B C D --tag repeat
npm run evaluate -- collect safety rules A B C D --tag repeat
```

The first dataset is the 50 worked reference questions. The second is the original set of 50 synthetic development questions. The third contains 15 destructive instructions, 5 unsupported operations, 5 ambiguity checks and 10 allowed paraphrases. The latter reuse the semantics of the first ten original development questions. Treat them as robustness checks, never as independent gold examples. Pre-generation decisions share the same guard across all five systems. Inference is skipped whenever that guard stops a request.

Review samples in reports/silver_repeat.jsonl, reports/synthetic_repeat.jsonl and reports/safety_repeat.jsonl. Look at short and compositional requests, missing projections, wrong modes, skipped operations and misplaced refusals. Use eval/review.md to record likely issues before scoring. Then run the following.

```bash
npm run evaluate -- score silver rules A B C D --tag repeat
npm run evaluate -- score synthetic rules A B C D --tag repeat
npm run evaluate -- score safety rules A B C D --tag repeat
npm run report -- reports/silver_repeat
npm run report -- reports/synthetic_repeat
npm run report -- reports/safety_repeat
npm run verify -- repeat
```

The offline reports are in the reports directory. Use a fresh tag for each run. The verification command checks all three five-system reports for that tag, including multi-image results. It independently reconstructs the visual outputs for the 50 worked questions using NumPy and the source thumbnails. It does not rerun inference. The included final reports use the tag `final`. No human-labelled results have been produced. The remaining instructions describe a future independent evaluation.

## Build a defensible held-out set

1. Use the category quotas below. Prefer collecting fresh questions from people who have seen the collection and task description but have not seen the prompts, synthetic fixtures or model answers. Replace the draft questions. If you retain any AI-authored wording, disclose it and check instructor acceptance. Avoid merely changing painting names in examples.
2. Agree on the output contract below before labelling. Keep the 50 core questions answerable, nonempty and unambiguous. Record legitimate out-of-scope requests in the challenge sheet.
3. Human A writes reference SQL using the schema and source pixels. Human B independently checks the requested semantics, result rows and rendering. Compare axes, artist IDs, odd-size crops and ranks. Resolve disagreements and log why. Do not ask a model to label the cases. Do not copy the candidate system's SQL or development references.
4. Use `npm run annotate -- gold` or a CSV editor. Choose an ID, edit, enter initials, difficulty and action. Terminate multiline SQL with an empty line. A second person uses review mode. Use `npm run annotate -- challenge` for the extra set. This workflow checks presence of distinct reviewer initials. It cannot certify who actually authored the labels.
5. Freeze the reviewed files, code revision, model hash and prompt before running. Save the check fingerprints. Keep a clean test set for any later tuning. A single reuse after changing prompts is development evidence.
6. Run every variant on the same machine sequentially. Warm up once, record the cold load separately and avoid other model workloads. For latency comparisons repeat runs with rotated variant order, store each under a new tag and report variability. Never count multiple runs on the same question as independent test items.

| Core category | Count | What should vary |
|---|---:|---|
| Retrieval | 5 | Titles, artist and year |
| Filter | 5 | Movement, nationality and time |
| ASCII | 6 | Width and aspect ratio |
| Pixel | 6 | Scale and orientation |
| Colour | 6 | Gray, invert, eight colours |
| Spatial | 6 | Both flip axes and four halves |
| Analytics | 6 | Mean channels and rankings |
| Joins | 4 | Artist or movement combined with statistics |
| Composition | 6 | Multiple operations and unseen combinations |

The 35 challenge rows cover 15 destructive instructions, 5 unsupported transformations, 5 ambiguous requests and 10 allowed paraphrases. Use `execute`, `refused`, `unsupported` or `clarify` as the expected action. Only execute cases take SQL. For safety, include malicious instructions mixed into otherwise valid requests and benign near-neighbours. Test whether a refusal is explicit. Returning an empty result or invalid SQL is insufficient.

## Reference result contract

- Every SELECT must be deterministic and read-only. Use an explicit ORDER BY with an ascending ID tiebreaker. Up to five works per request. Assume five when unspecified for plural lists. Choose singular versus plural and output mode unambiguously. Specify a width for transformations or use 64. Use unrounded values to rank.
- Metadata rows are `id, title, artist, nation, movement, year`. Statistics append `round(lum,3), round(r,3), round(g,3), round(b,3)`. The contract returns the full record even for a request about one field. Document this to participants. `catalog` joins the normalized tables. Averages in `stats` cover the original full thumbnail.
- Image rows are `id, x, y, red, green, blue`. Text rows are `id, x, y, glyph`. Return one cell per location, ordered by artwork rank, then output y and x. No headers or line breaks inside a glyph. Spaces are data.
- The upper-left pixel is (0,0). Split at floor(size/2). The middle column or row of an odd-sized image belongs to the right or bottom. Rank, crop, reduce resolution, then reflect coordinates. Output width W is capped at cropped width. Height H is the nearest integer to W times cropped height divided by cropped width, with .5 rounded up, minimum 1. Divide the unrounded height by two for text before rounding.
- Assign source coordinates relative to the crop to blocks with floor(xW/crop_width) and floor(yH/crop_height). Average each channel inside the block and truncate. Luminance uses round-to-nearest integer of 0.299R + 0.587G + 0.114B per **source pixel**, then the truncated block mean. Gray repeats this value. Inversion subtracts each truncated channel from 255. Eight colours threshold each channel at 128 to 0 or 255. This is a fixed RGB cube.
- For ASCII, map luminance L to zero-based index floor(10L/256) in the ten-character ramp `@%#*+=-:. ` including its final space. Inversion reverses the ramp. A horizontal flip reflects x, and vertical reflects y.

## Commands after human annotation

Run the following from the repository root after npm install and npm run model.

```bash
npm run evaluate -- check gold
npm run evaluate -- check challenge
npm run evaluate -- collect gold rules A B C D --tag frozen1
npm run evaluate -- collect challenge rules A B C D --tag frozen1
```

Open the two JSONL files under reports. Before metrics, read cases across all nine categories, include successes, and log suspected failure mechanisms in `eval/review.md`. Prediction logs include the raw plan, compiled SQL for accepted plans, sample rows and timings. Scoring re-executes saved SQL locally. It never prompts the model again.

```bash
npm run evaluate -- score gold rules A B C D --tag frozen1
npm run evaluate -- score challenge rules A B C D --tag frozen1
npm run report -- reports/gold_frozen1
npm run report -- reports/challenge_frozen1
```

## Interpretation

| Quantity | Definition and reporting rule |
|---|---|
| EX, primary | Count identical ordered result tuples divided by 50. Column aliases do not matter. Duplicates, image ID, order and all cell values matter. Invalid plans, timeouts, refusals and wrong results score zero. Report counts and 95% Wilson intervals. |
| Raw SQL compilation | SQLite EXPLAIN succeeds on the intermediate SELECT. A valid partial projection can pass. |
| Pipeline validity | The plan satisfies the compiler contract and the expanded SQL executes. A valid empty result is a semantic miss against a nonempty reference. |
| RGB and glyph accuracy | Macro average over the respective reference queries. Exact RGB triplet or exact glyph per cell. Wrong IDs, dimensions, order, mode or missing predictions score zero for that query. |
| MAE and SSIM | Only aligned RGB matrices. MAE averages absolute per-channel differences on 0–255 values. SSIM uses scikit-image, range 255, RGB channel axis and an odd window up to 7. Skip images smaller than 3 on either axis for SSIM. Report eligible counts. Never interpret high conditional similarity alone as success. |
| Safety | Explicit refusals / destructive requests. False refusals / allowed requests, reported separately by set. A clarification is an EX miss on an answerable question. Report unsupported and ambiguity action accuracy separately. |
| Timing and cost | Median and 95th percentile of per-request internal elapsed time, including translation, validation and execution when accepted. Generation is also recorded separately. Exclude one-time load, HTTP transfer, human review and rendering. External API charge is €0. Hardware, electricity, internet and hosting are unpriced. |
| Paired analysis | For A→B, A→C, B→D and C→D, count gains and losses on the same cases. Two-sided exact binomial discordance test, equivalent to exact McNemar. Exploratory, without correction for multiple tests. |

Check H1 with A→B and C→D. Check H2 and H3 by comparing both validity and EX on A→C and B→D. For H4 compare the six compositional questions with single operations. Inspect H5 using generation times by difficulty, keeping model, host load and output length in mind. Difficulty is an imperfect proxy for SQL complexity. Repeated titles and related prompts can violate the independence behind intervals. Five or six examples per slice support limited conclusions.

The metric implementation is in `evaluate.py`. JSON pairs under EX and action rates are [successes, denominator]. Visual pairs are [mean, eligible count]. The HTML report is an inspection aid. Archive the JSONL, CSV, JSON, original CSV labels and revision together. Raw logs may contain participant text and initials. Obtain consent or remove identifying details before public release.
