-- ============================================================================
-- AI-Powered Resume Screening and Job Recommendation System
-- MySQL 8.0+ Database Schema & Sample Job Seed Data
-- Database: resume_screening_db
-- ============================================================================

CREATE DATABASE IF NOT EXISTS resume_screening_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE resume_screening_db;

-- Disable FK checks briefly during clean recreation if needed
SET FOREIGN_KEY_CHECKS = 0;

-- 1. users
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(190) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(30) NOT NULL DEFAULT 'candidate',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. candidate_profiles
CREATE TABLE IF NOT EXISTS candidate_profiles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    phone VARCHAR(40) NULL,
    location VARCHAR(150) NULL,
    headline VARCHAR(200) NULL,
    summary TEXT NULL,
    education_level VARCHAR(120) NULL,
    experience_years FLOAT NOT NULL DEFAULT 0.0,
    linkedin_url VARCHAR(255) NULL,
    github_url VARCHAR(255) NULL,
    portfolio_url VARCHAR(255) NULL,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_profile_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. resumes
CREATE TABLE IF NOT EXISTS resumes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    stored_filename VARCHAR(255) NOT NULL UNIQUE,
    file_path VARCHAR(500) NOT NULL,
    file_size_bytes INT NOT NULL,
    page_count INT NOT NULL DEFAULT 1,
    raw_text LONGTEXT NOT NULL,
    cleaned_text LONGTEXT NOT NULL,
    candidate_name VARCHAR(150) NULL,
    candidate_email VARCHAR(190) NULL,
    candidate_phone VARCHAR(50) NULL,
    summary_snippet TEXT NULL,
    predicted_role VARCHAR(120) NULL,
    role_confidence FLOAT NOT NULL DEFAULT 0.0,
    resume_score FLOAT NOT NULL DEFAULT 0.0,
    total_words INT NOT NULL DEFAULT 0,
    sections_json LONGTEXT NOT NULL,
    projects_json LONGTEXT NOT NULL,
    keywords_json LONGTEXT NOT NULL,
    analysis_meta_json LONGTEXT NOT NULL,
    uploaded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_resumes_user_id (user_id),
    CONSTRAINT fk_resumes_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. extracted_skills
CREATE TABLE IF NOT EXISTS extracted_skills (
    id INT AUTO_INCREMENT PRIMARY KEY,
    resume_id INT NOT NULL,
    skill_name VARCHAR(100) NOT NULL,
    category VARCHAR(80) NOT NULL,
    is_programming_language TINYINT(1) NOT NULL DEFAULT 0,
    frequency INT NOT NULL DEFAULT 1,
    proficiency_level VARCHAR(30) NOT NULL DEFAULT 'Intermediate',
    context_snippet VARCHAR(300) NULL,
    UNIQUE KEY uq_resume_skill (resume_id, skill_name),
    INDEX idx_skills_resume_id (resume_id),
    CONSTRAINT fk_skills_resume
        FOREIGN KEY (resume_id) REFERENCES resumes(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. education_details
CREATE TABLE IF NOT EXISTS education_details (
    id INT AUTO_INCREMENT PRIMARY KEY,
    resume_id INT NOT NULL,
    degree VARCHAR(150) NOT NULL,
    field_of_study VARCHAR(150) NULL,
    institution VARCHAR(220) NULL,
    graduation_year VARCHAR(20) NULL,
    grade_or_gpa VARCHAR(40) NULL,
    raw_text TEXT NULL,
    INDEX idx_education_resume_id (resume_id),
    CONSTRAINT fk_education_resume
        FOREIGN KEY (resume_id) REFERENCES resumes(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. work_experience
CREATE TABLE IF NOT EXISTS work_experience (
    id INT AUTO_INCREMENT PRIMARY KEY,
    resume_id INT NOT NULL,
    job_title VARCHAR(180) NOT NULL,
    company VARCHAR(180) NULL,
    duration_text VARCHAR(100) NULL,
    start_year INT NULL,
    end_year INT NULL,
    description TEXT NULL,
    INDEX idx_experience_resume_id (resume_id),
    CONSTRAINT fk_experience_resume
        FOREIGN KEY (resume_id) REFERENCES resumes(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. certifications
CREATE TABLE IF NOT EXISTS certifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    resume_id INT NOT NULL,
    certification_name VARCHAR(220) NOT NULL,
    issuer VARCHAR(150) NULL,
    issue_year VARCHAR(20) NULL,
    raw_text TEXT NULL,
    INDEX idx_certifications_resume_id (resume_id),
    CONSTRAINT fk_certifications_resume
        FOREIGN KEY (resume_id) REFERENCES resumes(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. job_roles
CREATE TABLE IF NOT EXISTS job_roles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    role_name VARCHAR(120) NOT NULL UNIQUE,
    category VARCHAR(80) NOT NULL,
    experience_level VARCHAR(60) NOT NULL DEFAULT 'Mid Level',
    salary_range VARCHAR(80) NULL,
    employment_type VARCHAR(50) NOT NULL DEFAULT 'Full-time',
    location VARCHAR(100) NOT NULL DEFAULT 'Remote / Hybrid',
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_job_roles_name (role_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. job_descriptions
CREATE TABLE IF NOT EXISTS job_descriptions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    job_role_id INT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    responsibilities TEXT NULL,
    required_skills_json TEXT NOT NULL,
    preferred_skills_json TEXT NOT NULL,
    min_education VARCHAR(180) NULL,
    min_experience_years FLOAT NOT NULL DEFAULT 0.0,
    eligibility_criteria TEXT NULL,
    keywords_text TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_jd_job_role
        FOREIGN KEY (job_role_id) REFERENCES job_roles(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 10. job_matches
CREATE TABLE IF NOT EXISTS job_matches (
    id INT AUTO_INCREMENT PRIMARY KEY,
    resume_id INT NOT NULL,
    job_role_id INT NOT NULL,
    overall_score FLOAT NOT NULL,
    tfidf_cosine_score FLOAT NOT NULL DEFAULT 0.0,
    raw_cosine_similarity FLOAT NOT NULL DEFAULT 0.0,
    skill_match_score FLOAT NOT NULL DEFAULT 0.0,
    education_score FLOAT NOT NULL DEFAULT 0.0,
    experience_score FLOAT NOT NULL DEFAULT 0.0,
    certification_score FLOAT NOT NULL DEFAULT 0.0,
    project_score FLOAT NOT NULL DEFAULT 0.0,
    eligibility_status VARCHAR(60) NOT NULL DEFAULT 'Eligible',
    matched_skills_json TEXT NOT NULL,
    missing_skills_json TEXT NOT NULL,
    matched_keywords_json TEXT NOT NULL,
    explanation TEXT NOT NULL,
    rank_order INT NOT NULL DEFAULT 1,
    computed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_resume_job_match (resume_id, job_role_id),
    INDEX idx_matches_resume_id (resume_id),
    INDEX idx_matches_job_role_id (job_role_id),
    CONSTRAINT fk_matches_resume
        FOREIGN KEY (resume_id) REFERENCES resumes(id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_matches_job_role
        FOREIGN KEY (job_role_id) REFERENCES job_roles(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 11. skill_gaps
CREATE TABLE IF NOT EXISTS skill_gaps (
    id INT AUTO_INCREMENT PRIMARY KEY,
    resume_id INT NOT NULL,
    job_role_id INT NOT NULL,
    existing_skills_json TEXT NOT NULL,
    missing_skills_json TEXT NOT NULL,
    improve_skills_json TEXT NOT NULL,
    recommended_skills_json TEXT NOT NULL,
    learning_suggestions_json TEXT NOT NULL,
    readiness_percentage FLOAT NOT NULL DEFAULT 0.0,
    analyzed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_resume_job_gap (resume_id, job_role_id),
    INDEX idx_gaps_resume_id (resume_id),
    INDEX idx_gaps_job_role_id (job_role_id),
    CONSTRAINT fk_gaps_resume
        FOREIGN KEY (resume_id) REFERENCES resumes(id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_gaps_job_role
        FOREIGN KEY (job_role_id) REFERENCES job_roles(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 12. analysis_history
CREATE TABLE IF NOT EXISTS analysis_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    resume_id INT NOT NULL,
    action_type VARCHAR(60) NOT NULL DEFAULT 'RESUME_ANALYZED',
    summary VARCHAR(300) NOT NULL,
    top_job_role VARCHAR(120) NULL,
    top_match_score FLOAT NOT NULL DEFAULT 0.0,
    skills_count INT NOT NULL DEFAULT 0,
    resume_score FLOAT NOT NULL DEFAULT 0.0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_history_user_id (user_id),
    INDEX idx_history_resume_id (resume_id),
    CONSTRAINT fk_history_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_history_resume
        FOREIGN KEY (resume_id) REFERENCES resumes(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

SET FOREIGN_KEY_CHECKS = 1;

-- ============================================================================
-- Sample Job Roles & Job Descriptions (12 Roles)
-- ============================================================================

INSERT IGNORE INTO job_roles (role_name, category, experience_level, salary_range, employment_type, location, is_active) VALUES
('Python Developer', 'Software Engineering', 'Junior - Mid Level', '$70,000 - $115,000', 'Full-time', 'Remote / Hybrid', 1),
('Java Developer', 'Software Engineering', 'Junior - Mid Level', '$75,000 - $120,000', 'Full-time', 'Hybrid / On-site', 1),
('Data Analyst', 'Data & Analytics', 'Entry - Mid Level', '$60,000 - $95,000', 'Full-time', 'Remote / Hybrid', 1),
('Data Scientist', 'Data & Analytics', 'Mid Level', '$95,000 - $145,000', 'Full-time', 'Remote / Hybrid', 1),
('Machine Learning Engineer', 'AI & Machine Learning', 'Mid - Senior Level', '$110,000 - $165,000', 'Full-time', 'Remote / Hybrid', 1),
('Web Developer', 'Web Development', 'Entry - Mid Level', '$60,000 - $100,000', 'Full-time', 'Remote / Hybrid', 1),
('Frontend Developer', 'Web Development', 'Junior - Mid Level', '$70,000 - $115,000', 'Full-time', 'Remote / Hybrid', 1),
('Backend Developer', 'Software Engineering', 'Mid Level', '$85,000 - $135,000', 'Full-time', 'Remote / Hybrid', 1),
('AI Engineer', 'AI & Machine Learning', 'Mid - Senior Level', '$115,000 - $175,000', 'Full-time', 'Remote / Hybrid', 1),
('SQL Developer', 'Data & Analytics', 'Junior - Mid Level', '$65,000 - $105,000', 'Full-time', 'Hybrid / On-site', 1),
('Full Stack Developer', 'Web Development', 'Mid Level', '$85,000 - $140,000', 'Full-time', 'Remote / Hybrid', 1),
('DevOps & Cloud Engineer', 'Cloud & Infrastructure', 'Mid - Senior Level', '$100,000 - $155,000', 'Full-time', 'Remote / Hybrid', 1);

INSERT IGNORE INTO job_descriptions
    (job_role_id, description, responsibilities, required_skills_json, preferred_skills_json, min_education, min_experience_years, eligibility_criteria, keywords_text)
SELECT id,
    'Design, build, and maintain scalable Python applications, RESTful APIs, and backend automation pipelines. Collaborate with cross-functional teams to deliver clean, well-tested, production-grade software using modern Python frameworks and relational databases.',
    'Develop backend services using Flask, Django, or FastAPI; write reusable object-oriented Python code; design relational schemas and optimize SQL queries; build automated unit and integration tests; participate in code reviews and CI/CD deployment workflows.',
    '["Python", "Flask", "SQL", "REST API", "Git", "OOP", "Data Structures", "MySQL"]',
    '["Django", "FastAPI", "Docker", "Pytest", "PostgreSQL", "Redis", "Linux", "CI/CD", "AWS", "SQLAlchemy"]',
    'Bachelor''s in Computer Science, IT, or related field', 1.0,
    'Bachelor''s degree (or equivalent project experience) in CS/IT/Engineering, strong proficiency in Python programming, solid grasp of SQL databases and REST APIs.',
    'python flask django fastapi rest api backend sql mysql postgresql sqlalchemy git docker pytest oop data structures algorithms automation scripting microservices linux ci/cd'
FROM job_roles WHERE role_name = 'Python Developer';

INSERT IGNORE INTO job_descriptions
    (job_role_id, description, responsibilities, required_skills_json, preferred_skills_json, min_education, min_experience_years, eligibility_criteria, keywords_text)
SELECT id,
    'Build robust enterprise backend systems and microservices in Java using Spring Boot and Hibernate. Deliver high-availability APIs, integrate relational databases, and ensure software reliability through automated testing and agile delivery.',
    'Architect and implement Spring Boot REST services; manage ORM mappings with Hibernate; write JUnit test suites; tune JVM performance and SQL queries; maintain CI/CD pipelines with Jenkins, Maven, and Docker.',
    '["Java", "Spring Boot", "SQL", "REST API", "OOP", "Git", "Hibernate", "Data Structures"]',
    '["Microservices", "MySQL", "PostgreSQL", "JUnit", "Docker", "Kubernetes", "Jenkins", "AWS", "Kafka", "Agile"]',
    'Bachelor''s in Computer Science or Engineering', 1.0,
    'Degree in Computer Science or related discipline, hands-on experience with core Java, Spring Boot framework, relational databases, and object-oriented design patterns.',
    'java spring boot hibernate jpa microservices rest api sql mysql oracle junit maven jenkins docker kubernetes oop algorithms enterprise backend jvm agile scrum'
FROM job_roles WHERE role_name = 'Java Developer';

INSERT IGNORE INTO job_descriptions
    (job_role_id, description, responsibilities, required_skills_json, preferred_skills_json, min_education, min_experience_years, eligibility_criteria, keywords_text)
SELECT id,
    'Transform raw operational and customer datasets into actionable business insights. Build automated dashboards, perform exploratory data analysis, track KPIs, and present data-driven recommendations to product and leadership stakeholders.',
    'Extract and clean datasets using SQL and Python; build interactive BI dashboards in Power BI or Tableau; conduct statistical analysis and A/B testing; automate recurring Excel reports; document metrics and data quality standards.',
    '["SQL", "Excel", "Python", "Pandas", "Data Visualization", "Statistics", "Power BI", "EDA"]',
    '["Tableau", "NumPy", "MySQL", "PostgreSQL", "A/B Testing", "ETL", "Business Intelligence", "Matplotlib", "Seaborn", "R"]',
    'Bachelor''s in Data Science, Statistics, Economics, CS, or Mathematics', 0.5,
    'Strong quantitative foundation, proficiency in SQL querying and spreadsheet modeling, ability to visualize findings and communicate insights clearly.',
    'data analyst sql excel python pandas numpy power bi tableau statistics kpi dashboard eda exploratory data analysis visualization reporting etl bi business intelligence a/b testing'
FROM job_roles WHERE role_name = 'Data Analyst';

INSERT IGNORE INTO job_descriptions
    (job_role_id, description, responsibilities, required_skills_json, preferred_skills_json, min_education, min_experience_years, eligibility_criteria, keywords_text)
SELECT id,
    'Apply statistical modeling, machine learning, and experimentation to solve complex business problems. Develop predictive models end-to-end from feature engineering and hypothesis testing to validation and stakeholder communication.',
    'Perform exploratory data analysis on large datasets; engineer predictive features; train and evaluate classification, regression, and clustering models; run statistical experiments; collaborate with engineering to deploy validated models.',
    '["Python", "Machine Learning", "Scikit-learn", "Pandas", "NumPy", "Statistics", "SQL", "Feature Engineering"]',
    '["Deep Learning", "TensorFlow", "PyTorch", "XGBoost", "NLP", "Data Visualization", "Matplotlib", "Seaborn", "A/B Testing", "Spark", "Tableau"]',
    'Bachelor''s or Master''s in Data Science, Statistics, CS, or Math', 2.0,
    'Degree in a quantitative field, demonstrated portfolio of machine learning and statistical modeling projects, fluency in Python data stack and SQL.',
    'data scientist python machine learning scikit-learn pandas numpy scipy statistics predictive modeling regression classification clustering feature engineering sql xgboost deep learning nlp visualization hypothesis testing a/b testing'
FROM job_roles WHERE role_name = 'Data Scientist';

INSERT IGNORE INTO job_descriptions
    (job_role_id, description, responsibilities, required_skills_json, preferred_skills_json, min_education, min_experience_years, eligibility_criteria, keywords_text)
SELECT id,
    'Design, train, optimize, and productionize machine learning systems at scale. Bridge applied research and software engineering by building reproducible training pipelines, low-latency inference APIs, and robust model monitoring workflows.',
    'Build scalable ML pipelines using Scikit-learn, PyTorch, or TensorFlow; perform model evaluation, hyperparameter tuning, and feature engineering; deploy models via FastAPI/Flask and Docker containers; monitor drift and optimize inference latency.',
    '["Python", "Machine Learning", "Scikit-learn", "Deep Learning", "TensorFlow", "Feature Engineering", "Model Deployment", "Docker", "Git"]',
    '["PyTorch", "XGBoost", "NLP", "MLflow", "FastAPI", "Flask", "Kubernetes", "AWS", "SQL", "NumPy", "Pandas", "CI/CD"]',
    'Bachelor''s or Master''s in Computer Science, AI, or Machine Learning', 2.0,
    'Solid engineering fundamentals in Python, hands-on experience training and deploying end-to-end ML models into production APIs or containerized services.',
    'machine learning engineer python scikit-learn tensorflow pytorch keras xgboost deep learning mlops mlflow model deployment docker kubernetes fastapi flask feature engineering neural networks training pipeline inference monitoring aws ci/cd'
FROM job_roles WHERE role_name = 'Machine Learning Engineer';

INSERT IGNORE INTO job_descriptions
    (job_role_id, description, responsibilities, required_skills_json, preferred_skills_json, min_education, min_experience_years, eligibility_criteria, keywords_text)
SELECT id,
    'Create responsive, accessible, and fast web applications from landing pages to dynamic database-backed portals. Work across HTML, CSS, JavaScript, and server-side frameworks to deliver clean, user-friendly digital experiences.',
    'Build responsive layouts with HTML5, CSS3, Bootstrap, and JavaScript; integrate frontend components with REST APIs; optimize page speed and cross-browser compatibility; maintain backend routes and relational database content.',
    '["HTML", "CSS", "JavaScript", "Bootstrap", "Responsive Design", "Git", "REST API", "SQL"]',
    '["React", "Node.js", "Python", "Flask", "PHP", "MySQL", "Tailwind CSS", "jQuery", "MongoDB", "Linux"]',
    'Bachelor''s in CS/IT or equivalent web development portfolio', 0.5,
    'Demonstrated ability to build responsive websites with HTML, CSS, and JavaScript, plus basic familiarity with API integration and databases.',
    'web developer html html5 css css3 javascript bootstrap tailwind responsive design frontend backend rest api git github flask php node.js react mysql web application ui'
FROM job_roles WHERE role_name = 'Web Developer';

INSERT IGNORE INTO job_descriptions
    (job_role_id, description, responsibilities, required_skills_json, preferred_skills_json, min_education, min_experience_years, eligibility_criteria, keywords_text)
SELECT id,
    'Craft polished, interactive single-page applications and reusable UI component libraries using modern JavaScript, TypeScript, and React. Partner closely with UX designers to translate wireframes into accessible, pixel-accurate interfaces.',
    'Develop modular UI components in React and TypeScript; manage client-side state with Redux or Context API; consume REST/GraphQL APIs; write component tests with Jest or Cypress; optimize Core Web Vitals and accessibility.',
    '["HTML", "CSS", "JavaScript", "React", "TypeScript", "Responsive Design", "Git", "REST API"]',
    '["Next.js", "Vue.js", "Tailwind CSS", "Redux", "Sass", "Bootstrap", "Jest", "Cypress", "Webpack", "GraphQL", "Vite"]',
    'Bachelor''s in CS, Design Engineering, or equivalent portfolio', 1.0,
    'Strong command of modern ES6+ JavaScript, semantic HTML/CSS, and component-driven frameworks such as React, Angular, or Vue.js.',
    'frontend developer react typescript javascript es6 html css tailwind bootstrap redux next.js vue.js angular responsive ui ux accessibility jest cypress webpack vite graphql spa'
FROM job_roles WHERE role_name = 'Frontend Developer';

INSERT IGNORE INTO job_descriptions
    (job_role_id, description, responsibilities, required_skills_json, preferred_skills_json, min_education, min_experience_years, eligibility_criteria, keywords_text)
SELECT id,
    'Design high-throughput server-side architectures, secure authentication flows, and scalable data layers powering modern web and mobile applications. Ensure reliability, security, observability, and clean API contracts.',
    'Build REST and GraphQL APIs; model relational and NoSQL databases; implement OAuth/JWT authentication and authorization; tune SQL queries and Redis caching; containerize and deploy backend services with Docker and CI/CD.',
    '["Python", "REST API", "SQL", "Database Design", "Git", "Docker", "JWT", "System Design"]',
    '["Node.js", "FastAPI", "Flask", "Django", "PostgreSQL", "MySQL", "Redis", "MongoDB", "Microservices", "GraphQL", "AWS", "Linux", "CI/CD"]',
    'Bachelor''s in Computer Science or Software Engineering', 1.5,
    'Experience building secure, database-backed APIs using Python, Node.js, or Java, with solid knowledge of authentication, caching, and relational data modeling.',
    'backend developer api rest graphql microservices node.js python fastapi flask django sql postgresql mysql mongodb redis docker authentication jwt oauth system design aws ci/cd'
FROM job_roles WHERE role_name = 'Backend Developer';

INSERT IGNORE INTO job_descriptions
    (job_role_id, description, responsibilities, required_skills_json, preferred_skills_json, min_education, min_experience_years, eligibility_criteria, keywords_text)
SELECT id,
    'Architect intelligent NLP, computer vision, and generative AI applications powered by modern transformers, retrieval-augmented generation (RAG), and deep learning models. Deliver reliable AI pipelines with measurable accuracy and safety guardrails.',
    'Develop NLP and LLM-powered workflows using Transformers, Hugging Face, and LangChain; implement semantic search and RAG pipelines; fine-tune deep learning models in PyTorch or TensorFlow; evaluate outputs and deploy API endpoints.',
    '["Python", "NLP", "Deep Learning", "PyTorch", "Transformers", "LLM", "Machine Learning", "REST API"]',
    '["TensorFlow", "Hugging Face", "LangChain", "RAG", "Prompt Engineering", "NLTK", "spaCy", "Computer Vision", "OpenCV", "Docker", "FastAPI", "Scikit-learn", "Generative AI"]',
    'Bachelor''s or Master''s in AI, Computer Science, or Data Science', 2.0,
    'Strong Python skills with practical projects in NLP, deep learning, transformers, or generative AI application engineering.',
    'ai engineer artificial intelligence nlp natural language processing llm rag langchain transformers hugging face generative ai prompt engineering pytorch tensorflow deep learning nltk spacy computer vision opencv embeddings vector database fastapi'
FROM job_roles WHERE role_name = 'AI Engineer';

INSERT IGNORE INTO job_descriptions
    (job_role_id, description, responsibilities, required_skills_json, preferred_skills_json, min_education, min_experience_years, eligibility_criteria, keywords_text)
SELECT id,
    'Design, optimize, and maintain mission-critical relational databases, stored procedures, indexing strategies, and ETL data pipelines. Ensure high integrity, fast query execution, and dependable data availability across analytics and application teams.',
    'Write complex SQL queries, views, triggers, and stored procedures; normalize and model relational schemas; diagnose slow queries and tune indexes; build automated ETL workflows; manage backups, migrations, and access control.',
    '["SQL", "MySQL", "Database Design", "Query Optimization", "ETL", "PostgreSQL", "Data Structures", "Statistics"]',
    '["SQL Server", "Oracle", "Python", "Power BI", "Tableau", "Snowflake", "BigQuery", "Excel", "Linux", "Git", "SQLAlchemy"]',
    'Bachelor''s in Computer Science, Information Systems, or related field', 1.0,
    'Strong command of relational database concepts, normalization, complex joins, window functions, indexing, and ETL pipeline development.',
    'sql developer mysql postgresql oracle sql server stored procedures triggers views indexing query optimization database design normalization schema etl data warehouse snowflake bigquery'
FROM job_roles WHERE role_name = 'SQL Developer';

INSERT IGNORE INTO job_descriptions
    (job_role_id, description, responsibilities, required_skills_json, preferred_skills_json, min_education, min_experience_years, eligibility_criteria, keywords_text)
SELECT id,
    'Own features end-to-end across responsive frontend interfaces, RESTful backend APIs, and cloud-hosted databases. Deliver cohesive web products with clean architecture, strong security practices, and smooth deployment pipelines.',
    'Develop interactive UIs with React or modern JavaScript; implement scalable backend APIs in Node.js or Python; design MySQL/PostgreSQL/MongoDB schemas; configure Docker and CI/CD; collaborate in agile sprints from specification to release.',
    '["JavaScript", "React", "HTML", "CSS", "Python", "REST API", "SQL", "Git"]',
    '["Node.js", "Express.js", "TypeScript", "Flask", "Django", "PostgreSQL", "MySQL", "MongoDB", "Docker", "AWS", "Tailwind CSS", "Bootstrap", "Agile"]',
    'Bachelor''s in Computer Science or equivalent full-stack portfolio', 1.5,
    'Proven ability to deliver complete full-stack web applications spanning modern frontend frameworks, server-side APIs, and relational/NoSQL persistence.',
    'full stack developer react node.js express python flask django html css javascript typescript rest api sql mysql postgresql mongodb docker aws git ci/cd agile end-to-end web application'
FROM job_roles WHERE role_name = 'Full Stack Developer';

INSERT IGNORE INTO job_descriptions
    (job_role_id, description, responsibilities, required_skills_json, preferred_skills_json, min_education, min_experience_years, eligibility_criteria, keywords_text)
SELECT id,
    'Automate software build, test, deployment, and infrastructure provisioning across cloud platforms. Champion reliability, container orchestration, infrastructure-as-code, security automation, and continuous delivery best practices.',
    'Manage AWS/Azure/GCP infrastructure using Terraform; build CI/CD pipelines with GitLab, GitHub Actions, or Jenkins; orchestrate containerized workloads using Docker and Kubernetes; maintain Linux servers, Nginx reverse proxies, and observability dashboards.',
    '["Linux", "Docker", "Kubernetes", "AWS", "CI/CD", "Git", "Terraform", "Bash"]',
    '["Python", "Azure", "GCP", "Jenkins", "GitLab", "Nginx", "SQL", "Cybersecurity", "Microservices", "Apache", "Agile"]',
    'Bachelor''s in CS, IT, Systems Engineering, or Cloud Certification', 2.0,
    'Hands-on experience with Linux administration, containerization (Docker/Kubernetes), CI/CD pipelines, and at least one major cloud provider (AWS, Azure, or GCP).',
    'devops cloud engineer aws azure gcp docker kubernetes terraform ci/cd jenkins gitlab github linux bash scripting nginx apache infrastructure as code monitoring security sre automation'
FROM job_roles WHERE role_name = 'DevOps & Cloud Engineer';
