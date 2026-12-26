# Fetal Health Risk Assessment

**AIML-A02** · An educational CTG classifier and local review workspace. Use public examples and simulated inputs only. This system has no clinical validation and must not guide care.

[Module audit and study results](MODULES.md) · [Review II equations](MATH.md) · [Testing](TESTING.md) · [Reviewer protocol](REVIEW.md) · [TRIPOD+AI](TRIPOD.md)

## Final-year demonstration

Start with the [eight-page project report](Project-Report.pdf) and [viva and demonstration guide](VIVA.md). Run `python project_report.py` to rebuild the report from the bundled study. Its comments about the published models and sample cases apply to this release.

- **Doctor / Review desk** lists the current doctor's saved cases with pending reviews ordered by confidence. Low confidence filters pending cases. Each model has independent review status. An input save starts another revision and clears both acknowledgments. A review records a workflow check only. Older records without events start at revision zero.
- **Compare models** runs CatBoost and Stack on the same values and displays the two independent SHAP estimates. Opening one of the nine public examples from the desk starts on this tab. A CSV worksheet gives a blank row for each model and example.
- **Admin / Usability study** processes anonymous Q1 to Q10 responses within the browser tab. Download a blank template, import one group of responses and export only the resulting aggregate summary. The [review protocol](REVIEW.md) describes participant and reporting requirements.

## Docker deployment

Open **http://127.0.0.1:5080** and sign in with the assigned role. In the doctor workspace, choose **Stack v2** in the header to enable the additional explanations. The selector persists for this tab. Predictions are recomputed when switching models. Saved inputs are re-scored by the selected model. Each save separately records its original score, class, band, confidence, model and rule versions for activity reporting. Use **Model results** for the validation tables and plots.

From this folder run `docker compose up -d --build --wait` to deploy, `docker compose ps` to check readiness, and `docker compose down` to stop. Compose uses a dedicated SQLite volume, separate from the native development server. No accounts or data are copied between them. The container runs Waitress as an unprivileged user on a loopback-only published port. Only load trusted project model artifacts. Joblib deserialization can execute code.

## Maternity scenes and motion controls

Use the sign-in scene picker to switch between pregnancy, a sample 3D ultrasound and a sleeping newborn. On smaller screens select the heart, 3D or baby icon. The doctor dashboard features a parent and newborn. The administrator view shows a stethoscope and laptop.

Each view uses a silent local video with a matching still. The ultrasound is stock footage of a 3D scan, independent of every record and prediction. The other scenes include a subtle lighting effect that responds to the pointer. See [scene credits and preparation](MEDIA.md).

Use the pause button or focus it and press Space to stop playback. The browser remembers this preference across sign-in and both workspaces. Reduced motion starts with stills. Playback stops when the scene is out of view or the tab is hidden. The still remains available if the video cannot load.

Run `npm run build` after changing the frontend. Rebuild Docker with `docker compose up -d --build --wait`. With the service running on port 5080, `python check_animation.py` verifies the public views. Set BONDAM_URL to check another local instance. Run `python check_dashboards.py` to test both roles with a temporary database.

## Why did the model give this index?

In **Assessments**, open a case or run a new preview. **AI explanation** shows the largest two changes in the experimental index and, when available, the largest offsetting change of at least 0.05 points. The language button switches the index explanation between English and Telugu. The detailed view ranks all factors by absolute impact. Rates in the summary are rescaled from events per second to an equivalent rate per ten minutes. They are not event counts from a new recording.

The index uses the active model's probabilities after temperature scaling for CatBoost or the final logistic stage for Stack. For each of the 1,636 development records, the app substitutes the case's features in a seeded random order and its reverse. It averages the changes in the 0-100 index using [permutation SHAP](https://shap.readthedocs.io/en/latest/generated/shap.PermutationExplainer.html). Histogram minimum, maximum and width always move together. These 19 grouped estimates plus the average index reconstruct the case index before rounding. Each input median is shown for context only.

The explanation estimates how the model responds to the inputs. Correlated features can share attribution and mixed examples can be unrealistic. These estimates do not establish causes or clinical risk. The class waterfall uses TreeSHAP in raw class scores. LIME on Stack uses local probability weights. Their values have different units and should not be added together. Page two of each English PDF includes the index explanation and the separate class waterfall.

## Review and exports

In **Assessments**, filter by Low, Intermediate or High index to review a score band. The CSV export includes the filtered rows, the index band and a separate low-confidence flag. The bands use the thresholds in `rules.json`. The index is a research score.

Under **Hospital trends**, admins can export the six monthly rows shown on the page. The file contains the UTC month, counts in each index band and total saves. It excludes individual records, account names and patient identifiers.

## Doctor and admin access

|Permission|Doctor|Admin|
|---|---|---|
|Review UCI examples and model results|Yes|No|
|Run predictions, import CSV and generate reports|Yes|No|
|Read, edit or delete simulated profiles and saved cases|Own records only|No|
|Create accounts, change roles, disable or restore access|No|Other accounts only|
|Reissue an unused initial password|No|Other pending accounts only|
|Read the most recent 100 access and account events|No|Yes|
|View aggregate hospital trends without identifiers|No|Yes|
|Change personal password and sign out|Yes|Yes|

Public self-registration is disabled. Selecting a role at sign-in must match the role in SQLite. Server permissions apply even when URLs are entered manually. The admin access log excludes case and patient events. The application makes no independent check of professional qualifications.

### Hospital trends

Admins can open **Hospital trends** for counts of Low, Intermediate and High experimental index bands in six UTC calendar months, including months with no activity. Each new save or edit adds an event. Assessment deletion clears its history. Existing cases without snapshots and unsaved examples do not contribute. The API returns only months and three counts across both models, without case details. Small counts may still be identifying in a small population. Use simulated data only. The upgrade to database schema 2 preserves existing accounts and records.

### First sign-in and recovery

The original local deployment was initialized separately. Archives contain no account database. For a **new empty database only**, the server operator can run the relevant command once. It generates unique temporary passwords and displays them in that terminal. Do not log, commit or share this output. Give each user only their own credential.

- Docker on port 5080 uses `docker compose exec -T bondam python access.py bootstrap`.
- The separate native database on port 5050 uses `python access.py bootstrap` from this directory.

Choose Doctor or Admin, enter the matching username and temporary password, then set a new password of 12–128 characters. Temporary passwords expire after seven days. The first two usernames normally match the lowercase roles. Pre-existing accounts retain their names, passwords and records. They migrate to disabled doctor accounts for the administrator to review. No previous user is automatically promoted.

Use **Accounts → Add account** to provision more users. **Manage** changes a role, enables or disables access, or issues another first-use password before activation. Disabling or changing a role signs the affected user out without deleting their records. Users can change their own passwords from the sidebar. Changing a password invalidates other sessions.

Recovery for a lost password on an activated account requires the trusted local server operator. Use `docker compose exec -T bondam python access.py recover USERNAME` or `python access.py recover USERNAME` on the appropriate host. This replaces the password, revokes sessions and returns a temporary password. There is no public recovery endpoint. Handle the output privately.

Session checks use the database on every protected request. Sessions expire after 30 minutes without protected requests or eight hours total. Restarting the web server also ends sessions. Repeated unsuccessful sign-ins are limited to six attempts per username in a five-minute window. The service is for loopback use only. Do not expose it publicly or store real clinical data.

## Doctor workspace guide

- **Dashboard** shows UCI demo assessments by default. Signed-in users can switch between the demo dataset and **My cases**. The two populations are separate. Points on the chart summarize consecutive groups in record order. Hover or focus the plot and press the arrow keys for group details. This is not a time series.
- **Assessments** searches and sorts the current dataset. Select a row for probabilities, SHAP contributions, input values and a PDF. The table export includes predictions. For input, download the separate CSV template under **Feature guide** or **Import CSV**. Supply exactly one row and the 21 unique codes. Columns can be reordered.
- **Patients** creates simulated profiles with generated IDs. You can link a new or edited assessment. Optional age and gestation at enrollment never enter the model. Removing a profile unlinks its saved assessments. Deleting an assessment removes that record permanently.
- **New assessment** groups the numeric inputs into three steps. Complete them manually, load an example or import a CSV. A draft is retained for the current form in the tab. Run the assessment, review the result and save it after signing in. A PDF for a preview has no saved ID.
- Use **Ctrl / Cmd + K** to find records across both sets and **Alt + N** to start an assessment. The help dialog lists the shortcuts. Signing out clears the current draft. Do not put real personal data in the app, files or downloads.

## Frontend and browser checks

The React and TypeScript source is in src. The compiled static bundle, icons and Inter font are included so the server needs no CDN or Node runtime. After changing the UI, use Node.js 24, run `npm ci` and `npm run build`, then rebuild the Docker service. The Python server serves the same bundle.

Install Playwright for Python and its browser with `python -m pip install playwright` and `python -m playwright install chromium`. Run `npm run test:ui` for doctor and admin workflows, geometry checks and axe-core checks. These tests start a temporary server with its own SQLite database and temporary credentials. They never need the deployed accounts. Set BONDAM_BROWSER to firefox to exercise an installed Playwright Firefox.

## Phase two experiments

The first three steps of the reproduction workflow are `python train.py`, `python evaluate.py` and `python plots.py`. The first script trains CatBoost v1 and the original baselines. The second creates Stack v2, reference vectors, validation tables and test explanations. The third refreshes plots. The two models use the same data ordering and split from dataset.py.

- XGBoost, LightGBM and a fixed CatBoost produce three margins each. A logistic meta-classifier combines nine out-of-fold margins. Its regularization is selected from 0.01, 0.1 and 1 on development meta-features. These internal scores reuse base fits across meta-folds and are tuning diagnostics only. No outer validation or holdout row fits its own stack. Soft voting averages probabilities and weighted voting doubles CatBoost's weight.
- Two repetitions of three grouped development folds (seeds 129 and 317) compare nine candidates. See artifacts/folds.csv for each split, artifacts/cv.csv for means and sample SDs, and artifacts/validation.json for prediction disagreement, per-class recall, confusion matrices, calibration bins and paired tests. CV folds overlap across repetitions and should not be treated as six independent studies.
- Weighted voting led development macro-F1 at 82.61% ± 2.07 percentage points. Stack reached 82.01% ± 2.74 points. On the previously inspected 474-row holdout, stack macro-F1 was 85.43% versus 89.59% for RF + SMOTE. The stack classified 32 of 60 Suspect segments correctly. CatBoost v1 stays the default. The stack is available for investigation.
- Resampling 73 recording groups with replacement 2,000 times gave a percentile interval of −8.97 to −0.43 percentage points for stack minus forest macro-F1. Exact McNemar on segment correctness gives p = 0.115 and may be affected by within-recording dependence. Wilcoxon on paired per-recording correct-count differences gives p = 0.128. These tests do not test macro-F1. All comparisons are exploratory and unadjusted.
- Per-class tree contributions are combined linearly with meta coefficients. The bias includes the intercept. Reconstructed softmax outputs were checked against predictions across the holdout. LIME fits a local surrogate on 1,500 perturbations and shows weighted R². Perturbations may violate feature relationships. The contrast is the nearest observed development vector by standardized Euclidean distance with a different predicted class. It is not a minimal intervention. Permutation importance averages six shuffles per feature. The SHAP versus permutation rank correlation is 0.808.

## Run locally

Both trained models, the frontend bundle and evaluation artifacts are included. From the project directory on Windows with Python 3.10 run

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python app.py
```

Open http://127.0.0.1:5050. Choose **Label mismatches** on the dashboard to inspect mistakes. Open a row for class probabilities and SHAP contributions. Use **New assessment → Load example** to start with valid inputs. An admin creates accounts. Sign in as a doctor to access the assessment workspace. A session expires when the server restarts. Account hashes, feature vectors and an audit of writes and sign-ins persist in cases.sqlite. This is a single-process development server with no clinician credential verification. Keep it on loopback.

Run `python -m pytest -q` for backend checks. Study and notebook dependencies are listed below.

## Data and protocol

[Campos, D. & Bernardes, J. (2000). Cardiotocography. UCI Machine Learning Repository](https://doi.org/10.24432/C51S4N), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original [archive](https://archive.ics.uci.edu/static/public/193/cardiotocography.zip) is in data/ctg.zip. The processed demonstration rows include derived model outputs. IDs indicate one-based data row numbers.

Use the complete workflow below to refresh the application and study artifacts together. Archive SHA-256 is BA2853564E282779907242B7BD8A83265D9FC4E79BB008573967DAA16677BB6C.

- Use the normalized LB through Tendency columns from Data. Exclude morphology labels, file metadata and segment boundaries from inputs. NSP 1, 2 and 3 map to Normal, Suspect and Pathological. Original frequencies were 1,655, 295 and 176.
- Round features to eight decimals, collapse identical labeled rows and exclude vectors with conflicting labels. This removes 16 rows. Verify segment alignment against Raw Data and group on FileName. A file can contain multiple segments. Patient identifiers are unavailable.
- Hold out the first shuffled stratified group fold of five (seed 42). Development has 1,636 segments and evaluation has 474 from 73 unseen source files. Three grouped development folds supply out-of-fold predictions. Forest + SMOTE is a separate holdout comparison fitted only on development data.
- Nine Optuna TPE trials tune CatBoost by pooled out-of-fold macro-F1. Fit one temperature on the winning trial's out-of-fold logits. This shares model selection data with calibration. The held-out partition was excluded from both. Retraining can vary across environments.
- CatBoost achieved 442/474 correct. Normal recall was 348/357, Suspect 40/60 and Pathological 54/57. Twenty suspect segments were predicted normal. Multiclass log loss increased from 0.1686 to 0.1697 after scaling. Use the probabilities cautiously. Forest + SMOTE had higher macro-F1 (89.59% vs 88.34%). CatBoost remains the demonstration model for its native per-class SHAP support.
- SHAP contributions plus the base margin recover a class logit before temperature scaling. They describe the fitted model and do not imply causation. The illustrative index uses weights 0, 50 and 100. Band boundaries at 25 and 75 and the confidence flag below 0.75 are engineering choices without validated clinical significance. No FIGO treatment rules are implemented.

## Reproduce the research package

Run from the project root with a Python 3.10 environment. This rebuilds generated files, including the blank expert worksheet. Keep completed forms and personal notebook edits separately. Retraining changes model versions. Keep a copy of a prior release when comparing results.

```powershell
python -m pip install -r study-requirements.txt
python train.py
python evaluate.py
python plots.py
python study.py
python evidence.py
python learning.py
python primer.py
python -m pytest -q
```

Study.py records the paper approximation, development comparisons, tuning traces and calibrated ablations in artifacts/study. The evidence script checks baseline agreement, makes the comparison and validation chart, publishes numeric summaries for the app, generates example reports and a review worksheet and records hashes. Run `python publish_study.py` to refresh only the summaries and chart from existing study results. Review the narrative tables in MODULES.md after retraining. The app loads its models and results at startup. Restart after changing files. Rebuild Docker to include new assets.

The doctor workspace exposes the aggregate study under **Model results → Validation → Model experiments**. Select either voting and calibration or preprocessing. The experimental configurations are offline comparisons. The serving choices remain CatBoost and Stack.

Doctor POST /predict accepts JSON with a 21-number `values` array in dictionary order and `model` equal to `cat` or `stack`. The frontend supplies the session and X-Bondam header. The response includes probabilities, band, score, uncertain, review, recommendation, modelVersion, ruleVersion, effects and steps. Admin GET /admin/trends returns six monthly aggregates. There are no automatic care decisions or external notifications.
