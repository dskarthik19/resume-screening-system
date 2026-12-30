"""Generate 3 realistic sample PDF resumes for end-to-end testing and demos."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

OUT_DIR = Path(__file__).resolve().parent


def _build_pdf(filename: str, data: dict) -> Path:
    dest = OUT_DIR / filename
    doc = SimpleDocTemplate(
        str(dest),
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
    )
    styles = getSampleStyleSheet()
    name_style = ParagraphStyle("Name", parent=styles["Heading1"], fontSize=18, textColor=colors.HexColor("#0f172a"), spaceAfter=4)
    contact_style = ParagraphStyle("Contact", parent=styles["Normal"], fontSize=9.2, textColor=colors.HexColor("#475569"), spaceAfter=8)
    section_style = ParagraphStyle("Section", parent=styles["Heading2"], fontSize=11, textColor=colors.HexColor("#4338ca"), spaceBefore=10, spaceAfter=3)
    body_style = ParagraphStyle("Body", parent=styles["Normal"], fontSize=9.5, leading=13.5, textColor=colors.HexColor("#1e293b"), spaceAfter=4)
    subhead_style = ParagraphStyle("Subhead", parent=styles["Normal"], fontSize=9.8, leading=13.5, textColor=colors.HexColor("#0f172a"), spaceAfter=2)

    story = [
        Paragraph(data["name"], name_style),
        Paragraph(data["contact"], contact_style),
        HRFlowable(width="100%", thickness=1.2, color=colors.HexColor("#4f46e5")),
        Spacer(1, 6),
        Paragraph("PROFESSIONAL SUMMARY", section_style),
        Paragraph(data["summary"], body_style),
        Paragraph("TECHNICAL SKILLS", section_style),
    ]
    for label, vals in data["skills"]:
        story.append(Paragraph(f"<b>{label}:</b> {vals}", body_style))

    story.append(Paragraph("WORK EXPERIENCE", section_style))
    for exp in data["experience"]:
        story.append(Paragraph(f"<b>{exp['title']}</b> | {exp['company']} | {exp['duration']}", subhead_style))
        for b in exp["bullets"]:
            story.append(Paragraph(f"- {b}", body_style))
        story.append(Spacer(1, 3))

    story.append(Paragraph("PROJECTS", section_style))
    for proj in data["projects"]:
        story.append(Paragraph(f"<b>{proj['title']}</b>", subhead_style))
        story.append(Paragraph(proj["desc"], body_style))
        story.append(Spacer(1, 2))

    story.append(Paragraph("EDUCATION", section_style))
    for edu in data["education"]:
        story.append(Paragraph(edu, body_style))

    story.append(Paragraph("CERTIFICATIONS", section_style))
    for cert in data["certifications"]:
        story.append(Paragraph(f"- {cert}", body_style))

    doc.build(story)
    return dest


SAMPLES = [
    (
        "sample_resume_python_ml.pdf",
        {
            "name": "Aarav Mehta",
            "contact": "aarav.mehta@example.com | +91 98765 43210 | linkedin.com/in/aaravmehta | github.com/aaravmehta",
            "summary": (
                "Python and Machine Learning Engineer with 3+ years of experience building Flask REST APIs, "
                "NLP text classification pipelines, and containerized Scikit-learn and TensorFlow models "
                "backed by MySQL and PostgreSQL databases."
            ),
            "skills": [
                ("Programming Languages", "Python, SQL, JavaScript, Bash"),
                ("Frameworks & APIs", "Flask, FastAPI, Django, SQLAlchemy, REST API, OOP, Data Structures"),
                ("Machine Learning & NLP", "Machine Learning, Scikit-learn, TensorFlow, PyTorch, NLP, NLTK, spaCy, Deep Learning, Feature Engineering, Model Deployment, XGBoost, Pandas, NumPy"),
                ("Databases & DevOps", "MySQL, PostgreSQL, Redis, Docker, Git, GitHub, Linux, CI/CD, Pytest, AWS"),
            ],
            "experience": [
                {
                    "title": "Machine Learning Engineer",
                    "company": "NovaTech AI Labs",
                    "duration": "2024 - Present",
                    "bullets": [
                        "Designed end-to-end NLP classification pipelines in Python, Scikit-learn, and NLTK improving resume parsing accuracy by 28% across 15,000+ documents.",
                        "Deployed TensorFlow and XGBoost inference microservices using FastAPI, Flask, Docker, and GitHub CI/CD pipelines achieving 120ms p95 latency.",
                        "Optimized MySQL and PostgreSQL queries with indexing strategies, cutting report execution time by 45%.",
                    ],
                },
                {
                    "title": "Python Backend Developer",
                    "company": "CloudGrid Systems",
                    "duration": "2022 - 2024",
                    "bullets": [
                        "Built scalable Flask REST APIs with SQLAlchemy ORM, JWT authentication, and Redis caching serving 40,000+ monthly active users.",
                        "Automated unit testing with Pytest and Linux deployment scripts, reducing production rollbacks by 35%.",
                    ],
                },
            ],
            "projects": [
                {
                    "title": "Smart Resume Screening & Job Matcher",
                    "desc": "Built a Python, Flask, NLTK, TF-IDF, and Scikit-learn web app with MySQL persistence to extract technical skills, compute Cosine Similarity scores, and visualize skill gaps.",
                },
                {
                    "title": "Customer Churn Prediction API",
                    "desc": "Trained XGBoost and PyTorch models on 120,000+ records with feature engineering and deployed containerized REST endpoints using Docker and MLflow.",
                },
            ],
            "education": [
                "B.Tech in Computer Science and Engineering, National Institute of Technology, 2022 | CGPA: 8.85/10",
            ],
            "certifications": [
                "AWS Certified Machine Learning Specialty - Amazon Web Services (2024)",
                "Deep Learning Specialization - DeepLearning.AI / Coursera (2023)",
                "TensorFlow Developer Certificate - Google (2023)",
            ],
        },
    ),
    (
        "sample_resume_data_analyst.pdf",
        {
            "name": "Maya Kapoor",
            "contact": "maya.kapoor@example.com | +1 415-555-0194 | linkedin.com/in/mayakapoor | github.com/mayakapoor",
            "summary": (
                "Detail-oriented Data Analyst with 2+ years of experience turning complex SQL and Excel datasets "
                "into executive Power BI and Tableau dashboards. Experienced in Python, Pandas, EDA, Statistics, "
                "and A/B Testing to drive revenue and retention insights."
            ),
            "skills": [
                ("Analytics & BI", "SQL, Excel, Power BI, Tableau, Data Visualization, Business Intelligence, EDA, Statistics, A/B Testing, ETL"),
                ("Programming & Libraries", "Python, Pandas, NumPy, Matplotlib, Seaborn, SQL, R"),
                ("Databases & Tools", "MySQL, PostgreSQL, Snowflake, BigQuery, Git, Jupyter"),
            ],
            "experience": [
                {
                    "title": "Data Analyst",
                    "company": "RetailPulse Analytics",
                    "duration": "2024 - Present",
                    "bullets": [
                        "Built automated Power BI and Tableau KPI dashboards tracking customer churn, increasing stakeholder reporting speed by 50%.",
                        "Wrote complex SQL queries across MySQL and PostgreSQL databases and cleaned 500,000+ transaction rows using Python and Pandas.",
                        "Conducted A/B testing and hypothesis testing for pricing experiments, lifting conversion rate by 8%.",
                    ],
                },
                {
                    "title": "Junior Business Analyst",
                    "company": "FinEdge Solutions",
                    "duration": "2023 - 2024",
                    "bullets": [
                        "Automated weekly financial Excel models using pivot tables, Power Query, and ETL scripts.",
                        "Delivered exploratory data analysis reports in Matplotlib and Seaborn for quarterly leadership reviews.",
                    ],
                },
            ],
            "projects": [
                {
                    "title": "E-Commerce Sales & Cohort Dashboard",
                    "desc": "Developed an interactive Power BI and SQL analytics suite highlighting monthly cohort retention, top product SKUs, and revenue seasonality.",
                },
                {
                    "title": "Telecom Churn Exploratory Study",
                    "desc": "Performed EDA and statistical analysis in Python, Pandas, NumPy, and Seaborn identifying key churn drivers across 7,000+ customer profiles.",
                },
            ],
            "education": [
                "Bachelor of Science in Data Science and Statistics, University of California, 2023 | GPA: 3.78/4.0",
            ],
            "certifications": [
                "Google Data Analytics Professional Certificate - Coursera (2023)",
                "Microsoft Certified: Power BI Data Analyst Associate - Microsoft (2024)",
            ],
        },
    ),
    (
        "sample_resume_frontend.pdf",
        {
            "name": "Daniel Brooks",
            "contact": "daniel.brooks@example.com | +1 206-555-0148 | linkedin.com/in/danielbrooks | github.com/danielbrooks",
            "summary": (
                "Creative Frontend Developer specializing in responsive React, TypeScript, and modern JavaScript "
                "web applications. Passionate about accessible UI design, Tailwind CSS, Bootstrap, performance "
                "optimization, and REST API integration."
            ),
            "skills": [
                ("Frontend & UI", "HTML, CSS, JavaScript, TypeScript, React, Next.js, Redux, Tailwind CSS, Bootstrap, Sass, Responsive Design"),
                ("Tooling & Testing", "Git, GitHub, Vite, Webpack, Jest, Cypress, REST API, GraphQL, Agile"),
                ("Additional", "Node.js, SQL"),
            ],
            "experience": [
                {
                    "title": "Frontend Developer",
                    "company": "BrightPixel Studio",
                    "duration": "2023 - Present",
                    "bullets": [
                        "Engineered reusable React and TypeScript component libraries with Tailwind CSS, reducing UI bug reports by 40%.",
                        "Integrated REST API and GraphQL endpoints with Redux Toolkit state management for 25,000+ monthly active users.",
                        "Authored automated Jest and Cypress test suites reaching 91% component coverage across critical checkout flows.",
                    ],
                },
                {
                    "title": "Web Developer Intern",
                    "company": "CivicWeb Digital",
                    "duration": "2022 - 2023",
                    "bullets": [
                        "Built accessible HTML5, CSS3, Bootstrap 5, and JavaScript responsive portals improving Lighthouse performance scores to 96%.",
                    ],
                },
            ],
            "projects": [
                {
                    "title": "DevBoard Task Workspace",
                    "desc": "Created a Next.js, React, TypeScript, and Tailwind CSS kanban application with keyboard shortcuts and drag-and-drop columns.",
                },
                {
                    "title": "Responsive E-Learning Portal",
                    "desc": "Designed a mobile-first HTML, CSS, JavaScript, and Bootstrap web portal consuming REST APIs with interactive progress tracking.",
                },
            ],
            "education": [
                "Bachelor of Science in Computer Science, University of Washington, 2022 | GPA: 3.65/4.0",
            ],
            "certifications": [
                "Meta Front-End Developer Professional Certificate - Meta / Coursera (2023)",
            ],
        },
    ),
]


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for fname, payload in SAMPLES:
        path = _build_pdf(fname, payload)
        print(f"Generated: {path} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
