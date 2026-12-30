"""Technical skill dictionary, alias normalization, frequency, and proficiency extraction."""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class SkillSpec:
    canonical: str
    category: str
    aliases: tuple[str, ...]
    is_language: bool = False
    case_sensitive: bool = False
    strict_context: bool = False


SKILL_CATALOG: tuple[SkillSpec, ...] = (
    # Programming Languages
    SkillSpec("Python", "Programming Languages", ("python", "python3"), is_language=True),
    SkillSpec("Java", "Programming Languages", ("java", "core java", "java ee", "j2ee"), is_language=True),
    SkillSpec("JavaScript", "Programming Languages", ("javascript", "ecmascript", "es6", "es6+", "vanilla js"), is_language=True),
    SkillSpec("TypeScript", "Programming Languages", ("typescript",), is_language=True),
    SkillSpec("C", "Programming Languages", ("C",), is_language=True, case_sensitive=True, strict_context=True),
    SkillSpec("C++", "Programming Languages", ("c++", "cpp"), is_language=True),
    SkillSpec("C#", "Programming Languages", ("c#", "csharp"), is_language=True),
    SkillSpec("SQL", "Programming Languages", ("sql", "t-sql", "pl/sql", "structured query language"), is_language=True),
    SkillSpec("R", "Programming Languages", ("R", "r programming", "r language", "rstudio"), is_language=True, case_sensitive=True, strict_context=True),
    SkillSpec("Go", "Programming Languages", ("golang", "Go"), is_language=True, case_sensitive=True, strict_context=True),
    SkillSpec("Rust", "Programming Languages", ("Rust", "rustlang"), is_language=True, case_sensitive=True, strict_context=True),
    SkillSpec("PHP", "Programming Languages", ("php", "php8"), is_language=True),
    SkillSpec("Ruby", "Programming Languages", ("ruby", "ruby on rails"), is_language=True),
    SkillSpec("Kotlin", "Programming Languages", ("kotlin",), is_language=True),
    SkillSpec("Swift", "Programming Languages", ("swift", "swiftui"), is_language=True),
    SkillSpec("Scala", "Programming Languages", ("scala",), is_language=True),
    SkillSpec("Bash", "Programming Languages", ("bash", "shell scripting", "shell script", "zsh"), is_language=True),
    SkillSpec("MATLAB", "Programming Languages", ("matlab",), is_language=True),
    SkillSpec("Dart", "Programming Languages", ("dart",), is_language=True),
    SkillSpec("HTML", "Programming Languages", ("html", "html5"), is_language=True),
    SkillSpec("CSS", "Programming Languages", ("css", "css3"), is_language=True),

    # Web & Frontend
    SkillSpec("React", "Web & Frontend", ("react", "react.js", "reactjs")),
    SkillSpec("Angular", "Web & Frontend", ("angular", "angularjs")),
    SkillSpec("Vue.js", "Web & Frontend", ("vue", "vue.js", "vuejs")),
    SkillSpec("Next.js", "Web & Frontend", ("next.js", "nextjs")),
    SkillSpec("Bootstrap", "Web & Frontend", ("bootstrap", "bootstrap 5", "bootstrap5")),
    SkillSpec("Tailwind CSS", "Web & Frontend", ("tailwind", "tailwind css", "tailwindcss")),
    SkillSpec("jQuery", "Web & Frontend", ("jquery",)),
    SkillSpec("Redux", "Web & Frontend", ("redux", "redux toolkit")),
    SkillSpec("Sass", "Web & Frontend", ("sass", "scss")),
    SkillSpec("Responsive Design", "Web & Frontend", ("responsive design", "responsive web design", "responsive ui", "mobile-first")),
    SkillSpec("Webpack", "Web & Frontend", ("webpack",)),
    SkillSpec("Vite", "Web & Frontend", ("vite",)),

    # Backend & APIs
    SkillSpec("Flask", "Backend & APIs", ("flask",)),
    SkillSpec("Django", "Backend & APIs", ("django", "django rest framework", "drf")),
    SkillSpec("FastAPI", "Backend & APIs", ("fastapi", "fast api")),
    SkillSpec("Node.js", "Backend & APIs", ("node.js", "nodejs")),
    SkillSpec("Express.js", "Backend & APIs", ("express.js", "expressjs")),
    SkillSpec("Spring Boot", "Backend & APIs", ("spring boot", "springboot", "spring framework", "spring mvc")),
    SkillSpec("Hibernate", "Backend & APIs", ("hibernate", "spring data jpa", "jpa")),
    SkillSpec("REST API", "Backend & APIs", ("rest api", "rest apis", "restful api", "restful apis", "restful services", "restful")),
    SkillSpec("GraphQL", "Backend & APIs", ("graphql",)),
    SkillSpec("Microservices", "Backend & APIs", ("microservices", "microservice architecture")),
    SkillSpec("ASP.NET", "Backend & APIs", ("asp.net", ".net core", "dotnet")),
    SkillSpec("WebSockets", "Backend & APIs", ("websockets", "websocket", "socket.io")),
    SkillSpec("SQLAlchemy", "Backend & APIs", ("sqlalchemy",)),

    # Data Science & Analytics
    SkillSpec("Pandas", "Data Science & Analytics", ("pandas",)),
    SkillSpec("NumPy", "Data Science & Analytics", ("numpy",)),
    SkillSpec("SciPy", "Data Science & Analytics", ("scipy",)),
    SkillSpec("Matplotlib", "Data Science & Analytics", ("matplotlib",)),
    SkillSpec("Seaborn", "Data Science & Analytics", ("seaborn",)),
    SkillSpec("Plotly", "Data Science & Analytics", ("plotly",)),
    SkillSpec("Power BI", "Data Science & Analytics", ("power bi", "powerbi", "dax")),
    SkillSpec("Tableau", "Data Science & Analytics", ("tableau",)),
    SkillSpec("Excel", "Data Science & Analytics", ("microsoft excel", "ms excel", "excel", "pivot tables", "power query")),
    SkillSpec("Statistics", "Data Science & Analytics", ("statistics", "statistical analysis", "statistical modeling", "hypothesis testing")),
    SkillSpec("Data Visualization", "Data Science & Analytics", ("data visualization", "data visualisations", "chart.js", "dashboarding")),
    SkillSpec("ETL", "Data Science & Analytics", ("etl", "elt", "data pipeline", "data pipelines")),
    SkillSpec("EDA", "Data Science & Analytics", ("eda", "exploratory data analysis")),
    SkillSpec("A/B Testing", "Data Science & Analytics", ("a/b testing", "ab testing", "split testing")),
    SkillSpec("Business Intelligence", "Data Science & Analytics", ("business intelligence", "bi dashboards", "bi reporting")),
    SkillSpec("Looker", "Data Science & Analytics", ("looker", "looker studio")),

    # Machine Learning & AI
    SkillSpec("Machine Learning", "Machine Learning & AI", ("machine learning", "supervised learning", "unsupervised learning")),
    SkillSpec("Scikit-learn", "Machine Learning & AI", ("scikit-learn", "sklearn", "scikit learn")),
    SkillSpec("TensorFlow", "Machine Learning & AI", ("tensorflow", "tf2")),
    SkillSpec("PyTorch", "Machine Learning & AI", ("pytorch",)),
    SkillSpec("Keras", "Machine Learning & AI", ("keras",)),
    SkillSpec("XGBoost", "Machine Learning & AI", ("xgboost",)),
    SkillSpec("LightGBM", "Machine Learning & AI", ("lightgbm",)),
    SkillSpec("NLP", "Machine Learning & AI", ("nlp", "natural language processing")),
    SkillSpec("NLTK", "Machine Learning & AI", ("nltk",)),
    SkillSpec("spaCy", "Machine Learning & AI", ("spacy",)),
    SkillSpec("Computer Vision", "Machine Learning & AI", ("computer vision", "image classification", "object detection")),
    SkillSpec("OpenCV", "Machine Learning & AI", ("opencv",)),
    SkillSpec("Deep Learning", "Machine Learning & AI", ("deep learning", "neural networks", "cnn", "rnn", "lstm")),
    SkillSpec("Transformers", "Machine Learning & AI", ("transformers", "bert", "distilbert", "transformer models")),
    SkillSpec("Hugging Face", "Machine Learning & AI", ("hugging face", "huggingface")),
    SkillSpec("LLM", "Machine Learning & AI", ("llm", "llms", "large language model", "large language models")),
    SkillSpec("RAG", "Machine Learning & AI", ("rag", "retrieval-augmented generation", "retrieval augmented generation")),
    SkillSpec("LangChain", "Machine Learning & AI", ("langchain",)),
    SkillSpec("Feature Engineering", "Machine Learning & AI", ("feature engineering", "tf-idf", "tfidf", "word embeddings")),
    SkillSpec("Model Deployment", "Machine Learning & AI", ("model deployment", "mlops", "inference api", "model serving")),
    SkillSpec("MLflow", "Machine Learning & AI", ("mlflow",)),
    SkillSpec("Recommendation Systems", "Machine Learning & AI", ("recommendation system", "recommendation systems", "recommender system", "cosine similarity")),
    SkillSpec("Time Series", "Machine Learning & AI", ("time series", "time-series", "forecasting", "arima")),
    SkillSpec("Generative AI", "Machine Learning & AI", ("generative ai", "genai", "gen ai")),
    SkillSpec("Prompt Engineering", "Machine Learning & AI", ("prompt engineering",)),

    # Databases & Storage
    SkillSpec("MySQL", "Databases & Storage", ("mysql",)),
    SkillSpec("PostgreSQL", "Databases & Storage", ("postgresql", "postgres")),
    SkillSpec("SQLite", "Databases & Storage", ("sqlite", "sqlite3")),
    SkillSpec("MongoDB", "Databases & Storage", ("mongodb", "mongo")),
    SkillSpec("Redis", "Databases & Storage", ("redis",)),
    SkillSpec("Oracle", "Databases & Storage", ("oracle", "oracle db")),
    SkillSpec("SQL Server", "Databases & Storage", ("sql server", "mssql", "ms sql")),
    SkillSpec("Firebase", "Databases & Storage", ("firebase", "firestore")),
    SkillSpec("Elasticsearch", "Databases & Storage", ("elasticsearch",)),
    SkillSpec("Snowflake", "Databases & Storage", ("snowflake",)),
    SkillSpec("BigQuery", "Databases & Storage", ("bigquery",)),
    SkillSpec("Cassandra", "Databases & Storage", ("cassandra",)),
    SkillSpec("DynamoDB", "Databases & Storage", ("dynamodb",)),
    SkillSpec("Query Optimization", "Databases & Storage", ("query optimization", "query tuning", "indexing strategies", "stored procedures")),
    SkillSpec("Database Design", "Databases & Storage", ("database design", "schema design", "normalization", "er diagram", "relational databases")),

    # Cloud, DevOps & Tools
    SkillSpec("AWS", "Cloud & DevOps", ("aws", "amazon web services", "ec2", "s3", "aws lambda")),
    SkillSpec("Azure", "Cloud & DevOps", ("azure", "microsoft azure")),
    SkillSpec("GCP", "Cloud & DevOps", ("gcp", "google cloud", "google cloud platform")),
    SkillSpec("Docker", "Cloud & DevOps", ("docker", "dockerfile", "docker compose", "containerization")),
    SkillSpec("Kubernetes", "Cloud & DevOps", ("kubernetes", "k8s")),
    SkillSpec("Git", "Cloud & DevOps", ("git",)),
    SkillSpec("GitHub", "Cloud & DevOps", ("github", "github actions")),
    SkillSpec("GitLab", "Cloud & DevOps", ("gitlab", "gitlab ci")),
    SkillSpec("CI/CD", "Cloud & DevOps", ("ci/cd", "cicd", "continuous integration", "continuous delivery", "continuous deployment")),
    SkillSpec("Jenkins", "Cloud & DevOps", ("jenkins",)),
    SkillSpec("Linux", "Cloud & DevOps", ("linux", "ubuntu", "centos", "debian")),
    SkillSpec("Terraform", "Cloud & DevOps", ("terraform", "infrastructure as code")),
    SkillSpec("Nginx", "Cloud & DevOps", ("nginx",)),
    SkillSpec("Apache", "Cloud & DevOps", ("apache", "apache http")),
    SkillSpec("Airflow", "Cloud & DevOps", ("airflow", "apache airflow")),
    SkillSpec("Spark", "Cloud & DevOps", ("apache spark", "pyspark", "spark")),
    SkillSpec("Hadoop", "Cloud & DevOps", ("hadoop", "hdfs")),
    SkillSpec("Kafka", "Cloud & DevOps", ("kafka", "apache kafka")),
    SkillSpec("Postman", "Cloud & DevOps", ("postman",)),
    SkillSpec("Jira", "Cloud & DevOps", ("jira",)),
    SkillSpec("VS Code", "Cloud & DevOps", ("vs code", "vscode", "visual studio code")),
    SkillSpec("Jupyter", "Cloud & DevOps", ("jupyter", "jupyter notebook")),
    SkillSpec("Maven", "Cloud & DevOps", ("maven",)),

    # Testing & Security
    SkillSpec("Pytest", "Testing & Security", ("pytest",)),
    SkillSpec("Unit Testing", "Testing & Security", ("unit testing", "unit tests", "unittest", "automated testing")),
    SkillSpec("Selenium", "Testing & Security", ("selenium",)),
    SkillSpec("JUnit", "Testing & Security", ("junit", "mockito")),
    SkillSpec("Jest", "Testing & Security", ("jest", "react testing library")),
    SkillSpec("Cypress", "Testing & Security", ("cypress",)),
    SkillSpec("OAuth", "Testing & Security", ("oauth", "oauth2")),
    SkillSpec("JWT", "Testing & Security", ("jwt", "json web token", "json web tokens")),
    SkillSpec("Cybersecurity", "Testing & Security", ("cybersecurity", "application security", "owasp", "infosec")),

    # Core CS & Methodologies
    SkillSpec("Data Structures", "Core CS & Methodologies", ("data structures", "dsa", "algorithms")),
    SkillSpec("OOP", "Core CS & Methodologies", ("oop", "object-oriented programming", "object oriented programming", "solid principles")),
    SkillSpec("System Design", "Core CS & Methodologies", ("system design", "distributed systems", "scalability")),
    SkillSpec("Agile", "Core CS & Methodologies", ("agile", "kanban")),
    SkillSpec("Scrum", "Core CS & Methodologies", ("scrum",)),
)

SKILL_LOOKUP: dict[str, SkillSpec] = {spec.canonical: spec for spec in SKILL_CATALOG}

_CONTEXT_CUE_WORDS = re.compile(
    r"\b(skills?|languages?|programming|technologies|tech stack|tools|proficient|experienced|using|with|frameworks?)\b",
    re.IGNORECASE,
)
_EXPERT_CUES = re.compile(r"\b(expert|architect|lead|mastered|extensive|production|5\+?\s*years?|[34]\+?\s*years?)\b", re.IGNORECASE)
_ADVANCED_CUES = re.compile(r"\b(advanced|proficient|strong|deployed|built|designed|implemented|optimized)\b", re.IGNORECASE)
_BEGINNER_CUES = re.compile(r"\b(basic|beginner|familiar|exposure|learning|introductory|coursework|fundamentals)\b", re.IGNORECASE)


def _compile_alias_pattern(alias: str, case_sensitive: bool) -> re.Pattern[str]:
    escaped = re.escape(alias)
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(rf"(?<![a-zA-Z0-9_+#.]){escaped}(?![a-zA-Z0-9_+#])", flags)


_COMPILED_SPECS: list[tuple[SkillSpec, list[re.Pattern[str]]]] = [
    (
        spec,
        [_compile_alias_pattern(alias, spec.case_sensitive and alias[:1].isupper()) for alias in spec.aliases],
    )
    for spec in SKILL_CATALOG
]


def _is_valid_strict_match(spec: SkillSpec, text: str, start: int, end: int) -> bool:
    """Guard ambiguous short language names like 'C', 'R', 'Go', and 'Rust' against false positives."""
    if not spec.strict_context:
        return True

    matched = text[start:end]
    if matched.lower() in {"golang", "r programming", "r language", "rstudio", "rustlang"}:
        return True

    window_start = max(0, start - 55)
    window_end = min(len(text), end + 55)
    surrounding = text[window_start:window_end]

    if spec.canonical == "C":
        prefix = text[max(0, start - 12) : start]
        suffix = text[end : min(len(text), end + 8)]
        if re.search(r"(objective[- ]|ctrl\+|grade\s+|part\s+|section\s+|vitamin\s+|b\.|m\.)$", prefix, re.IGNORECASE):
            return False
        if re.match(r"^(?:\+\+|#|:\s*\\|\d)", suffix):
            return False
        return bool(
            re.search(r"(,|/|;|\||\band\b)", surrounding)
            and (_CONTEXT_CUE_WORDS.search(surrounding) or re.search(r"\b(Python|Java|C\+\+|SQL|JavaScript|Linux)\b", surrounding))
        )

    if spec.canonical == "R":
        prefix = text[max(0, start - 10) : start]
        suffix = text[end : min(len(text), end + 6)]
        if re.match(r"^(&d|\.|\s+d\b|\s+n\b)", suffix, re.IGNORECASE):
            return False
        if re.search(r"(mr|dr|p\.|h\.|k\.|s\.|j\.)$", prefix, re.IGNORECASE):
            return False
        return bool(
            _CONTEXT_CUE_WORDS.search(surrounding)
            or re.search(r"\b(Python|SQL|Pandas|Statistics|Tableau|MATLAB|SPSS|SAS)\b", surrounding)
        )

    if spec.canonical in {"Go", "Rust"}:
        if matched != spec.canonical:
            return False
        return bool(
            _CONTEXT_CUE_WORDS.search(surrounding)
            or re.search(r"\b(Python|Java|Docker|Kubernetes|Git|API|C\+\+|TypeScript|Backend|Microservices)\b", surrounding)
        )

    return True


def _extract_snippet(text: str, start: int, end: int, radius: int = 55) -> str:
    left = max(0, start - radius)
    right = min(len(text), end + radius)
    snippet = re.sub(r"\s+", " ", text[left:right]).strip()
    if left > 0:
        snippet = "..." + snippet
    if right < len(text):
        snippet = snippet + "..."
    return snippet[:290]


def _infer_proficiency(frequency: int, context_windows: list[str], in_projects_or_exp: bool) -> str:
    combined = " ".join(context_windows)
    if _BEGINNER_CUES.search(combined) and frequency <= 2 and not in_projects_or_exp:
        return "Beginner"
    if (frequency >= 5 and in_projects_or_exp) or (_EXPERT_CUES.search(combined) and frequency >= 3):
        return "Expert"
    if frequency >= 3 or (in_projects_or_exp and _ADVANCED_CUES.search(combined)):
        return "Advanced"
    if frequency >= 2 or in_projects_or_exp:
        return "Intermediate"
    return "Beginner"


def extract_skills(
    text: str,
    sections: dict[str, str] | None = None,
) -> list[dict]:
    """Extract normalized technical skills, frequencies, categories, and proficiency levels."""
    if not text or not text.strip():
        return []

    exp_proj_text = ""
    if sections:
        exp_proj_text = "\n".join(
            [sections.get("experience", ""), sections.get("projects", ""), sections.get("certifications", "")]
        )

    extracted: list[dict] = []

    for spec, patterns in _COMPILED_SPECS:
        spans: list[tuple[int, int]] = []
        for pattern in patterns:
            for match in pattern.finditer(text):
                if _is_valid_strict_match(spec, text, match.start(), match.end()):
                    span = (match.start(), match.end())
                    if not any(not (span[1] <= s[0] or span[0] >= s[1]) for s in spans):
                        spans.append(span)

        if not spans:
            continue

        spans.sort(key=lambda s: s[0])
        frequency = len(spans)
        context_windows = [_extract_snippet(text, s, e, radius=45) for s, e in spans[:5]]
        first_snippet = _extract_snippet(text, spans[0][0], spans[0][1], radius=55)

        in_exp_proj = False
        if exp_proj_text:
            for pattern in patterns:
                if any(
                    _is_valid_strict_match(spec, exp_proj_text, m.start(), m.end())
                    for m in pattern.finditer(exp_proj_text)
                ):
                    in_exp_proj = True
                    break

        extracted.append(
            {
                "skill_name": spec.canonical,
                "category": spec.category,
                "is_programming_language": spec.is_language,
                "frequency": frequency,
                "proficiency_level": _infer_proficiency(frequency, context_windows, in_exp_proj),
                "context_snippet": first_snippet,
            }
        )

    extracted.sort(key=lambda item: (-item["frequency"], item["category"], item["skill_name"]))
    return extracted


def summarize_skills(skills: list[dict]) -> dict:
    """Build category and proficiency aggregates for dashboard visualizations."""
    by_category: dict[str, list[dict]] = defaultdict(list)
    by_proficiency: dict[str, int] = {"Expert": 0, "Advanced": 0, "Intermediate": 0, "Beginner": 0}
    languages: list[str] = []

    for skill in skills:
        by_category[skill["category"]].append(skill)
        level = skill.get("proficiency_level", "Intermediate")
        by_proficiency[level] = by_proficiency.get(level, 0) + 1
        if skill.get("is_programming_language"):
            languages.append(skill["skill_name"])

    category_counts = {cat: len(items) for cat, items in sorted(by_category.items(), key=lambda kv: -len(kv[1]))}
    return {
        "total_skills": len(skills),
        "programming_languages": languages,
        "programming_language_count": len(languages),
        "category_counts": category_counts,
        "skills_by_category": dict(by_category),
        "proficiency_counts": by_proficiency,
    }


def get_skill_category(skill_name: str) -> str:
    """Return canonical category for a skill name, defaulting to 'Technical'."""
    spec = SKILL_LOOKUP.get(skill_name)
    return spec.category if spec else "Technical"
