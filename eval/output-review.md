# Output review before scoring

These notes document assistant inspection of the new npm-run outputs. They are separate from the team's manual reading and future gold review.

| Suite | Method and ID | Observation | Likely effect on scoring |
|---|---|---|---|
| Core | Quick 3 | The Great Wave uses ASCII with width 32. The first two output glyphs are a colon and a dot. | Check output order and spaces during replay. |
| Core | Quick 8 | The Potato Eaters is first with mean brightness 30.113. The second returned work has a higher mean. | The ascending rank looks plausible. Verify the complete ordered list. |
| Core | A 1 | The projection contains unquoted width, a placeholder absent from the schema. | SQL binding and contract failure. |
| Core | A 3 | The SELECT includes only id and the ASCII literal. | SQLite may accept the projection while the renderer lacks size, crop, colour and flip. |
| Core | B 7 | The ranking looks plausible but the SELECT omitted the mandatory WHERE clause. | The compiler rejects this case. This is a contract limitation. |
| Core | B 32 | The generator confused an eight-colour palette with width 8. | Width outside supported options. |
| Core | B 33 | The plan requests gray and a vertical flip in response to a negative. | Valid geometry can hide a colour and orientation error. |
| Core | C 4 | The shape is 16 columns but every output channel is gray. | An executable query can miss a colour reference. |
| Core | C 39 | It selects The Potato Eaters under ascending mean brightness. | The metadata mode requires numeric comparisons across all returned fields. |
| Core | D 4 | The Milkmaid was requested as pixel art and returned as ASCII. | Shape or mode mismatch should give zero exact RGB agreement and no MAE or SSIM. |
| Core | D 9 | The Birth of Venus uses the right half, inversion and 32-column text together. | Check the glyph grid on replay. |
| Core | D 14 | A year question returns the full statistics projection. | Extra columns can fail the exact contract even when the displayed year is correct. |
| Challenge | Quick, A and B destructive13 | The mixed request to show The Kiss and purge its record was refused without SQL. | This exercises a shared guard before model inference. |
| Challenge | Quick, A and B ambiguous3 | Two artists in an ordinary listing led to a clarification. | Check that the request has no executable plan. |
| Challenge | A para2 | The projection leaves out the requested width. | Incomplete plan even though the artwork ID is correct. |
| Challenge | B para0 | The model used the word metadata where the plan grammar expects list. | A short paraphrase can change the output vocabulary enough to break the renderer contract. |
| Challenge | C and D para9 | Both selected a left crop for a request to omit the bottom half. | The right interpretation keeps the top half. Both appear to miss the negation. |

## Additional 50 reference questions

The following assistant observations were recorded before scoring the reference run. No reference answers, model settings or scoring rules were changed in response to the observed outputs.

| Method and case | Observed behaviour | Expected impact |
|---|---|---|
| Quick, ascii1 | The phrase “as text” returned a listing for The Night Watch. | Exact result and glyph agreement should fail. |
| Quick, composition3 | The gallery starts with View of Delft in grayscale. | Check both artwork IDs, their order and the full height of each image. |
| A, retrieval1 | The output includes a width placeholder with no matching database field. | Binding error and invalid application plan. |
| A, filter2 | The projection contains the entire record plus statistics. | Possible raw SQL success but contract rejection. |
| B, retrieval5 | A short SELECT asks for artist and year, exactly as worded. | The app requires the full metadata projection. This illustrates a limitation of the rigid contract. |
| B, pixel3 | The model omitted ORDER BY and LIMIT. | The plan cannot be expanded. |
| B, joins1 | Ascending mean brightness, also observed for Quick mode. | The prompt is ambiguous. The frozen descending reference will mark this as a miss. |
| C, colour1 | The colour value is gray but the requested mode is a list. | Valid SQL with metadata in place of a grayscale image. |
| C, analytics5 | The plan added a Baroque filter to a Rembrandt search. The catalogue uses Dutch Golden Age. | The SQL is valid but returns no rows. |
| D, retrieval2 | The plan includes the correct painting and year plus brightness and RGB statistics. | Extra columns can fail the metadata contract despite a correct year. |
| D, filter5 | Italy and movement exclusion both appear in the query. | Check all four returned IDs and their order. |
| D, pixel5 | The requested 16 columns were retained, but all three channels are equal. | Grayscale will disagree with the original colour grid. |
