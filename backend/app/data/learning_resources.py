"""Curated learning resources for the canonical skill taxonomy.

Every entry points to a real, publicly reachable resource from the project
owner, official documentation, or a reputable free learning provider. The
project deliberately does **not** claim that completing a resource grants a
certificate, and does not invent course completion data.

Fields
------
description    What the skill is.
why_it_matters Short, role-independent explanation of why it is useful.
resources      Curated links; each has level, kind, provider, free/official flags.
projects       Practical, self-directed project ideas (no certificate claims).

Prerequisites are not duplicated here: they are read from the curated skill
dependency graph at request time so this file stays focused on learning
material. Supported skills are exactly the keys of ``LEARNING_RESOURCES``.
"""

import re
from typing import Any, Dict, List, Optional

from app.data import DATA_SOURCE_CURATED
from app.data.skill_prerequisites import get_prerequisite_edges

LEARNING_SOURCE = DATA_SOURCE_CURATED


def _r(
    title: str,
    url: str,
    provider: str,
    level: str,
    kind: str,
    *,
    official: bool = False,
    free: bool = True,
) -> Dict[str, Any]:
    return {
        "title": title,
        "url": url,
        "provider": provider,
        "level": level,
        "kind": kind,
        "official": official,
        "free": free,
    }


LEARNING_RESOURCES: Dict[str, Dict[str, Any]] = {
    "Python": {
        "description": "A general-purpose programming language widely used for backend services, automation, data work and machine learning.",
        "why_it_matters": "Python is the shared language across the project's backend, data-analysis and ML paths, so it is a high-leverage first skill.",
        "resources": [
            _r("The Python Tutorial", "https://docs.python.org/3/tutorial/", "Python Software Foundation", "beginner", "official_docs", official=True),
            _r("Python Standard Library", "https://docs.python.org/3/library/", "Python Software Foundation", "intermediate", "official_docs", official=True),
            _r("Automate the Boring Stuff with Python", "https://automatetheboringstuff.com/", "Al Sweigart", "beginner", "book"),
        ],
        "projects": [
            "Build a command-line expense tracker that stores data in CSV/JSON and reports monthly totals.",
            "Write a small script that reads a public dataset, cleans it, and writes a summary report.",
        ],
    },
    "JavaScript": {
        "description": "The browser's programming language, also used on servers through Node.js.",
        "why_it_matters": "JavaScript is required for interactive interfaces and is the foundation of the React and Node.js paths.",
        "resources": [
            _r("JavaScript Guide", "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide", "MDN Web Docs", "beginner", "official_docs", official=True),
            _r("The Modern JavaScript Tutorial", "https://javascript.info/", "javascript.info", "beginner", "tutorial"),
        ],
        "projects": [
            "Build an interactive quiz with keyboard support, score tracking and no frameworks first.",
            "Create a small dashboard that fetches a public API and handles loading, empty and error states.",
        ],
    },
    "TypeScript": {
        "description": "A typed superset of JavaScript that catches many errors before runtime.",
        "why_it_matters": "TypeScript makes larger frontend and Node.js codebases safer to change and easier to review.",
        "resources": [
            _r("TypeScript Handbook", "https://www.typescriptlang.org/docs/handbook/intro.html", "Microsoft", "beginner", "official_docs", official=True),
            _r("TypeScript Playground", "https://www.typescriptlang.org/play", "Microsoft", "beginner", "practice", official=True),
        ],
        "projects": [
            "Convert a small JavaScript utility library to TypeScript with strict mode enabled.",
            "Build a typed task manager and define discriminated unions for task states.",
        ],
    },
    "SQL": {
        "description": "The language for querying and modifying relational data.",
        "why_it_matters": "Almost every product stores data; SQL is essential for analytics, backend work and data engineering.",
        "resources": [
            _r("SQLBolt interactive lessons", "https://sqlbolt.com/", "SQLBolt", "beginner", "practice"),
            _r("PostgreSQL SQL tutorial", "https://www.postgresql.org/docs/current/tutorial-sql.html", "PostgreSQL Global Development Group", "beginner", "official_docs", official=True),
        ],
        "projects": [
            "Design a normalized schema for a small learning platform and write five analytical queries.",
            "Load a public CSV into SQLite and answer questions with GROUP BY, joins and window functions.",
        ],
    },
    "HTML": {
        "description": "The semantic structure of web pages.",
        "why_it_matters": "Accessible, semantic HTML is the base every frontend framework renders into.",
        "resources": [
            _r("Structuring content with HTML", "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Structuring_content", "MDN Web Docs", "beginner", "official_docs", official=True),
            _r("HTML reference", "https://developer.mozilla.org/en-US/docs/Web/HTML/Reference", "MDN Web Docs", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Build a semantic personal portfolio page using headings, landmarks and a labelled form.",
            "Audit a page with a screen reader and fix its heading and form-label structure.",
        ],
    },
    "CSS": {
        "description": "The language that controls layout, typography and visual presentation on the web.",
        "why_it_matters": "CSS turns semantic markup into usable, responsive interfaces; layout skills are needed in every frontend role.",
        "resources": [
            _r("Learn CSS", "https://web.dev/learn/css", "web.dev", "beginner", "course", official=True),
            _r("CSS reference", "https://developer.mozilla.org/en-US/docs/Web/CSS/Reference", "MDN Web Docs", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Rebuild a landing page with Flexbox and Grid, then test it at 360px, 768px and 1440px widths.",
            "Create a responsive card gallery with visible focus styles and reduced-motion support.",
        ],
    },
    "React": {
        "description": "A component-based JavaScript library for building user interfaces.",
        "why_it_matters": "React is the project's frontend stack and a common requirement for frontend and full-stack roles.",
        "resources": [
            _r("Learn React", "https://react.dev/learn", "React team", "beginner", "official_docs", official=True),
            _r("Thinking in React", "https://react.dev/learn/thinking-in-react", "React team", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Build a task board with filtering, empty states and persisted state.",
            "Build a search UI over a public API with debouncing, loading and error states.",
        ],
    },
    "Node.js": {
        "description": "A JavaScript runtime for building servers, command-line tools and network applications.",
        "why_it_matters": "Node.js lets a JavaScript learner move into backend and full-stack work without switching languages.",
        "resources": [
            _r("Node.js Learn", "https://nodejs.org/en/learn", "OpenJS Foundation", "beginner", "official_docs", official=True),
            _r("Express routing guide", "https://expressjs.com/en/guide/routing.html", "Express", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Build a REST API with validation, structured errors and request logging that never logs personal data.",
            "Write a CLI that reads a directory, extracts metadata and writes a JSON report.",
        ],
    },
    "REST APIs": {
        "description": "HTTP-based interfaces for exchanging resources between clients and servers.",
        "why_it_matters": "REST APIs connect the frontend, backend and external data sources that make a product work.",
        "resources": [
            _r("HTTP overview", "https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview", "MDN Web Docs", "beginner", "official_docs", official=True),
            _r("REST API tutorial", "https://restfulapi.net/", "restfulapi.net", "beginner", "tutorial"),
        ],
        "projects": [
            "Build a CRUD API with pagination, input validation and consistent error responses.",
            "Write an API client that handles timeouts, 401s, 429s and malformed responses.",
        ],
    },
    "Git": {
        "description": "A distributed version-control system for tracking changes and collaborating on code.",
        "why_it_matters": "Git is the baseline collaboration tool in every software team and required for a credible project history.",
        "resources": [
            _r("Pro Git book", "https://git-scm.com/book/en/v2", "Scott Chacon and Ben Straub", "beginner", "book", official=True),
            _r("Git basics", "https://docs.github.com/en/get-started/git-basics", "GitHub", "beginner", "official_docs", official=True),
        ],
        "projects": [
            "Practise a feature-branch workflow: branch, commit in small steps, open a pull request and review the diff.",
            "Create a merge conflict in a scratch repository and resolve it deliberately.",
        ],
    },
    "Linux": {
        "description": "A family of open-source operating systems that power most servers and cloud infrastructure.",
        "why_it_matters": "Backend, DevOps and security work all assume comfort with a Linux shell, files and processes.",
        "resources": [
            _r("Linux Journey", "https://linuxjourney.com/", "Linux Journey", "beginner", "course"),
            _r("The Linux command line for beginners", "https://ubuntu.com/tutorials/command-line-for-beginners", "Canonical", "beginner", "tutorial", official=True),
        ],
        "projects": [
            "Set up a disposable Linux VM or container, create users, set permissions and inspect process/resource usage.",
            "Write a troubleshooting checklist for disk, memory, network and service failures.",
        ],
    },
    "Shell / Bash": {
        "description": "Command-line scripting for automating files, processes and deployments.",
        "why_it_matters": "Shell scripts are the glue of local development, CI jobs and production operations.",
        "resources": [
            _r("Bash Reference Manual", "https://www.gnu.org/software/bash/manual/bash.html", "GNU Project", "intermediate", "official_docs", official=True),
            _r("Bash Guide for Beginners", "https://tldp.org/LDP/Bash-Beginners-Guide/html/", "The Linux Documentation Project", "beginner", "book"),
        ],
        "projects": [
            "Write a backup script with argument validation, safe quoting, logging and a dry-run mode.",
            "Write a log summarizer that counts error classes without printing sensitive lines.",
        ],
    },
    "Docker": {
        "description": "Containerisation technology that packages an application with its runtime dependencies.",
        "why_it_matters": "Docker makes local, CI and production environments reproducible and is standard in backend/DevOps roles.",
        "resources": [
            _r("Docker get started", "https://docs.docker.com/get-started/", "Docker", "beginner", "official_docs", official=True),
            _r("Docker Curriculum", "https://docker-curriculum.com/", "docker-curriculum.com", "beginner", "tutorial"),
        ],
        "projects": [
            "Containerise a small API with a multi-stage build, non-root user and health check.",
            "Use Docker Compose to run an API and PostgreSQL together, then verify data survives a container restart.",
        ],
    },
    "Kubernetes": {
        "description": "An orchestration platform for deploying and scaling containerised workloads.",
        "why_it_matters": "Kubernetes appears in production and cloud roles; understanding its objects prevents cargo-cult deployment changes.",
        "resources": [
            _r("Kubernetes tutorials", "https://kubernetes.io/docs/tutorials/", "Kubernetes project", "beginner", "official_docs", official=True),
            _r("Kubernetes basics", "https://kubernetes.io/docs/tutorials/kubernetes-basics/", "Kubernetes project", "beginner", "tutorial", official=True),
        ],
        "projects": [
            "Deploy a container with a Deployment and Service on a local cluster, then scale it and inspect events.",
            "Add a ConfigMap and resource requests/limits, then explain what happens when the limit is too low.",
        ],
    },
    "CI/CD": {
        "description": "Automated build, test and release pipelines that keep changes shippable.",
        "why_it_matters": "CI/CD turns a working local project into a reliable delivery process and catches regressions early.",
        "resources": [
            _r("GitHub Actions quickstart", "https://docs.github.com/en/actions/get-started/quickstart", "GitHub", "beginner", "official_docs", official=True),
            _r("Workflow syntax reference", "https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax", "GitHub", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Add a CI workflow that installs dependencies, runs tests, lint and a production build on every push.",
            "Add dependency and secret scanning, then document what each check protects against.",
        ],
    },
    "AWS": {
        "description": "Amazon Web Services, a broad cloud platform for compute, storage, databases and networking.",
        "why_it_matters": "Cloud fundamentals are expected in backend and DevOps roles; AWS is one common provider to learn concretely.",
        "resources": [
            _r("AWS overview", "https://docs.aws.amazon.com/whitepapers/latest/aws-overview/introduction.html", "Amazon Web Services", "beginner", "official_docs", official=True),
            _r("AWS getting started", "https://aws.amazon.com/getting-started/", "Amazon Web Services", "beginner", "tutorial", official=True),
        ],
        "projects": [
            "Host a static site on S3 and CloudFront, then write down the IAM permissions you actually needed.",
            "Draw the request path for a small API deployed on a compute service, including DNS, TLS, logs and secrets.",
        ],
    },
    "Data Structures & Algorithms": {
        "description": "Core ways to organise data and reason about the cost of operations.",
        "why_it_matters": "DSA improves code quality and is still a common interview and problem-solving baseline.",
        "resources": [
            _r("MIT 6.006 Introduction to Algorithms", "https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/", "MIT OpenCourseWare", "intermediate", "course"),
            _r("OpenDSA data structures", "https://opendsa-server.cs.vt.edu/ODSA/Books/Everything/html/", "OpenDSA", "beginner", "book"),
        ],
        "projects": [
            "Implement a hash map and a dynamic array from scratch, then measure their behaviour.",
            "Implement breadth-first search and compare it with depth-first search on a real graph.",
        ],
    },
    "Object-Oriented Programming": {
        "description": "Designing software around objects, responsibilities and explicit interfaces.",
        "why_it_matters": "OOP helps structure larger backends and is still used heavily in Java, C#, Python and TypeScript codebases.",
        "resources": [
            _r("Real Python OOP", "https://realpython.com/python3-object-oriented-programming/", "Real Python", "beginner", "tutorial"),
            _r("MDN object-oriented programming", "https://developer.mozilla.org/en-US/docs/Learn_web_development/Extensions/Advanced_JavaScript_objects/Object-oriented_programming", "MDN Web Docs", "beginner", "official_docs", official=True),
        ],
        "projects": [
            "Refactor a procedural script into small classes with clear responsibilities and tests.",
            "Model a library lending system and justify where inheritance is worse than composition.",
        ],
    },
    "Unit Testing": {
        "description": "Automated tests that verify small units of behaviour quickly and repeatably.",
        "why_it_matters": "Tests are the safety net that makes refactoring and deployment safe; they are expected in professional codebases.",
        "resources": [
            _r("pytest getting started", "https://docs.pytest.org/en/stable/getting-started.html", "pytest project", "beginner", "official_docs", official=True),
            _r("unittest documentation", "https://docs.python.org/3/library/unittest.html", "Python Software Foundation", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Write tests for an API's happy path, validation errors and authorization boundaries.",
            "Introduce a deliberate bug and confirm your test suite catches it.",
        ],
    },
    "Pandas": {
        "description": "A Python library for tabular data manipulation and analysis.",
        "why_it_matters": "Pandas is the standard tool for cleaning and exploring structured data before modelling or visualising it.",
        "resources": [
            _r("10 minutes to pandas", "https://pandas.pydata.org/docs/user_guide/10min.html", "pandas project", "beginner", "official_docs", official=True),
            _r("pandas user guide", "https://pandas.pydata.org/docs/user_guide/", "pandas project", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Clean a messy public CSV: handle missing values, types, duplicates and outliers, and document each decision.",
            "Produce a monthly sales analysis with groupby, joins and a short written insight summary.",
        ],
    },
    "NumPy": {
        "description": "The foundational Python library for numerical arrays and vectorised computation.",
        "why_it_matters": "NumPy underpins pandas, scikit-learn and deep-learning frameworks, so array thinking pays off across data roles.",
        "resources": [
            _r("NumPy absolute beginners", "https://numpy.org/doc/stable/user/absolute_beginners.html", "NumPy project", "beginner", "official_docs", official=True),
            _r("NumPy learn", "https://numpy.org/learn/", "NumPy project", "beginner", "tutorial", official=True),
        ],
        "projects": [
            "Implement mean, variance and standardisation with NumPy, then compare against library functions.",
            "Load an image as an array, apply a simple filter and explain the shape and dtype changes.",
        ],
    },
    "Statistics": {
        "description": "Reasoning about variation, uncertainty, sampling and evidence.",
        "why_it_matters": "Statistics prevents misleading conclusions from data and is essential for analytics, ML and experiment design.",
        "resources": [
            _r("Introductory Statistics 2e", "https://openstax.org/details/books/introductory-statistics-2e", "OpenStax", "beginner", "book"),
            _r("Khan Academy statistics", "https://www.khanacademy.org/math/statistics-probability", "Khan Academy", "beginner", "course"),
        ],
        "projects": [
            "Analyse a public survey dataset and report confidence intervals with clearly stated assumptions.",
            "Design an A/B test for a product change, including a metric, sample-size reasoning and decision rule.",
        ],
    },
    "Data Visualization": {
        "description": "Choosing and building charts that communicate data accurately.",
        "why_it_matters": "A correct analysis is not useful if stakeholders cannot read it; visualisation is a core analytics skill.",
        "resources": [
            _r("Matplotlib tutorials", "https://matplotlib.org/stable/tutorials/index.html", "Matplotlib project", "beginner", "official_docs", official=True),
            _r("Plotly Python documentation", "https://plotly.com/python/", "Plotly", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Turn one dataset into three charts and explain which chart answers each question best.",
            "Redesign a misleading chart from a public source and document the changes.",
        ],
    },
    "Scikit-learn": {
        "description": "A Python library of classical machine-learning models and evaluation utilities.",
        "why_it_matters": "It is a practical, well-documented baseline for classification, regression and clustering before reaching for deep learning.",
        "resources": [
            _r("scikit-learn getting started", "https://scikit-learn.org/stable/getting_started.html", "scikit-learn project", "beginner", "official_docs", official=True),
            _r("scikit-learn user guide", "https://scikit-learn.org/stable/user_guide.html", "scikit-learn project", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Train and compare two classifiers on a public tabular dataset using a proper train/test split.",
            "Run cross-validation, inspect a confusion matrix and write an error analysis.",
        ],
    },
    "Machine Learning": {
        "description": "Building systems that learn patterns from data to make predictions or decisions.",
        "why_it_matters": "ML is useful only when the problem, data and evaluation are sound; fundamentals matter more than tool names.",
        "resources": [
            _r("Google Machine Learning Crash Course", "https://developers.google.com/machine-learning/crash-course", "Google", "beginner", "course", official=True),
            _r("An Introduction to Statistical Learning", "https://www.statlearning.com/", "James, Witten, Hastie and Tibshirani", "intermediate", "book"),
        ],
        "projects": [
            "Build a baseline model for a public dataset, then compare it with a simple non-ML heuristic.",
            "Write a model card covering intended use, data limits, metrics and failure cases.",
        ],
    },
    "PostgreSQL": {
        "description": "A mature open-source relational database with strong SQL, indexing and transaction support.",
        "why_it_matters": "PostgreSQL is the project's recommended production database and a common backend requirement.",
        "resources": [
            _r("PostgreSQL tutorial", "https://www.postgresql.org/docs/current/tutorial.html", "PostgreSQL Global Development Group", "beginner", "official_docs", official=True),
            _r("PostgreSQL documentation", "https://www.postgresql.org/docs/current/", "PostgreSQL Global Development Group", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Create a schema with foreign keys, a unique constraint and an index justified by a query plan.",
            "Reproduce a slow query, read EXPLAIN ANALYZE, add an index and measure the difference.",
        ],
    },
    "Networking": {
        "description": "How hosts, protocols, DNS, TLS and HTTP requests move data across networks.",
        "why_it_matters": "Networking knowledge is needed to debug APIs, deploy services and understand security boundaries.",
        "resources": [
            _r("Cloudflare Learning Center: networking", "https://www.cloudflare.com/learning/network-layer/what-is-a-computer-network/", "Cloudflare", "beginner", "tutorial"),
            _r("HTTP overview", "https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview", "MDN Web Docs", "beginner", "official_docs", official=True),
        ],
        "projects": [
            "Trace one HTTPS request from DNS lookup through TLS and HTTP, documenting each step.",
            "Use curl and browser dev tools to compare status codes, headers and caching behaviour.",
        ],
    },
    "Cryptography": {
        "description": "Techniques for confidentiality, integrity, authentication and safe secret storage.",
        "why_it_matters": "Most applications handle passwords or tokens; using the wrong primitive can silently break security.",
        "resources": [
            _r("OWASP Cryptographic Storage Cheat Sheet", "https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html", "OWASP", "intermediate", "official_docs", official=True),
            _r("Python cryptography documentation", "https://cryptography.io/en/latest/", "Python Cryptographic Authority", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Demonstrate password hashing with a modern library and explain why reversible encryption is wrong for passwords.",
            "Inspect a TLS certificate chain and list what each field proves.",
        ],
    },
    "Penetration Testing": {
        "description": "Authorised testing of systems to find and responsibly report security weaknesses.",
        "why_it_matters": "Defensive teams need people who can reason like attackers and validate whether controls actually work.",
        "resources": [
            _r("OWASP Top 10", "https://owasp.org/www-project-top-ten/", "OWASP", "beginner", "official_docs", official=True),
            _r("PortSwigger Web Security Academy", "https://portswigger.net/web-security", "PortSwigger", "intermediate", "practice"),
        ],
        "projects": [
            "Complete introductory PortSwigger labs in an authorised lab environment and write a remediation note for each.",
            "Threat-model a small API and map each risk to a concrete control and test.",
        ],
    },
    "Java": {
        "description": "A statically typed, object-oriented language common in large backend systems.",
        "why_it_matters": "Java remains widely used in enterprise backends and Android; its type system teaches durable design habits.",
        "resources": [
            _r("Dev.java Learn", "https://dev.java/learn/", "Oracle", "beginner", "official_docs", official=True),
            _r("Java tutorials", "https://docs.oracle.com/javase/tutorial/", "Oracle", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Build a CLI library manager with interfaces, exceptions and JUnit tests.",
            "Implement a small HTTP service and explain its thread and connection model.",
        ],
    },
    "C++": {
        "description": "A high-performance systems language with manual memory and strong abstractions.",
        "why_it_matters": "C++ is used in systems, games, robotics and performance-sensitive services; it teaches memory and cost awareness.",
        "resources": [
            _r("Get started with C++", "https://isocpp.org/get-started", "ISO C++", "beginner", "official_docs", official=True),
            _r("cppreference", "https://en.cppreference.com/w/", "cppreference.com", "intermediate", "reference"),
        ],
        "projects": [
            "Implement a small dynamic array and a linked list with tests and sanitizers enabled.",
            "Write a command-line file parser and measure memory use on a large input.",
        ],
    },
    "Go": {
        "description": "A compiled language designed for simple, concurrent server software.",
        "why_it_matters": "Go is common in cloud infrastructure and services, with a small language surface and strong standard library.",
        "resources": [
            _r("A Tour of Go", "https://go.dev/tour/", "Go project", "beginner", "tutorial", official=True),
            _r("Effective Go", "https://go.dev/doc/effective_go", "Go project", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Build a small HTTP JSON service with the standard library and table-driven tests.",
            "Write a concurrent worker pool and explain how cancellation and errors propagate.",
        ],
    },
    "MongoDB": {
        "description": "A document database that stores JSON-like records and supports flexible schemas.",
        "why_it_matters": "Document databases are a useful alternative when data is naturally nested or schemas evolve quickly.",
        "resources": [
            _r("MongoDB getting started", "https://www.mongodb.com/docs/manual/tutorial/getting-started/", "MongoDB", "beginner", "official_docs", official=True),
            _r("MongoDB manual", "https://www.mongodb.com/docs/manual/", "MongoDB", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Model a small content platform and justify embedded documents versus references.",
            "Build CRUD endpoints and an aggregation pipeline that produces a report.",
        ],
    },
    "Redis": {
        "description": "An in-memory data store used for caching, queues and short-lived state.",
        "why_it_matters": "Caching and rate limiting are common production needs; Redis is a practical way to learn both.",
        "resources": [
            _r("Redis learn", "https://redis.io/learn", "Redis", "beginner", "tutorial", official=True),
            _r("Redis documentation", "https://redis.io/docs/latest/", "Redis", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Add a cache-aside layer to an API and measure hit rate and latency under repeated requests.",
            "Prototype a sliding-window rate limiter and test its behaviour at the boundary.",
        ],
    },
    "System Design": {
        "description": "Designing services, data flows and trade-offs at a scale larger than a single function.",
        "why_it_matters": "System design connects code to reliability, cost and user experience; it is central to senior engineering work.",
        "resources": [
            _r("System Design Primer", "https://github.com/donnemartin/system-design-primer", "Donne Martin", "intermediate", "book"),
            _r("Microservices patterns", "https://microservices.io/patterns/index.html", "Chris Richardson", "intermediate", "reference"),
        ],
        "projects": [
            "Design a URL shortener with storage estimates, API contracts and a failure-mode analysis.",
            "Take an existing project and write a one-page design review covering bottlenecks and trade-offs.",
        ],
    },
    "FastAPI": {
        "description": "A modern Python web framework with type-based validation and automatic OpenAPI docs.",
        "why_it_matters": "It is the project's backend framework, so learning it directly improves contribution ability.",
        "resources": [
            _r("FastAPI tutorial", "https://fastapi.tiangolo.com/tutorial/", "FastAPI", "beginner", "official_docs", official=True),
            _r("FastAPI advanced user guide", "https://fastapi.tiangolo.com/advanced/", "FastAPI", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Build a CRUD API with Pydantic validation, dependency-injected auth and tests.",
            "Add pagination, structured error responses and a health endpoint, then document the contract.",
        ],
    },
    "Django": {
        "description": "A batteries-included Python web framework with an ORM, admin and authentication.",
        "why_it_matters": "Django is a common choice for data-heavy products and teaches conventional full-stack structure.",
        "resources": [
            _r("Django tutorial", "https://docs.djangoproject.com/en/stable/intro/tutorial01/", "Django Software Foundation", "beginner", "official_docs", official=True),
            _r("Django documentation", "https://docs.djangoproject.com/en/stable/", "Django Software Foundation", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Build a small blog with authentication, permissions and tests.",
            "Create a read-only admin dashboard and document which fields are private.",
        ],
    },
    "GraphQL": {
        "description": "A typed query language and runtime for APIs.",
        "why_it_matters": "GraphQL is useful when clients need flexible, nested data and a strong schema contract.",
        "resources": [
            _r("GraphQL learn", "https://graphql.org/learn/", "GraphQL Foundation", "beginner", "official_docs", official=True),
            _r("Apollo GraphQL docs", "https://www.apollographql.com/docs/", "Apollo", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Design a schema for a small catalog and implement read-only queries.",
            "Compare a GraphQL query with the equivalent REST calls and document the trade-offs.",
        ],
    },
    "Tailwind CSS": {
        "description": "A utility-first CSS framework for building interfaces directly in markup.",
        "why_it_matters": "Utility CSS speeds up consistent UI work and is common in React projects.",
        "resources": [
            _r("Tailwind CSS documentation", "https://tailwindcss.com/docs", "Tailwind Labs", "beginner", "official_docs", official=True),
            _r("Styling with utility classes", "https://tailwindcss.com/docs/styling-with-utility-classes", "Tailwind Labs", "beginner", "official_docs", official=True),
        ],
        "projects": [
            "Build a responsive component set (button, card, form, modal) with focus and disabled states.",
            "Recreate a page in Tailwind and document the design tokens you reused.",
        ],
    },
    "Natural Language Processing": {
        "description": "Methods for working with human language as data.",
        "why_it_matters": "NLP powers search, extraction and assistants; evaluation and data handling matter more than model size.",
        "resources": [
            _r("Hugging Face NLP course", "https://huggingface.co/learn/nlp-course/chapter1/1", "Hugging Face", "intermediate", "course"),
            _r("NLTK book", "https://www.nltk.org/book/", "NLTK project", "beginner", "book"),
        ],
        "projects": [
            "Build a text classifier on a public labelled dataset and report precision/recall per class.",
            "Compare keyword search with an embedding-based search on the same small corpus.",
        ],
    },
    "Deep Learning": {
        "description": "Neural-network methods for learning from large unstructured datasets.",
        "why_it_matters": "Deep learning is powerful for vision, language and audio, but requires careful data and evaluation.",
        "resources": [
            _r("PyTorch 60-minute blitz", "https://pytorch.org/tutorials/beginner/deep_learning_60min_blitz.html", "PyTorch", "intermediate", "tutorial", official=True),
            _r("TensorFlow tutorials", "https://www.tensorflow.org/tutorials", "Google", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Train a small image classifier and compare it with a non-neural baseline.",
            "Deliberately overfit a tiny dataset, then add regularisation and explain the change.",
        ],
    },
    "TensorFlow": {
        "description": "An end-to-end machine-learning framework with tools for training and serving models.",
        "why_it_matters": "TensorFlow is used in production ML systems and exposes important data-pipeline and serving concepts.",
        "resources": [
            _r("TensorFlow tutorials", "https://www.tensorflow.org/tutorials", "Google", "beginner", "official_docs", official=True),
            _r("Keras guides", "https://keras.io/guides/", "Keras", "intermediate", "official_docs", official=True),
        ],
        "projects": [
            "Build and evaluate a small tabular model with a clean input pipeline.",
            "Export a trained model and load it in a separate inference script.",
        ],
    },
    "PyTorch": {
        "description": "A flexible deep-learning framework widely used in research and production.",
        "why_it_matters": "PyTorch makes model, data and training loops explicit, which helps learners understand what is happening.",
        "resources": [
            _r("PyTorch basics", "https://pytorch.org/tutorials/beginner/basics/intro.html", "PyTorch", "beginner", "official_docs", official=True),
            _r("PyTorch tutorials", "https://pytorch.org/tutorials/", "PyTorch", "intermediate", "tutorial", official=True),
        ],
        "projects": [
            "Implement a small classifier with an explicit training and validation loop.",
            "Profile data loading and explain where training time is spent.",
        ],
    },
}


def get_learning_profile(skill: str) -> Optional[Dict[str, Any]]:
    """Returns the curated learning profile for an exact canonical skill."""
    return LEARNING_RESOURCES.get(str(skill or "").strip())


def supported_skills() -> List[str]:
    return sorted(LEARNING_RESOURCES.keys(), key=str.lower)


def skill_slug(skill: str) -> str:
    """Builds a stable, URL-safe slug for a canonical skill name.

    Examples: ``Shell / Bash`` -> ``shell-bash``, ``Node.js`` -> ``node-js``,
    ``REST APIs`` -> ``rest-apis``. Slugs are unique across the supported
    skills (enforced by test); path parameters therefore never need to carry
    spaces or slashes.
    """
    value = str(skill or "").strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-")


_SLUG_TO_SKILL: Dict[str, str] = {
    skill_slug(name): name for name in LEARNING_RESOURCES
}


def get_learning_profile_by_slug(slug: str) -> Optional[Dict[str, Any]]:
    """Resolves a slug to its learning profile, or ``None`` when unknown."""
    canonical = _SLUG_TO_SKILL.get(str(slug or "").strip().lower())
    return LEARNING_RESOURCES.get(canonical) if canonical else None


def get_learning_skill_by_slug(slug: str) -> Optional[str]:
    """Resolves a slug to its canonical skill name, or ``None``."""
    return _SLUG_TO_SKILL.get(str(slug or "").strip().lower())


def direct_prerequisites(skill: str) -> List[str]:
    """Returns the curated direct prerequisites of ``skill`` (may be empty)."""
    canonical = str(skill or "").strip()
    prerequisites = {
        edge["prerequisite"]
        for edge in get_prerequisite_edges()
        if edge["dependent"] == canonical
    }
    return sorted(prerequisites, key=str.lower)
