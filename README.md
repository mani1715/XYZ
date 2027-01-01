# Fetal Health Risk Assessment

A web application that classifies cardiotocography (CTG) segments as **Normal**, **Suspect** or **Pathological** using 21 numeric features. It lets users compare two models on the same segment and see which inputs contributed most to each result.

> **For education and research only.** Use public CTG examples or simulated data. The models have no clinical validation and cannot establish fetal safety or support treatment decisions.

## Features

- **Assessments** — Enter values manually, import a CSV or explore the evaluation records. Filter by prediction, reference label, missed cases or false alarms. Export filtered results as CSV or an individual assessment as a PDF.
- **Model comparison** — Compare CatBoost with a stacking ensemble that combines XGBoost, LightGBM and CatBoost using logistic regression.
- **Explanations** — Explore SHAP contributions in English and Telugu for the experimental index. View class-level contributions, a separate review score and LIME explanations for the stack.
- **Doctor workspace** — Manage simulated profiles, save assessments and track reviews separately for each model.
- **Admin workspace** — Manage accounts, review access events and export aggregate trends. Admins cannot open individual assessments.

## Data and evaluation

The project reads [CTG.xls](data/CTG.xls) from the [UCI Cardiotocography dataset](https://doi.org/10.24432/C51S4N) by D. Campos and J. Bernardes (2000), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Of 2,126 segments, 16 were excluded during duplicate and conflicting-label checks. The remaining 2,110 were split by source recording to keep segments from the same recording together. Training and model selection used 1,636 segments. Evaluation used **474 segments from 73 other recordings**.

| Model | Accuracy | Macro F1 | Pathological recall | Pathological precision |
| --- | ---: | ---: | ---: | ---: |
| CatBoost v1 (default) | 93.25% | 88.34% | 54/57 (94.74%) | 98.18% |
| Stack v2 | 91.98% | 85.43% | 54/57 (94.74%) | 100.00% |

### Pathological review

A separate random forest flags a segment for review when its score reaches 13 out of 100. Every Pathological prediction is also flagged. The original class and probabilities stay unchanged.

| Method | Detected | Missed | False alarms out of 417 | Precision |
| --- | ---: | ---: | ---: | ---: |
| CatBoost alone | 54 | 3 | 1 | 98.18% |
| Stack alone | 54 | 3 | 0 | 100.00% |
| Either model with the additional check | 56 | 1 | 25 | 69.14% |

Combined review reached **98.25% recall**. It caught two more Pathological segments and missed `CTG-0598`. The 57 Pathological segments came from just 11 recordings. These are internal results on a previously examined evaluation set. Saved and manually entered cases lack reference labels and are excluded from these metrics.

The experimental index weights the three class probabilities by 0, 50 and 100. Neither the index nor the review score is a clinical probability. SHAP describes how inputs influence model output and cannot establish cause.

[Classification results](artifacts/report.json) · [Ensemble validation](artifacts/validation.json) · [Pathological audit](artifacts/study/pathology-audit.json) · [Data and model checksums](artifacts/study/manifest.json)

## Run locally

The repository includes trained models and the compiled React interface. Keep the server on localhost and load only trusted model files.

### Docker Compose

```sh
docker compose up -d --build --wait
```

Open `http://127.0.0.1:5080`. For a new database, run this command once to create the initial accounts.

```sh
docker compose exec -T bondam python access.py bootstrap
```

### Python on Windows

With Python 3.10 installed, run these commands from the project directory. Skip the bootstrap command if the database already has an administrator.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python access.py bootstrap
.\.venv\Scripts\python app.py
```

Open `http://127.0.0.1:5050`. The native server uses `cases.sqlite`. Docker uses a separate persistent volume. Accounts and saved records stay in their respective databases.

### Accounts

On a fresh database, bootstrap creates **Student** (Doctor) and **admin** (Admin) and prints unique temporary passwords. Store them privately. Each user must choose a new password of 12–128 characters at first sign-in. Temporary passwords expire after seven days. Existing installations retain their accounts when the application is rebuilt.

A local operator can recover an account with `python access.py recover USERNAME` or `docker compose exec -T bondam python access.py recover USERNAME`. Recovery ends active sessions and issues a new temporary password.

## Development and testing

The backend uses Flask and SQLite. Docker serves the application with Waitress. The frontend uses React, TypeScript and Three.js. Node.js is only required for frontend builds and browser tests.

| Task | Command |
| --- | --- |
| Install frontend dependencies (Node.js 24) | `npm ci` |
| Type-check and build the interface | `npm run build` |
| Install research and test dependencies | `python -m pip install -r study-requirements.txt` |
| Run Python tests | `python -m pytest -q` |
| Install browser test tools | `python -m pip install playwright` then `python -m playwright install chromium` |
| Test roles, browser workflows and responsive layouts | `npm run test:ui` |
| Check predictions and explanations for all Pathological examples | `python audit_pathology.py --full` |

Run Python commands in the project environment. Rebuild Docker after changing source files, frontend assets or model artifacts.

## Reproduce the models

Training overwrites generated artifacts. Run the following in a separate working copy with the research dependencies installed.

```sh
python train.py
python evaluate.py
python train_pathology.py
python audit_pathology.py --full
python plots.py
python study.py
python evidence.py
```

[Model equations](MATH.md) · [Test coverage](TESTING.md) · [Study reporting](TRIPOD.md) · [Media credits](MEDIA.md)
