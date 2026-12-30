# AI-Powered Resume Screening and Job Recommendation System

A complete, end-to-end full-stack web application built with **Python, Flask, Natural Language Processing (NLTK), Scikit-learn, SQLAlchemy, MySQL, HTML5, CSS3, JavaScript, Bootstrap 5, and Chart.js**.

Candidates can register, upload PDF resumes, inspect automated NLP extraction and resume quality scores, view dynamically ranked job recommendations powered by **TF-IDF Vectorization + Cosine Similarity** and a **Machine Learning job role classifier**, perform detailed **Skill Gap Analysis**, and track progress through interactive **Chart.js** visualizations.

> **100% Free & Open-Source** — Runs completely locally with zero paid APIs or API keys required.

---

## Project Folder Structure

```text
resume_screening_system/
├── app.py                        # Main Flask application, auth, CSRF, routes & JSON APIs
├── config.py                     # MySQL (primary) & SQLite dev fallback configuration
├── init_db.py                    # CLI database initializer and sample job seeder
├── requirements.txt              # Open-source Python dependencies
├── .env.example                  # Environment variable template
├── database/
│   ├── schema.sql                # Full MySQL 8.0+ DDL (12 tables) + 12 sample jobs
│   ├── models.py                 # SQLAlchemy ORM models matching schema.sql 1-to-1
│   └── db.py                     # Engine factory, session manager & idempotent seeding
├── models/
│   └── job_matching.py           # TF-IDF + Cosine Similarity matcher & ML Role Classifier
├── modules/
│   ├── resume_parser.py          # PDF validation, pdfplumber/pypdf extraction & parsing
│   ├── skill_extractor.py        # 130+ skill dictionary, aliases & proficiency inference
│   ├── resume_analyzer.py        # NLTK preprocessing, keywords & 0-100 quality score
│   ├── job_recommender.py        # Dynamic job matching orchestration & DB persistence
│   ├── skill_gap_analyzer.py     # Existing/missing/improve/recommended skills & roadmap
│   └── sample_data.py            # 12 sample job roles & learning guidance dictionary
├── templates/                    # 10 pages + base layout + error page
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── upload_resume.html
│   ├── analysis.html
│   ├── recommendations.html
│   ├── job_details.html
│   ├── skill_gap.html
│   ├── profile.html
│   └── error.html
├── static/
│   ├── css/style.css
│   ├── js/main.js
│   ├── js/charts.js
│   └── images/hero-illustration.svg
├── samples/                      # 3 ready-to-upload sample PDF resumes + generator
│   ├── generate_sample_resumes.py
│   ├── sample_resume_python_ml.pdf
│   ├── sample_resume_data_analyst.pdf
│   └── sample_resume_frontend.pdf
├── tests/
│   └── test_app.py               # Unit & full end-to-end pytest suite
└── uploads/                      # Securely stored uploaded PDFs (UUID-prefixed)
```

---

## Database Design (`resume_screening_db`)

All **12 relational tables** are defined in both [database/schema.sql](database/schema.sql) and [database/models.py](database/models.py) with primary keys, foreign keys (`ON DELETE CASCADE`), unique constraints, and indexes:

1. `users` — Registered user accounts with hashed passwords
2. `candidate_profiles` — Editable personal profile & links
3. `resumes` — Uploaded PDF metadata, extracted text, NLP metadata & ML role prediction
4. `extracted_skills` — Normalized technical skills, category, frequency & proficiency
5. `education_details` — Parsed degrees, fields, institutions, years & GPA
6. `work_experience` — Parsed roles, companies, durations & descriptions
7. `certifications` — Parsed certifications, issuers & years
8. `job_roles` — Catalog of 12 active job roles across engineering, data, AI & cloud
9. `job_descriptions` — Descriptions, responsibilities, required/preferred skills & eligibility
10. `job_matches` — TF-IDF Cosine Similarity & multi-factor compatibility scores
11. `skill_gaps` — Cached skill gap breakdowns, readiness score & learning plan
12. `analysis_history` — Candidate activity and screening audit log

---

## Machine Learning & NLP Architecture

- **PDF Extraction (`modules/resume_parser.py`)**: Validates `.pdf` extension, `%PDF-` magic bytes, and 5 MB max size; extracts text via `pdfplumber` (falling back to `pypdf` or PyMuPDF if needed). Uses regex + section segmentation to extract candidate details, education, experience, certifications, and projects.
- **Skill Taxonomy (`modules/skill_extractor.py`)**: 130+ canonical skills across 9 categories with alias normalization (`sklearn` → `Scikit-learn`, `reactjs` → `React`, `postgres` → `PostgreSQL`) and strict context guards for short names (`C`, `R`, `Go`, `Rust`) to eliminate false positives.
- **NLP Pipeline (`modules/resume_analyzer.py`)**: Lowercasing, noise/URL/email cleaning, NLTK tokenization, stop-word removal, WordNet lemmatization, unigram/bigram keyword scoring, section completeness checks, and a transparent 6-dimension 0–100 Resume Quality Score.
- **Job Matching (`models/job_matching.py` — `JobMatcher`)**: Fits Scikit-learn `TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)` on the live active job descriptions + candidate resume and computes **exact Cosine Similarity**. Combines:
  - Required & Preferred Skill Match (**42%**)
  - TF-IDF Cosine Similarity (**28%**)
  - Education Alignment (**10%**)
  - Experience Alignment (**10%**)
  - Projects Relevance (**5%**)
  - Certifications Relevance (**5%**)
- **Job Role Classification (`models/job_matching.py` — `JobRoleClassifier`)**: Trains a Scikit-learn `Pipeline(TfidfVectorizer → LogisticRegression)` across all 12 roles with 5-fold stratified cross-validation, caches it via `joblib`, and predicts the candidate's top-3 best-fit roles with probability scores.

---

## Step-by-Step Installation & Setup

### 1. Prerequisites
- **Python 3.10+** (tested with Python 3.12)
- **MySQL Server 8.0+** (or XAMPP / MariaDB) — *Note: If MySQL Server is not running yet, the app automatically supports a local SQLite dev fallback so you can launch and test immediately.*
- **VS Code** (recommended with the Python extension)

### 2. Open the Project & Install Dependencies

```powershell
cd c:\Users\hp\Downloads\new_project\resume_screening_system

# Optional: create & activate a virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# Install required packages
pip install -r requirements.txt

# Download NLTK corpora (one-time)
python -c "import nltk; [nltk.download(p) for p in ('punkt', 'punkt_tab', 'stopwords', 'wordnet', 'omw-1.4')]"
```

### 3. Configure Environment Variables

Copy `.env.example` to `.env` and update your values:

```powershell
Copy-Item .env.example .env
```

Edit `.env`:
```env
SECRET_KEY=replace-with-a-strong-random-string
FLASK_DEBUG=true
DB_ENGINE=mysql
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DB=resume_screening_db
ALLOW_SQLITE_FALLBACK=true
```

### 4. Set Up MySQL Database (`resume_screening_db`)

Start MySQL Server, then choose **Option A** (SQL script) or **Option B** (Python initializer):

**Option A — Import `database/schema.sql` directly:**
```powershell
mysql -u root -p < database\schema.sql
```
*(Or open `database/schema.sql` in MySQL Workbench / phpMyAdmin and execute it.)*

**Option B — Use `init_db.py` (creates tables & seeds sample jobs):**
```powershell
python init_db.py
```

> **Quick Local Run Without MySQL:** Leave `ALLOW_SQLITE_FALLBACK=true` (or set `DB_ENGINE=sqlite` in `.env`). The app creates `database/resume_screening_dev.db` using the exact same SQLAlchemy schema and displays `Local SQLite Mode` in the top bar until you connect MySQL.

---

## Running in VS Code

1. Open `c:\Users\hp\Downloads\new_project\resume_screening_system` in VS Code.
2. Select your Python interpreter (`Ctrl+Shift+P` → **Python: Select Interpreter**).
3. Open a VS Code integrated terminal and run:
   ```powershell
   python app.py
   ```
4. Open your browser to: **http://127.0.0.1:5000**

---

## Sample Resumes & Test Scenarios

Three realistic PDF resumes are included in `samples/` and can also be downloaded directly from the Home page or Upload Resume page:

| Sample Resume | Best Expected Matches | Missing Skills Example |
|---|---|---|
| `sample_resume_python_ml.pdf` | Machine Learning Engineer, Python Developer, AI Engineer | React, TypeScript (for Frontend Developer) |
| `sample_resume_data_analyst.pdf` | Data Analyst, SQL Developer, Data Scientist | PyTorch, Docker (for ML Engineer) |
| `sample_resume_frontend.pdf` | Frontend Developer, Web Developer, Full Stack Developer | TensorFlow, NLP (for AI Engineer) |

### Recommended Manual Test Scenarios
1. **Register & Profile**: Register a new account, edit your profile & links, and test invalid email / short password validation.
2. **Invalid Upload Guard**: Attempt uploading a `.txt` or renamed non-PDF file — verify clear rejection message.
3. **Upload & NLP Analysis**: Upload `sample_resume_python_ml.pdf`; inspect candidate contact info, resume score breakdown, NLTK token counts, top keywords, ML role prediction, and extracted skills.
4. **Job Recommendations**: Filter matches by category (`AI & Machine Learning`) and minimum score slider; click **Recompute Scores** and inspect **Job Details**.
5. **Skill Gap Analysis**: Switch the target role dropdown to **Frontend Developer** to verify missing required skills (`React`, `TypeScript`, etc.), priority guidance, learning roadmap, and interactive Chart.js charts.
6. **Dashboard & History**: Visit **Dashboard** to verify KPI cards, all 3 Chart.js charts, and recent `analysis_history` entries; upload a second sample PDF and test the **Resume Switcher**.
7. **JSON Export & Deletion**: Export analysis JSON from `/analysis/<id>/export`, then delete a resume from `/upload` and confirm records cascade cleanly.

### Automated Test Suite

Run the full unit + end-to-end test suite with:
```powershell
pytest -v
```

---

## Key API Endpoints

| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| `GET` | `/api/health` | Public | DB backend status, active jobs count, ML CV accuracy |
| `GET` | `/api/jobs` | Public | Full catalog of active job roles & descriptions |
| `GET` | `/api/dashboard/charts?resume_id=` | Session | Live Chart.js JSON datasets for dashboard |
| `GET` | `/api/resumes/<id>/analysis` | Owner | Structured NLP & skill analysis JSON |
| `GET` | `/api/resumes/<id>/matches` | Owner | Ranked TF-IDF job matches JSON |
| `GET` | `/api/skill-gap/<resume_id>/<job_id>` | Owner | Dynamic skill gap comparison JSON |

---

## Security Features

- Password hashing via Werkzeug (`scrypt` / `pbkdf2`)
- CSRF token protection on every state-changing form
- `HttpOnly`, `SameSite=Lax` session cookies
- Strict owner-only authorization checks across resumes, matches, skill gaps, exports, and deletes
- PDF extension + `%PDF-` magic byte + file size validation with UUID-prefixed filenames
- Parameterized SQLAlchemy ORM queries and Jinja2 auto-escaping (XSS prevention)
