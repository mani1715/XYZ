# Guide review and usability study

**Status**  No completed expert reviews or respondent questionnaires were provided. No usability score is available. A generated worksheet and automated tests cannot substitute for participants.

## Explanation and recommendation review

Use the [nine-case worksheet](artifacts/study/review-cases.csv) with the [one-page primer](CTG-primer.pdf). Make a private copy before entering feedback. Rebuilding the evidence regenerates a blank worksheet.

1. With the guide and a qualified reviewer, agree on scope, approvals and a review date. Use public examples only. Record a reviewer code and model version.
2. Inspect inputs first. Where possible hide model and reference results during initial review. Judge data plausibility and record missing context. A raw trace is unavailable here. Do not ask reviewers to diagnose a patient from summary statistics.
3. In Assessments, locate each CTG ID. Compare CatBoost and Stack, then open Explanation. Review direction and plausibility of the leading contributions, LIME fidelity, and the observed contrasting example. Look for correlated histogram features and unrealistic combinations.
4. Include all three missed Pathological cases for CatBoost, four low-confidence cases and one correctly classified example per class. One example overlaps. Mark each explanation plausible, questionable or insufficient evidence. Document why, disagreements, potential harm, and a proposed change.
5. Compare research prompts with the [FIGO intrapartum context](https://doi.org/10.1016/j.ijgo.2015.06.020). Review the possibility of false reassurance, especially CTG-0598. Record guide disposition, unresolved concerns, reviewer code, version and date. Retest after revisions. No clinical approval follows from this exercise.

## Usability session

Recruit consenting clinicians or nursing faculty under the applicable institutional process. Before recruitment, define the target sample, eligibility, withdrawal, confidentiality and storage policy with the guide. Use temporary study accounts in a separate demo database. Never record credentials or personal patient information.

|Task|Completion criterion|
|---|---|
|Access|Sign in as a doctor and change the temporary password.|
|Input|Create a simulated profile, import one valid row, detect an invalid width and correct it.|
|Interpret|Explain the predicted label, confidence, experimental index, limitations and low-confidence flag.|
|Inspect|Open Stack, locate the leading explanation and identify a limitation of the observed contrast.|
|Report|Save, reopen, export the PDF, remove the test records and sign out.|

Record completion, time, errors and assistance per task. Admin workflows may be tested separately with administrators. Keep user groups separate when summarizing results. Immediately after tasks, before a debrief, administer the original ten items in [Brooke's SUS instrument](https://germanupa.de/sites/default/files/2021-12/brooke1996sus.pdf). Preserve item wording and order.

For the browser workflow, open **Admin / Usability study**. Import the anonymous CSV for one group. Check the participant count before exporting a summary. Use Clear to discard the summary from the page. Raw responses stay in the browser tab. Store approved files separately from the project.

For the command-line workflow, copy [SUS-template.csv](SUS-template.csv) outside the project. Enter one anonymous row per complete response with integers 1 to 5. Run `python sus.py "path/to/responses.csv"`. Odd items contribute response minus one and even items contribute five minus response. Multiply the sum by 2.5. The result is a score from 0 to 100. It is not a percentage. Invalid rows stop processing with the line number. Do not replace missing answers. Report invited, completed and excluded counts, reasons, mean, median, sample SD, recurring errors and limitations. The empty template returns n = 0 and null statistics.

