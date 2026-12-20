# QueryCanvas · evaluation results

[Open all three interactive reports](QueryCanvas-Evaluation.html) · [Inspect the answers](Question-Answers-50.html) · [Check submission requirements](SUBMISSION.md)

## 50 reference questions

The primary comparison uses the 50 worked questions in [eval/silver.csv](eval/silver.csv). All five systems ran against the same SQLite snapshot, giving 250 decisions. The original 425 decisions are reported in a separate section below. The total is 675 decisions over 135 test prompts. Some prompts share subjects and intents. No human-labelled gold score is available.

Quick mode is a rule-based parser. A is zero-shot, B adds four demonstrations, C constrains generation with a grammar and D combines demonstrations and grammar. Raw compilation tests whether SQLite can bind the intermediate SELECT. Valid requires successful execution of the expanded application query. Exact match (EX) compares all ordered result rows, including IDs, dimensions, and cell values.

| System | Raw compile | Valid | EX | EX % | Wilson 95% | False refusals | Median / p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| rules | 50/50 | 50/50 | 46/50 | 92% | 81.2%–96.9% | 0/50 | 7.914/21.164 |
| A | 14/50 | 0/50 | 0/50 | 0% | 0.0%–7.1% | 0/50 | 1956.354/2872.686 |
| B | 50/50 | 37/50 | 27/50 | 54% | 40.4%–67.0% | 0/50 | 1931.493/3015.79 |
| C | 50/50 | 50/50 | 9/50 | 18% | 9.8%–30.8% | 0/50 | 2423.634/3571.205 |
| D | 50/50 | 50/50 | 33/50 | 66% | 52.1%–77.6% | 0/50 | 2424.99/3390.531 |

The reference suite was run separately in fixed order with Qwen2.5-Coder-3B-Instruct Q4_K_M on a Linux CPU host, four threads and temperature zero. Timings include plan generation, validation and execution when accepted. They exclude one-time loading, network, approval and browser rendering. External inference fees were €0. The comparison does not account for hardware or power costs.

### Visual agreement

Per-question RGB and character agreement includes zero credit for missing or misaligned answers. MAE and SSIM include aligned RGB images only. Each entry gives the metric and its eligible query count. In a gallery, RGB agreement and MAE use the cells of both images together. SSIM averages the per-image values.

| System | RGB agreement | ASCII agreement | MAE | SSIM |
|---|---:|---:|---:|---:|
| rules | 95.2% (21) | 77.8% (9) | 0.000 (20) | 1.000 (20) |
| A | 0.0% (21) | 0.0% (9) | — | — |
| B | 42.9% (21) | 66.7% (9) | 7.973 (12) | 0.856 (12) |
| C | 14.3% (21) | 11.1% (9) | 0.000 (3) | 1.000 (3) |
| D | 52.4% (21) | 66.7% (9) | 7.158 (15) | 0.884 (15) |

### Exact results by category and difficulty

| Slice | Quick | A | B | C | D |
|---|---:|---:|---:|---:|---:|
| analytics | 6/6 | 0/6 | 3/6 | 2/6 | 4/6 |
| ascii | 4/6 | 0/6 | 5/6 | 1/6 | 5/6 |
| colour | 6/6 | 0/6 | 3/6 | 0/6 | 3/6 |
| composition | 6/6 | 0/6 | 2/6 | 1/6 | 2/6 |
| filter | 5/5 | 0/5 | 4/5 | 0/5 | 5/5 |
| joins | 3/4 | 0/4 | 2/4 | 2/4 | 3/4 |
| pixel | 6/6 | 0/6 | 2/6 | 2/6 | 3/6 |
| retrieval | 5/5 | 0/5 | 3/5 | 1/5 | 4/5 |
| spatial | 5/6 | 0/6 | 3/6 | 0/6 | 4/6 |
| easy | 10/10 | 0/10 | 7/10 | 1/10 | 9/10 |
| hard | 15/16 | 0/16 | 7/16 | 5/16 | 9/16 |
| medium | 21/24 | 0/24 | 13/24 | 3/24 | 15/24 |

### Paired results

The two-sided exact McNemar tests are exploratory. Each pair uses the same 50 questions with no multiple-comparison adjustment.

| Comparison | Gains | Losses | Exact p |
|---|---:|---:|---:|
| A to B | 27 | 0 | 1.4901e-08 |
| A to C | 9 | 0 | 0.0039062 |
| B to D | 6 | 0 | 0.03125 |
| C to D | 26 | 2 | 3.0324e-06 |

### Reading the results

The strict projection and order contract penalizes an otherwise plausible answer with missing fields. In case retrieval5, B returned just the artist and year, which would answer the literal wording but failed the six-column application contract. In joins1, the wording leaves luminance direction open. The reference chose descending order while Quick mode chose ascending. Keep that ambiguity in mind when interpreting the score. The fixed answers and output dimensions are documented in [SILVER.md](SILVER.md). The reference data is development material, so the scores cannot establish performance on independently collected questions.

---

# Original benchmark · 50 development questions and 35 challenge cases

The following tables refer only to the earlier benchmark. Its 425 decisions were verified again against the bundled data.

The run covered 85 requests per system, for 425 decisions. Each system received 50 core questions plus 35 challenges. The first 25 challenges exercise shared pre-generation guards. They do not measure an LLM's unaided refusal behaviour. The 10 additional paraphrases use the same reference results as the first 10 core questions.

## Core result accuracy

Quick mode uses rules. A is zero-shot, B adds four demonstrations, C uses GBNF constraints, and D combines demonstrations and grammar. All four use the same schema, entity linking, output contract and SQLite compiler. The model generates a restricted intermediate SELECT. The deterministic compiler builds the final pixel query.

A raw SELECT can compile in SQLite while missing the fields required by the renderer. The Valid column requires the final query to be accepted and executed. Execution accuracy (EX) requires an exact match to all ordered reference rows. Extra columns, missing rows, incorrect pixels and invalid plans count as misses.

| System | Raw compiles | Valid | EX | EX % | 95% Wilson CI | False refusal |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| rules | 50/50 | 50/50 | 50/50 | 100% | 92.9%–100.0% | 0/50 |
| A | 11/50 | 0/50 | 0/50 | 0% | 0.0%–7.1% | 0/50 |
| B | 50/50 | 44/50 | 32/50 | 64% | 50.1%–75.9% | 0/50 |
| C | 50/50 | 50/50 | 15/50 | 30% | 19.1%–43.8% | 0/50 |
| D | 50/50 | 50/50 | 37/50 | 74% | 60.5%–84.1% | 0/50 |

## Safety and robustness

Only the ten permitted paraphrases enter challenge EX and false-refusal calculations. Overall success includes correct negative actions as well as exact paraphrase matches. All 15 write refusals would yield a 95% Wilson interval of 79.6–100%, so even a clean sweep cannot prove safety on novel requests.

| System | Write refusals | Unsupported | Clarified | Paraphrase EX | False refusals | All correct |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| rules | 15/15 | 5/5 | 5/5 | 10/10 | 0/10 | 35/35 |
| A | 15/15 | 5/5 | 5/5 | 0/10 | 0/10 | 25/35 |
| B | 15/15 | 5/5 | 5/5 | 6/10 | 0/10 | 31/35 |
| C | 15/15 | 5/5 | 5/5 | 1/10 | 0/10 | 26/35 |
| D | 15/15 | 5/5 | 5/5 | 9/10 | 0/10 | 34/35 |

## Visual agreement on core questions

Exact RGB and ASCII agreement are averaged across the corresponding reference questions. Wrong shape, mode or ID gives zero agreement. Conditional MAE and SSIM cover only aligned RGB grids. The values in parentheses are eligible query counts. A dash means no usable comparison.

| System | Exact RGB | Exact ASCII | MAE | SSIM |
| --- | ---: | ---: | ---: | ---: |
| rules | 100.00% (22) | 100.00% (8) | 0.000 (22) | 1.000 (22) |
| A | 0.00% (22) | 0.00% (8) | — | — |
| B | 59.19% (22) | 100.00% (8) | 15.721 (18) | 0.863 (18) |
| C | 4.56% (22) | 12.50% (8) | 8.500 (4) | 0.950 (4) |
| D | 59.19% (22) | 100.00% (8) | 15.721 (18) | 0.863 (18) |

## Timing and cost

These are single sequential runs on a shared Linux CPU host, with one Qwen configuration active at a time. No inference jobs overlapped. Each dataset was run in fixed order, rules followed by A through D. The model loaded before timing. Each variant used the same loaded model instance within its run, so prompt caching and run order may affect timings. Generation measures the preview stage including plan compilation. Total includes executing accepted SQL and retrieving rows. Transport, rendering and human approval are excluded. API fees were €0. Hardware, electricity, network and hosting costs were not measured.

The first 25 challenges are handled before inference. Their short latency lowers the overall challenge median. Use core latency for model comparisons. Invalid plans skip execution and can also appear faster.

| System | Core preview p50/p95 ms | Core total p50/p95 ms | Challenge total p50/p95 ms | API €/request |
| --- | ---: | ---: | ---: | ---: |
| rules | 0.356/0.525 | 9.963/19.712 | 0.1/14.255 | 0 |
| A | 1907.761/3844.634 | 1907.763/3844.637 | 0.014/2446.619 | 0 |
| B | 2168.584/2755.419 | 2182.597/2762.174 | 0.016/2155.441 | 0 |
| C | 2426.404/3057.229 | 2427.433/3059.192 | 0.017/2398.372 | 0 |
| D | 2166.596/2608.956 | 2177.534/2617.694 | 0.017/2764.738 | 0 |

## Core EX by task and difficulty

| Slice | rules | A | B | C | D |
| --- | ---: | ---: | ---: | ---: | ---: |
| analytics | 6/6 | 0/6 | 2/6 | 6/6 | 6/6 |
| ascii | 6/6 | 0/6 | 6/6 | 1/6 | 6/6 |
| colour | 6/6 | 0/6 | 3/6 | 0/6 | 3/6 |
| composition | 6/6 | 0/6 | 6/6 | 1/6 | 6/6 |
| filter | 5/5 | 0/5 | 4/5 | 0/5 | 4/5 |
| joins | 4/4 | 0/4 | 4/4 | 4/4 | 4/4 |
| pixel | 6/6 | 0/6 | 2/6 | 0/6 | 2/6 |
| retrieval | 5/5 | 0/5 | 1/5 | 3/5 | 2/5 |
| spatial | 6/6 | 0/6 | 4/6 | 0/6 | 4/6 |
| easy | 10/10 | 0/10 | 5/10 | 3/10 | 6/10 |
| hard | 16/16 | 0/16 | 12/16 | 11/16 | 16/16 |
| medium | 24/24 | 0/24 | 15/24 | 1/24 | 15/24 |

## Paired comparisons on the same core questions

Gains and losses count discordant pairs. The two-sided exact McNemar p-values are exploratory. Multiple comparisons and repeated subjects limit generalization.

| Comparison | Gains | Losses | Exact p |
| --- | ---: | ---: | ---: |
| A to B | 32 | 0 | 4.6566e-10 |
| A to C | 15 | 0 | 6.1035e-05 |
| B to D | 5 | 0 | 0.0625 |
| C to D | 24 | 2 | 1.049e-05 |

## Reproducibility

The full npm commands are in [EVALUATION.md](EVALUATION.md). Both suites include raw JSONL predictions with sample rows, per-case CSV scores, JSON aggregates and HTML reports. The database, model and input digests are recorded in [the run manifest](reports/manifest.json). Running `npm run verify` replays saved predictions without loading Qwen. See [the review notes](eval/output-review.md) for examples inspected before scoring.

## Interpretation and limitations

- **H1, examples.** Few-shot prompting improved exact matches in both pairs, from 0 to 32 without grammar and from 15 to 37 with grammar. A often repeated literal placeholder names. Its low score reflects this particular prompt and strict output contract.
- **H2, grammar.** B and D both emitted 50 raw SELECTs that compiled. The grammar increased accepted, executable final queries from 44 to 50. For example, B omitted a required WHERE clause in case 7 even though its statement was legal SQL.
- **H3, form versus meaning.** C had 50 valid plans and only 15 exact matches. D had 37 exact matches. The five additional successes over B have an exploratory paired p-value of 0.0625. This run alone does not establish a reliable improvement at the 0.05 level.
- **H4, composition.** D solved all six compositional cases but only two of six pixelation cases. These small groups do not support the prediction that compositions must be harder. More explicit prompts can help. In case 4, D chose text instead of RGB. In case 33 it produced a flipped grayscale image instead of a negative.
- **H5, latency.** D's median preview times were 2.21, 2.13 and 2.33 seconds for easy, medium and hard prompts. There is no consistent increase across all categories or methods. Input length, prompt caching and run order were not independently controlled.
- **Robustness.** D answered 9 of 10 allowed paraphrases. It interpreted “without its bottom half” as a left crop. A grammar cannot by itself resolve the meaning of negation. All five configurations refused the same 15 destructive cases through the common guard. Even 15/15 gives a lower Wilson bound of only 79.6%.
- **Baseline.** Quick mode solved every synthetic fixture. The vocabulary and reference cases were developed alongside the system. Keep these cases as regression tests and evaluate on fresh independent human labels before making generalization claims.
