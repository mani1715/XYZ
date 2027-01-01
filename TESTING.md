# AIML-A02 verification record

Checks run on the local Windows workspace and loopback Docker deployment. The results apply to this build and these environments.

|Check|Observed result|
|---|---|
|`python -m pytest -q`|36 passed. Thirteen warnings came from Matplotlib's use of deprecated pyparsing APIs.|
|Initial accounts|A fresh database provisions Student as a doctor and admin as an administrator. The test covers first-use activation, doctor access and rejection of admin requests.|
|`npm run build`|Strict TypeScript and esbuild completed.|
|`npm run test:ui`|Chromium passed the doctor model, record, index filter, CSV export and admin permission workflows with isolated temporary accounts.|
|Responsive and keyboard checks|20 views tested at 320, 390, 430, 768, 1024, 1100 and 1366 pixels. No reported overflow or clipped controls in the checked regions. Axe checks at 390 and 1366 found no flagged violations in the tested rules after correcting keyboard focus for scrollable tables.|
|Sign-in scenes|`python check_animation.py` checks all three views, video and canvas updates, visibility changes, keyboard controls, stills, narrow screens, reduced motion, persistence, loading failures and recovery.|
|Dashboard artwork|`python check_dashboards.py` covers both roles at ten widths from 320 to 1366 pixels, silent video playback and 3D lighting, reduced-motion stills, keyboard pause and persistence on reload.|
|Workbook and web data|Compared every held-out record ID, label and input against CTG.xls for both models. All development inputs matched the SHAP reference matrix.|
|SHAP index explanation|Checked an analytical two-feature interaction and grouped histogram inputs, then verified signed contributions, baseline, ranking, repeatability, three index bands and reconstruction with CatBoost and Stack. Exercised English and Telugu, all 19 groups, model switching, a new assessment and saved records.|
|Pathological review|The full audit compared both models on 474 held-out records. It checked individual predictions and reconstruction of both SHAP outputs for all 57 Pathological cases with both models. The browser checks cover additional flags, missed records, English and Telugu, and filtered CSV exports.|
|Review queue and comparison|Verified manual acknowledgment, reopening, persistence, model version and owner isolation, stale revision rejection, edit reset, cleanup and upgrades from schemas 1 and 2. The comparison test checks both predictions against the CTG-0598 reference.|
|Usability tools|Verified header-only, malformed, out-of-range and extra-column rejection. A synthetic pair of extreme responses yielded mean and median 50, sample SD 70.71. These are test fixtures only.|
|Reports|Rendered the one-page primer and both two-page model examples and inspected all five pages. Browser downloads returned PDF files.|
|Research|Ten preprocessing settings × three folds, 12 paper-style evaluations, four sets of 40 vote trials and 48 ablation rows. Baseline macro-F1 matched the original report.|
|Deployment|Docker Compose rebuilt and reported healthy on 5080. Native service on 5050. Unauthenticated trend requests rejected on both.|

## Coverage

- [API checks](test_app.py) cover role enforcement, wrong-role login, first sign-in, password changes, recovery, expiry, throttling, disabling, previous schema upgrades, private ownership, input validation, predictions, SHAP reconstruction, PDFs and trends. A simulated edit across models adds a second snapshot, a different doctor cannot delete it, and owner deletion clears both snapshots.
- [Study checks](test_study.py) cover split isolation, train-only scaling and feature selection, saved calibration fits, decision boundaries, band edges, invalid SUS responses and empty input.
- [Browser workflows](smoke.py) and [responsive checks](check_ui.py) cover representative screens and actions. Login, password setup, dashboard, record search, assessment list, case detail, model overview, validation, review desk, new assessment, patient list, accounts, audit, trends and usability scoring are included in the geometry checks.

## Scope limits

These checks cannot establish clinical safety, accessibility conformance across all devices, secure production hosting or usability with faculty. The prototype requires human review. Its report identifiers and study data must be limited to public or simulated examples. The administrative reporting API reveals small aggregate counts, so the service stays on loopback.

