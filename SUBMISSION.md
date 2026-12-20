# Submission audit · QueryCanvas

**Assessment: technical implementation available locally, course submission incomplete.** Checked against [the course catalogue](https://i-yam.github.io/nlp_milestones/), including the seven general rules and Track C brief 17, on 18 December 2026. No numerical execution-accuracy threshold appears in this brief. An accuracy percentage by itself cannot establish a grade.

## Brief 17

| Requirement | Finding | Evidence or remaining work |
|---|---|---|
| Schema-aware generation | Implemented within a bounded SQL language | model.py gives Qwen the catalog fields and the expected SELECT shape. engine.py supplies entity hints and expands the projection into SQLite operations. The model does not write arbitrary SQL algorithms. |
| Few-shot examples | Implemented | examples.txt supplies four demonstrations in B and D. |
| Grammar constraints | Implemented | The llama.cpp sampler receives select.gbnf in C and D. Validation follows generation in all systems. |
| Read-only execution | Implemented and tested | engine.py uses a read-only URI, query-only mode, a SQLite authorizer, row and time limits and SELECT validation. |
| Show before execution | Implemented and tested | The first POST previews the final SQL. The second redeems the corresponding five-minute token. The API does not accept SQL from the client. |
| 50 gold questions | **Outstanding** | eval/silver.csv holds 50 worked development references. The source fields record how the answers were generated. No human-labelled gold score exists. The corresponding draft wording in eval/gold.csv has been exposed. Replace it with fresh questions and have people label them independently. |
| Refusal of destructive requests | Demonstrated on the challenge suite | The shared pre-inference guard refused all 15 destructive requests per system. The same guard runs for every configuration. See reports/safety_final.html and the separate database tests. |
| POST /query with SQL and result | Implemented locally | Use the second, approved POST to obtain both values. Interactive documentation is at /docs. |
| Demo data, schema and seeds | Packaged | schema.sql, seed.py, data/catalog.json, data/images and data/CREDITS.md reproduce the SQLite demo. The ZIP also includes canvas.db. The database is not yet available through a public service. |
| Public repository and testable service | **Outstanding** | The ZIP is unpublished. The Dockerfile is provided for deployment. No public URL or public repository has been verified. |

## Seven general rules

1. **Test set first — unmet.** The protocol and draft questions preceded the full implementation. The course requires manual labelling before development, which did not happen. Later labels cannot change the chronology. Ask the instructor whether a newly collected and frozen human evaluation is acceptable as a remedy.
2. **Baseline first — evidence available.** The initial zero-shot model was tried on a small in-memory catalogue. The full database runs compare Quick mode with A through D. The initial prototype only covered a subset of the final pipeline.
3. **Early deployment — unmet.** A local health check ran early. No first-session online endpoint is documented. Later deployment can satisfy the running-service requirement, but cannot establish early publication.
4. **Manual readings — team responsibility.** DESIGN.md has a checklist for the six shared and five brief-specific readings. Team completion has not been verified.
5. **Read outputs before scoring — partial evidence.** eval/output-review.md records assistant observations before scoring. The team should review raw output itself and document its own error predictions before computing new metrics.
6. **Small and free — demonstrated.** The local Qwen model and rules incur no external inference fee. The reports contain latency and quality figures. Electricity and hardware costs were not measured.
7. **Own the implementation — team responsibility.** The code map in DESIGN.md explains each stage. The reviewer must be able to trace and defend the code, including the compiler and evaluation methods.

## Before submission

- Confirm the proposed remedy for the test-set timing and confirm the restricted SELECT design with the instructor. No retrospective claim is made about compliance.
- Collect a new set independently, label it manually and preserve the original development results. Follow EVALUATION.md. The optional human challenge sheet is separate from the 50 core questions.
- Review the reading list and inspect the outputs as a team. Keep anonymized evidence of annotations, disagreements and decisions.
- Publish the reviewed source, schema, permitted seed files, anonymized gold questions and reports. Exclude credentials and model weights. Obtain permission for participant data and keep image credits.
- Deploy a model-enabled service or agree on a local model demonstration with the instructor. Default Docker builds and npm start use Quick mode. Test the public URL from another device and verify that Qwen D is selectable, the preview shows SQL, approval returns SQL and results, replay fails, and a destructive request returns no approval.
- Share the repository URL, deployed URL and short run instructions with the opposing team.

## Audit commands

From the project directory, run npm install, then npm test and npm run verify. The latter checks all 675 decisions, including the original 425, and verifies the practice matrices against the thumbnails. No model download is needed for saved-output verification.

Run npm run evaluate -- check gold to validate a future human sheet. The included blank answer fields intentionally cause a validation error. Do not copy the worked references into that sheet.
