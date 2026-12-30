"""Sample job roles, detailed job descriptions, and learning resources for seeding the database."""

from __future__ import annotations

SAMPLE_JOBS: list[dict] = [
    {
        "role_name": "Python Developer",
        "category": "Software Engineering",
        "experience_level": "Junior - Mid Level",
        "salary_range": "$70,000 - $115,000",
        "employment_type": "Full-time",
        "location": "Remote / Hybrid",
        "description": (
            "Design, build, and maintain scalable Python applications, RESTful APIs, and backend "
            "automation pipelines. Collaborate with cross-functional teams to deliver clean, "
            "well-tested, production-grade software using modern Python frameworks and relational databases."
        ),
        "responsibilities": (
            "Develop backend services using Flask, Django, or FastAPI; write reusable object-oriented "
            "Python code; design relational schemas and optimize SQL queries; build automated unit and "
            "integration tests; participate in code reviews and CI/CD deployment workflows."
        ),
        "required_skills": [
            "Python",
            "Flask",
            "SQL",
            "REST API",
            "Git",
            "OOP",
            "Data Structures",
            "MySQL",
        ],
        "preferred_skills": [
            "Django",
            "FastAPI",
            "Docker",
            "Pytest",
            "PostgreSQL",
            "Redis",
            "Linux",
            "CI/CD",
            "AWS",
            "SQLAlchemy",
        ],
        "min_education": "Bachelor's in Computer Science, IT, or related field",
        "min_experience_years": 1.0,
        "eligibility_criteria": (
            "Bachelor's degree (or equivalent project experience) in CS/IT/Engineering, strong "
            "proficiency in Python programming, solid grasp of SQL databases and REST APIs."
        ),
        "keywords_text": (
            "python flask django fastapi rest api backend sql mysql postgresql sqlalchemy git docker "
            "pytest oop data structures algorithms automation scripting microservices linux ci/cd"
        ),
    },
    {
        "role_name": "Java Developer",
        "category": "Software Engineering",
        "experience_level": "Junior - Mid Level",
        "salary_range": "$75,000 - $120,000",
        "employment_type": "Full-time",
        "location": "Hybrid / On-site",
        "description": (
            "Build robust enterprise backend systems and microservices in Java using Spring Boot "
            "and Hibernate. Deliver high-availability APIs, integrate relational databases, and "
            "ensure software reliability through automated testing and agile delivery."
        ),
        "responsibilities": (
            "Architect and implement Spring Boot REST services; manage ORM mappings with Hibernate; "
            "write JUnit test suites; tune JVM performance and SQL queries; maintain CI/CD pipelines "
            "with Jenkins, Maven, and Docker."
        ),
        "required_skills": [
            "Java",
            "Spring Boot",
            "SQL",
            "REST API",
            "OOP",
            "Git",
            "Hibernate",
            "Data Structures",
        ],
        "preferred_skills": [
            "Microservices",
            "MySQL",
            "PostgreSQL",
            "JUnit",
            "Docker",
            "Kubernetes",
            "Jenkins",
            "AWS",
            "Kafka",
            "Agile",
        ],
        "min_education": "Bachelor's in Computer Science or Engineering",
        "min_experience_years": 1.0,
        "eligibility_criteria": (
            "Degree in Computer Science or related discipline, hands-on experience with core Java, "
            "Spring Boot framework, relational databases, and object-oriented design patterns."
        ),
        "keywords_text": (
            "java spring boot hibernate jpa microservices rest api sql mysql oracle junit maven "
            "jenkins docker kubernetes oop algorithms enterprise backend jvm agile scrum"
        ),
    },
    {
        "role_name": "Data Analyst",
        "category": "Data & Analytics",
        "experience_level": "Entry - Mid Level",
        "salary_range": "$60,000 - $95,000",
        "employment_type": "Full-time",
        "location": "Remote / Hybrid",
        "description": (
            "Transform raw operational and customer datasets into actionable business insights. "
            "Build automated dashboards, perform exploratory data analysis, track KPIs, and present "
            "data-driven recommendations to product and leadership stakeholders."
        ),
        "responsibilities": (
            "Extract and clean datasets using SQL and Python; build interactive BI dashboards in "
            "Power BI or Tableau; conduct statistical analysis and A/B testing; automate recurring "
            "Excel reports; document metrics and data quality standards."
        ),
        "required_skills": [
            "SQL",
            "Excel",
            "Python",
            "Pandas",
            "Data Visualization",
            "Statistics",
            "Power BI",
            "EDA",
        ],
        "preferred_skills": [
            "Tableau",
            "NumPy",
            "MySQL",
            "PostgreSQL",
            "A/B Testing",
            "ETL",
            "Business Intelligence",
            "Matplotlib",
            "Seaborn",
            "R",
        ],
        "min_education": "Bachelor's in Data Science, Statistics, Economics, CS, or Mathematics",
        "min_experience_years": 0.5,
        "eligibility_criteria": (
            "Strong quantitative foundation, proficiency in SQL querying and spreadsheet modeling, "
            "ability to visualize findings and communicate insights clearly."
        ),
        "keywords_text": (
            "data analyst sql excel python pandas numpy power bi tableau statistics kpi dashboard "
            "eda exploratory data analysis visualization reporting etl bi business intelligence a/b testing"
        ),
    },
    {
        "role_name": "Data Scientist",
        "category": "Data & Analytics",
        "experience_level": "Mid Level",
        "salary_range": "$95,000 - $145,000",
        "employment_type": "Full-time",
        "location": "Remote / Hybrid",
        "description": (
            "Apply statistical modeling, machine learning, and experimentation to solve complex "
            "business problems. Develop predictive models end-to-end from feature engineering and "
            "hypothesis testing to validation and stakeholder communication."
        ),
        "responsibilities": (
            "Perform exploratory data analysis on large datasets; engineer predictive features; "
            "train and evaluate classification, regression, and clustering models; run statistical "
            "experiments; collaborate with engineering to deploy validated models."
        ),
        "required_skills": [
            "Python",
            "Machine Learning",
            "Scikit-learn",
            "Pandas",
            "NumPy",
            "Statistics",
            "SQL",
            "Feature Engineering",
        ],
        "preferred_skills": [
            "Deep Learning",
            "TensorFlow",
            "PyTorch",
            "XGBoost",
            "NLP",
            "Data Visualization",
            "Matplotlib",
            "Seaborn",
            "A/B Testing",
            "Spark",
            "Tableau",
        ],
        "min_education": "Bachelor's or Master's in Data Science, Statistics, CS, or Math",
        "min_experience_years": 2.0,
        "eligibility_criteria": (
            "Degree in a quantitative field, demonstrated portfolio of machine learning and "
            "statistical modeling projects, fluency in Python data stack and SQL."
        ),
        "keywords_text": (
            "data scientist python machine learning scikit-learn pandas numpy scipy statistics "
            "predictive modeling regression classification clustering feature engineering sql xgboost "
            "deep learning nlp visualization hypothesis testing a/b testing"
        ),
    },
    {
        "role_name": "Machine Learning Engineer",
        "category": "AI & Machine Learning",
        "experience_level": "Mid - Senior Level",
        "salary_range": "$110,000 - $165,000",
        "employment_type": "Full-time",
        "location": "Remote / Hybrid",
        "description": (
            "Design, train, optimize, and productionize machine learning systems at scale. Bridge "
            "applied research and software engineering by building reproducible training pipelines, "
            "low-latency inference APIs, and robust model monitoring workflows."
        ),
        "responsibilities": (
            "Build scalable ML pipelines using Scikit-learn, PyTorch, or TensorFlow; perform model "
            "evaluation, hyperparameter tuning, and feature engineering; deploy models via FastAPI/Flask "
            "and Docker containers; monitor drift and optimize inference latency."
        ),
        "required_skills": [
            "Python",
            "Machine Learning",
            "Scikit-learn",
            "Deep Learning",
            "TensorFlow",
            "Feature Engineering",
            "Model Deployment",
            "Docker",
            "Git",
        ],
        "preferred_skills": [
            "PyTorch",
            "XGBoost",
            "NLP",
            "MLflow",
            "FastAPI",
            "Flask",
            "Kubernetes",
            "AWS",
            "SQL",
            "NumPy",
            "Pandas",
            "CI/CD",
        ],
        "min_education": "Bachelor's or Master's in Computer Science, AI, or Machine Learning",
        "min_experience_years": 2.0,
        "eligibility_criteria": (
            "Solid engineering fundamentals in Python, hands-on experience training and deploying "
            "end-to-end ML models into production APIs or containerized services."
        ),
        "keywords_text": (
            "machine learning engineer python scikit-learn tensorflow pytorch keras xgboost deep learning "
            "mlops mlflow model deployment docker kubernetes fastapi flask feature engineering neural networks "
            "training pipeline inference monitoring aws ci/cd"
        ),
    },
    {
        "role_name": "Web Developer",
        "category": "Web Development",
        "experience_level": "Entry - Mid Level",
        "salary_range": "$60,000 - $100,000",
        "employment_type": "Full-time",
        "location": "Remote / Hybrid",
        "description": (
            "Create responsive, accessible, and fast web applications from landing pages to dynamic "
            "database-backed portals. Work across HTML, CSS, JavaScript, and server-side frameworks "
            "to deliver clean, user-friendly digital experiences."
        ),
        "responsibilities": (
            "Build responsive layouts with HTML5, CSS3, Bootstrap, and JavaScript; integrate frontend "
            "components with REST APIs; optimize page speed and cross-browser compatibility; maintain "
            "backend routes and relational database content."
        ),
        "required_skills": [
            "HTML",
            "CSS",
            "JavaScript",
            "Bootstrap",
            "Responsive Design",
            "Git",
            "REST API",
            "SQL",
        ],
        "preferred_skills": [
            "React",
            "Node.js",
            "Python",
            "Flask",
            "PHP",
            "MySQL",
            "Tailwind CSS",
            "jQuery",
            "MongoDB",
            "Linux",
        ],
        "min_education": "Bachelor's in CS/IT or equivalent web development portfolio",
        "min_experience_years": 0.5,
        "eligibility_criteria": (
            "Demonstrated ability to build responsive websites with HTML, CSS, and JavaScript, "
            "plus basic familiarity with API integration and databases."
        ),
        "keywords_text": (
            "web developer html html5 css css3 javascript bootstrap tailwind responsive design "
            "frontend backend rest api git github flask php node.js react mysql web application ui"
        ),
    },
    {
        "role_name": "Frontend Developer",
        "category": "Web Development",
        "experience_level": "Junior - Mid Level",
        "salary_range": "$70,000 - $115,000",
        "employment_type": "Full-time",
        "location": "Remote / Hybrid",
        "description": (
            "Craft polished, interactive single-page applications and reusable UI component libraries "
            "using modern JavaScript, TypeScript, and React. Partner closely with UX designers to "
            "translate wireframes into accessible, pixel-accurate interfaces."
        ),
        "responsibilities": (
            "Develop modular UI components in React and TypeScript; manage client-side state with "
            "Redux or Context API; consume REST/GraphQL APIs; write component tests with Jest or "
            "Cypress; optimize Core Web Vitals and accessibility."
        ),
        "required_skills": [
            "HTML",
            "CSS",
            "JavaScript",
            "React",
            "TypeScript",
            "Responsive Design",
            "Git",
            "REST API",
        ],
        "preferred_skills": [
            "Next.js",
            "Vue.js",
            "Tailwind CSS",
            "Redux",
            "Sass",
            "Bootstrap",
            "Jest",
            "Cypress",
            "Webpack",
            "GraphQL",
            "Vite",
        ],
        "min_education": "Bachelor's in CS, Design Engineering, or equivalent portfolio",
        "min_experience_years": 1.0,
        "eligibility_criteria": (
            "Strong command of modern ES6+ JavaScript, semantic HTML/CSS, and component-driven "
            "frameworks such as React, Angular, or Vue.js."
        ),
        "keywords_text": (
            "frontend developer react typescript javascript es6 html css tailwind bootstrap redux next.js "
            "vue.js angular responsive ui ux accessibility jest cypress webpack vite graphql spa"
        ),
    },
    {
        "role_name": "Backend Developer",
        "category": "Software Engineering",
        "experience_level": "Mid Level",
        "salary_range": "$85,000 - $135,000",
        "employment_type": "Full-time",
        "location": "Remote / Hybrid",
        "description": (
            "Design high-throughput server-side architectures, secure authentication flows, and "
            "scalable data layers powering modern web and mobile applications. Ensure reliability, "
            "security, observability, and clean API contracts."
        ),
        "responsibilities": (
            "Build REST and GraphQL APIs; model relational and NoSQL databases; implement OAuth/JWT "
            "authentication and authorization; tune SQL queries and Redis caching; containerize and "
            "deploy backend services with Docker and CI/CD."
        ),
        "required_skills": [
            "Python",
            "REST API",
            "SQL",
            "Database Design",
            "Git",
            "Docker",
            "JWT",
            "System Design",
        ],
        "preferred_skills": [
            "Node.js",
            "FastAPI",
            "Flask",
            "Django",
            "PostgreSQL",
            "MySQL",
            "Redis",
            "MongoDB",
            "Microservices",
            "GraphQL",
            "AWS",
            "Linux",
            "CI/CD",
        ],
        "min_education": "Bachelor's in Computer Science or Software Engineering",
        "min_experience_years": 1.5,
        "eligibility_criteria": (
            "Experience building secure, database-backed APIs using Python, Node.js, or Java, "
            "with solid knowledge of authentication, caching, and relational data modeling."
        ),
        "keywords_text": (
            "backend developer api rest graphql microservices node.js python fastapi flask django "
            "sql postgresql mysql mongodb redis docker authentication jwt oauth system design aws ci/cd"
        ),
    },
    {
        "role_name": "AI Engineer",
        "category": "AI & Machine Learning",
        "experience_level": "Mid - Senior Level",
        "salary_range": "$115,000 - $175,000",
        "employment_type": "Full-time",
        "location": "Remote / Hybrid",
        "description": (
            "Architect intelligent NLP, computer vision, and generative AI applications powered by "
            "modern transformers, retrieval-augmented generation (RAG), and deep learning models. "
            "Deliver reliable AI pipelines with measurable accuracy and safety guardrails."
        ),
        "responsibilities": (
            "Develop NLP and LLM-powered workflows using Transformers, Hugging Face, and LangChain; "
            "implement semantic search and RAG pipelines; fine-tune deep learning models in PyTorch "
            "or TensorFlow; evaluate outputs and deploy API endpoints."
        ),
        "required_skills": [
            "Python",
            "NLP",
            "Deep Learning",
            "PyTorch",
            "Transformers",
            "LLM",
            "Machine Learning",
            "REST API",
        ],
        "preferred_skills": [
            "TensorFlow",
            "Hugging Face",
            "LangChain",
            "RAG",
            "Prompt Engineering",
            "NLTK",
            "spaCy",
            "Computer Vision",
            "OpenCV",
            "Docker",
            "FastAPI",
            "Scikit-learn",
            "Generative AI",
        ],
        "min_education": "Bachelor's or Master's in AI, Computer Science, or Data Science",
        "min_experience_years": 2.0,
        "eligibility_criteria": (
            "Strong Python skills with practical projects in NLP, deep learning, transformers, "
            "or generative AI application engineering."
        ),
        "keywords_text": (
            "ai engineer artificial intelligence nlp natural language processing llm rag langchain "
            "transformers hugging face generative ai prompt engineering pytorch tensorflow deep learning "
            "nltk spacy computer vision opencv embeddings vector database fastapi"
        ),
    },
    {
        "role_name": "SQL Developer",
        "category": "Data & Analytics",
        "experience_level": "Junior - Mid Level",
        "salary_range": "$65,000 - $105,000",
        "employment_type": "Full-time",
        "location": "Hybrid / On-site",
        "description": (
            "Design, optimize, and maintain mission-critical relational databases, stored procedures, "
            "indexing strategies, and ETL data pipelines. Ensure high integrity, fast query execution, "
            "and dependable data availability across analytics and application teams."
        ),
        "responsibilities": (
            "Write complex SQL queries, views, triggers, and stored procedures; normalize and model "
            "relational schemas; diagnose slow queries and tune indexes; build automated ETL workflows; "
            "manage backups, migrations, and access control."
        ),
        "required_skills": [
            "SQL",
            "MySQL",
            "Database Design",
            "Query Optimization",
            "ETL",
            "PostgreSQL",
            "Data Structures",
            "Statistics",
        ],
        "preferred_skills": [
            "SQL Server",
            "Oracle",
            "Python",
            "Power BI",
            "Tableau",
            "Snowflake",
            "BigQuery",
            "Excel",
            "Linux",
            "Git",
            "SQLAlchemy",
        ],
        "min_education": "Bachelor's in Computer Science, Information Systems, or related field",
        "min_experience_years": 1.0,
        "eligibility_criteria": (
            "Strong command of relational database concepts, normalization, complex joins, "
            "window functions, indexing, and ETL pipeline development."
        ),
        "keywords_text": (
            "sql developer mysql postgresql oracle sql server stored procedures triggers views indexing "
            "query optimization database design normalization schema etl data warehouse snowflake bigquery"
        ),
    },
    {
        "role_name": "Full Stack Developer",
        "category": "Web Development",
        "experience_level": "Mid Level",
        "salary_range": "$85,000 - $140,000",
        "employment_type": "Full-time",
        "location": "Remote / Hybrid",
        "description": (
            "Own features end-to-end across responsive frontend interfaces, RESTful backend APIs, "
            "and cloud-hosted databases. Deliver cohesive web products with clean architecture, "
            "strong security practices, and smooth deployment pipelines."
        ),
        "responsibilities": (
            "Develop interactive UIs with React or modern JavaScript; implement scalable backend APIs "
            "in Node.js or Python; design MySQL/PostgreSQL/MongoDB schemas; configure Docker and CI/CD; "
            "collaborate in agile sprints from specification to release."
        ),
        "required_skills": [
            "JavaScript",
            "React",
            "HTML",
            "CSS",
            "Python",
            "REST API",
            "SQL",
            "Git",
        ],
        "preferred_skills": [
            "Node.js",
            "Express.js",
            "TypeScript",
            "Flask",
            "Django",
            "PostgreSQL",
            "MySQL",
            "MongoDB",
            "Docker",
            "AWS",
            "Tailwind CSS",
            "Bootstrap",
            "Agile",
        ],
        "min_education": "Bachelor's in Computer Science or equivalent full-stack portfolio",
        "min_experience_years": 1.5,
        "eligibility_criteria": (
            "Proven ability to deliver complete full-stack web applications spanning modern frontend "
            "frameworks, server-side APIs, and relational/NoSQL persistence."
        ),
        "keywords_text": (
            "full stack developer react node.js express python flask django html css javascript typescript "
            "rest api sql mysql postgresql mongodb docker aws git ci/cd agile end-to-end web application"
        ),
    },
    {
        "role_name": "DevOps & Cloud Engineer",
        "category": "Cloud & Infrastructure",
        "experience_level": "Mid - Senior Level",
        "salary_range": "$100,000 - $155,000",
        "employment_type": "Full-time",
        "location": "Remote / Hybrid",
        "description": (
            "Automate software build, test, deployment, and infrastructure provisioning across cloud "
            "platforms. Champion reliability, container orchestration, infrastructure-as-code, security "
            "automation, and continuous delivery best practices."
        ),
        "responsibilities": (
            "Manage AWS/Azure/GCP infrastructure using Terraform; build CI/CD pipelines with GitLab, "
            "GitHub Actions, or Jenkins; orchestrate containerized workloads using Docker and Kubernetes; "
            "maintain Linux servers, Nginx reverse proxies, and observability dashboards."
        ),
        "required_skills": [
            "Linux",
            "Docker",
            "Kubernetes",
            "AWS",
            "CI/CD",
            "Git",
            "Terraform",
            "Bash",
        ],
        "preferred_skills": [
            "Python",
            "Azure",
            "GCP",
            "Jenkins",
            "GitLab",
            "Nginx",
            "SQL",
            "Cybersecurity",
            "Microservices",
            "Apache",
            "Agile",
        ],
        "min_education": "Bachelor's in CS, IT, Systems Engineering, or Cloud Certification",
        "min_experience_years": 2.0,
        "eligibility_criteria": (
            "Hands-on experience with Linux administration, containerization (Docker/Kubernetes), "
            "CI/CD pipelines, and at least one major cloud provider (AWS, Azure, or GCP)."
        ),
        "keywords_text": (
            "devops cloud engineer aws azure gcp docker kubernetes terraform ci/cd jenkins gitlab github "
            "linux bash scripting nginx apache infrastructure as code monitoring security sre automation"
        ),
    },
]


LEARNING_RESOURCES: dict[str, str] = {
    "Python": "Build a CLI tool and a REST API project using Python official docs and Real Python tutorials.",
    "Flask": "Create a CRUD web app with Flask blueprints, Jinja templates, and SQLAlchemy.",
    "Django": "Follow the Django official polls tutorial and extend it with Django REST Framework.",
    "FastAPI": "Build an async REST API with Pydantic validation and auto-generated OpenAPI docs.",
    "Java": "Practice core OOP, Collections, Streams, and concurrency through small backend services.",
    "Spring Boot": "Develop a layered REST microservice with Spring Web, Spring Data JPA, and unit tests.",
    "Hibernate": "Model one-to-many and many-to-many JPA entity relationships and inspect generated SQL.",
    "SQL": "Master joins, CTEs, window functions, and indexing on real datasets (SQLZoo / Mode SQL).",
    "MySQL": "Design normalized schemas, write stored procedures, and profile queries using EXPLAIN.",
    "PostgreSQL": "Explore JSONB columns, CTEs, partial indexes, and full-text search in PostgreSQL.",
    "Database Design": "Practice ER modeling, 3NF normalization, and foreign key constraint design.",
    "Query Optimization": "Analyze execution plans, eliminate N+1 queries, and design composite indexes.",
    "ETL": "Build a repeatable Extract-Transform-Load script ingesting CSV/API data into a relational DB.",
    "Excel": "Strengthen pivot tables, XLOOKUP, Power Query, and dynamic dashboard reporting.",
    "Power BI": "Import clean tables, write core DAX measures, and design an executive KPI report.",
    "Tableau": "Create interactive dashboards with calculated fields, filters, and storytelling layouts.",
    "Data Visualization": "Focus on choosing the right chart type, visual hierarchy, and clear annotations.",
    "Statistics": "Review probability, hypothesis testing, confidence intervals, p-values, and regression.",
    "EDA": "Practice systematic missing-value audits, outlier detection, and bivariate profiling.",
    "A/B Testing": "Study sample sizing, statistical power, lift calculation, and experimentation pitfalls.",
    "Pandas": "Practice groupby aggregations, merges, pivot tables, and time-series resampling.",
    "NumPy": "Learn vectorized array operations, broadcasting, and linear algebra utilities.",
    "Scikit-learn": "Build end-to-end Pipeline workflows with preprocessing, cross-validation, and metrics.",
    "Machine Learning": "Implement supervised & unsupervised projects comparing baselines and tuning hyperparameters.",
    "Feature Engineering": "Practice encoding, scaling, interaction terms, text TF-IDF features, and leakage checks.",
    "Deep Learning": "Train MLP, CNN, and sequence models while monitoring overfitting and regularization.",
    "TensorFlow": "Build and evaluate neural networks using Keras functional API and TensorBoard.",
    "PyTorch": "Write custom Dataset/DataLoader pipelines, training loops, and model checkpointing.",
    "XGBoost": "Compare gradient boosted trees with logistic/linear baselines using cross-validation.",
    "NLP": "Build text classification, NER, and semantic similarity pipelines with NLTK/spaCy and TF-IDF.",
    "Transformers": "Fine-tune a pretrained BERT/DistilBERT model using Hugging Face Transformers.",
    "LLM": "Build prompt evaluation harnesses and structured output extraction with open-source models.",
    "RAG": "Combine document chunking, embeddings, vector retrieval, and grounded citation synthesis.",
    "LangChain": "Orchestrate modular prompt, retriever, and evaluation chains carefully with test fixtures.",
    "Model Deployment": "Wrap a trained model in FastAPI/Flask with input validation and Docker packaging.",
    "MLflow": "Track experiment parameters, metrics, artifacts, and model versions locally.",
    "HTML": "Focus on semantic HTML5 landmarks, forms, and ARIA accessibility attributes.",
    "CSS": "Master Flexbox, CSS Grid, custom properties, and mobile-first responsive layouts.",
    "Bootstrap": "Build responsive dashboards using Bootstrap 5 grid, utilities, modals, and nav components.",
    "Tailwind CSS": "Practice utility-first responsive design and consistent component spacing tokens.",
    "Responsive Design": "Test breakpoints across mobile, tablet, and desktop viewports with fluid grids.",
    "JavaScript": "Deepen ES6+ modules, async/await, DOM manipulation, fetch API, and error handling.",
    "TypeScript": "Add strict interfaces, generics, and discriminated unions to a JavaScript frontend app.",
    "React": "Build reusable components with hooks (useState, useEffect, useMemo) and API state handling.",
    "Next.js": "Explore App Router, server/client component boundaries, and optimized data fetching.",
    "Vue.js": "Learn Composition API, reactive refs, props/emits, and Vue Router basics.",
    "Node.js": "Build an Express REST API with middleware, validation, and structured logging.",
    "REST API": "Apply clean resource naming, HTTP status codes, pagination, validation, and versioning.",
    "GraphQL": "Model typed schemas, queries, mutations, and avoid N+1 resolver bottlenecks.",
    "Microservices": "Practice service boundaries, async messaging, health checks, and contract testing.",
    "JWT": "Implement stateless token auth with expiry, refresh flow, and strict signature verification.",
    "Docker": "Write multi-stage Dockerfiles and orchestrate app + DB stacks with Docker Compose.",
    "Kubernetes": "Learn Pods, Deployments, Services, ConfigMaps, and liveness/readiness probes locally.",
    "AWS": "Practice IAM least privilege, S3 storage, EC2/ECS deployment, and managed RDS databases.",
    "Azure": "Explore Azure App Service, Blob Storage, SQL Database, and CI/CD pipelines.",
    "GCP": "Explore Cloud Run, Cloud Storage, BigQuery, and IAM service accounts.",
    "CI/CD": "Automate linting, pytest/unit tests, and build checks using GitHub Actions workflows.",
    "Terraform": "Provision repeatable cloud networks and compute resources with declarative IaC.",
    "Linux": "Gain fluency in shell navigation, permissions, systemd services, logs, and SSH.",
    "Bash": "Write safe shell automation scripts with strict error handling and parameterized inputs.",
    "Git": "Master branching, interactive rebasing, pull request workflows, and conflict resolution.",
    "Pytest": "Write parameterized unit tests, fixtures, and Flask test_client integration tests.",
    "JUnit": "Write clean Arrange-Act-Assert unit tests with Mockito mocks for service layers.",
    "Jest": "Test React components and async helper logic with React Testing Library.",
    "OOP": "Apply encapsulation, inheritance, composition, and SOLID design principles in real code.",
    "Data Structures": "Practice arrays, hash maps, trees, graphs, heaps, and Big-O complexity analysis.",
    "System Design": "Study load balancing, caching, rate limiting, sharding, and asynchronous queues.",
    "Redis": "Use Redis for read-through caching, session stores, and lightweight rate limiting.",
    "MongoDB": "Model document schemas, indexes, and aggregation pipelines for semi-structured data.",
}
