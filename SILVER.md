# 50 completed reference answers

Open [Question-Answers-50.html](Question-Answers-50.html) for the questions, results and reference SQL. [eval/silver.csv](eval/silver.csv) contains the original 50 draft questions and IDs, difficulty, expected action, SQL, provenance, short answers, dimensions, row counts, paths and SHA-256 digests. All labels are AI-generated. Automated checks verified execution and geometry. No human reviewer is claimed.

The course requires a separately human-labelled gold set. The previous draft questions in eval/gold.csv now have exposed answers in this practice set. For independent evaluation, collect new questions, replace the draft wording and have the team author and review SQL without referring to these answers. Do not copy this CSV into the human gold slot.

## Check the answers

After npm install, run the following from the project directory.

```bash
npm run evaluate -- check silver
```

This re-executes each reference on the bundled database, checks that the result is nonempty and compares the complete ordered output with the stored JSON and its checksum. Files under eval/expected are gzip-compressed JSON objects containing columns and rows. The digest covers decompressed UTF-8 bytes. All 50 queries returned results totalling 95,452 rows. A separate NumPy calculation reproduced all 95,392 visual cells from the original PNG thumbnails. The remaining 60 rows contain metadata and statistics.

## Interpretation choices

The wording remains identical to the earlier 50 questions. Use the contract in EVALUATION.md. Metadata includes the full record even for a question about a single field. Statistics include luminance and all three mean channels. Lists default to five records in ascending ID order. Dates in a range include both endpoints. For joins1 the reference orders luminance from brightest to darkest. Other ranking directions are explicit. If a reader interprets joins1 differently, clarify that wording before using the question.

Renders default to 64 columns, with the original aspect ratio and a height correction for ASCII. The renderer never enlarges a crop. For ascii4 the requested cap of 128 gives 103 actual columns for The Scream. For pixel4 it gives 86 for Mona Lisa. Composition1 mirrors left to right after cropping. Composition3 includes two works in brightness order.

## Run the application against the references

```bash
npm run evaluate -- collect silver rules --tag practice
```

Read several outputs. Then run the scoring and report commands.

```bash
npm run evaluate -- score silver rules --tag practice
npm run report -- reports/silver_practice
```

The packaged [Quick mode comparison](reports/silver_quick.html) matched 46 of 50. Cases ascii1, ascii3 and spatial5 returned metadata instead of the requested visual output. Case joins1 sorted darkest first. The references were left unchanged after scoring. This is a separate set from the existing 425-decision evaluation. The [five-system comparison](reports/silver_final.html) contains 250 decisions for the same 50 questions, including a fresh Quick mode run. The older Quick-only report is retained for comparison and excluded from the 675-decision count. For a new model run use npm run model, then replace rules with rules A B C D in both commands and choose a new tag.
