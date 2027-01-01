# Ahmed Wahdan

**Intelligent Systems Undergraduate | Alexandria University — Faculty of Computer & Data Science**

I design and ship practical software across **applied AI**, **full-stack web**, **WhatsApp automation**, **iOS**, **databases**, and **3D interactive environments** — from architecture and security hardening to automated testing and live deployment.

[LinkedIn](https://www.linkedin.com/in/ahmed-haytham-wahdan-626272358/) · [Email](mailto:ahmedhaythamwahdan@gmail.com) · [GitHub](https://github.com/ahmedhaythamwahdan-create)

---

## Live Demos & Shipped Highlights

| Project | Stack | Status / Live Link |
|---|---|---|
| **Prompt Coach (`ai-engineer-lab`)** | HTML/CSS/JS, rule-based prompt rewriter, GitHub Pages | [Live app](https://ahmedhaythamwahdan-create.github.io/ai-engineer-lab/) · [Source](https://github.com/ahmedhaythamwahdan-create/ai-engineer-lab) |
| **AI Lead Research & Qualification Pipeline** | FastAPI, Pydantic v2, SQLite, safe website crawler, optional model scoring | [Public Repo](https://github.com/ahmedhaythamwahdan-create/ai-lead-pipeline) |
| **LLM Evaluation Harness** | Python CLI, pytest, weighted rubric, English and Arabic-dialect tickets | [Public Repo](https://github.com/ahmedhaythamwahdan-create/llm-eval-harness) |
| **Bilingual (EN/AR) RAG Assistant** | FastAPI, Arabic normalization, keyword or embedding retrieval | [Public Repo](https://github.com/ahmedhaythamwahdan-create/bilingual-rag-assistant) |
| **FormuCost AI** | Cloudflare Workers, SQLite Durable Objects, Argon2id, Gemini Vision API | [Live App](https://app.formucost.workers.dev) *(licensed login)* · Private repo |
| **AI Enquiry Assistant** | FastAPI, Gemini, SQLite, WhatsApp Cloud API, HTML/JS | [Landing Page](https://ahmedhaythamwahdan-create.github.io/ai-enquiry-assistant/) · Private repo |
| **IGCSE Science WhatsApp Bot** | FastAPI, Gemini, SQLite, Google Sheets API, Meta Cloud API | [Interactive Demo](https://dr-sohile-science-bot.fastapicloud.dev/demo) *(sample data)* · Private repo |
| **Dental Clinic WhatsApp Bot** | FastAPI, Gemini, SQLite, Google Sheets API, Meta Cloud API | [Interactive Demo](https://dentalite-clinic-bot.fastapicloud.dev/demo) *(sample data)* · Private repo |
| **Smart Municipal Waste Management** | JavaScript, Python, ANN, GA, ACO | [Live Web Demo](https://smart-waste-management.fastapicloud.dev) · [Source](projects/smart-municipal-waste-collection/README.md) |

---

## Technical Skills

| Area | Technologies |
|---|---|
| Languages | Python, JavaScript, SQL, Swift, C++, Java |
| AI & Applied LLM Engineering | RAG (chunking, citations, Arabic normalization, TF-IDF/n-grams, embeddings), LLM evaluation harnesses (weighted rubrics, CI gates, latency and cost tracking), Structured Outputs (Pydantic v2 / JSON Schema), Tool Calling & Traceability, Relevance and injection checks, Gemini API (text & vision OCR), WhatsApp Cloud API, bilingual/trilingual NLP (EN / Egyptian Arabic / Franco-Arabic) |
| Backend, Security & Edge | FastAPI, Cloudflare Workers, SQLite Durable Objects, Argon2id auth, SSRF-safe URL crawling & HTML parsing, session/device locking, Google Sheets API |
| Frontend & Mobile | HTML/CSS/JavaScript (EN/AR RTL), SwiftUI, MapKit |
| Data & Optimisation | NumPy, Pandas, SciPy, Matplotlib, ANN, Genetic Algorithms, Ant Colony Optimization |
| Databases | MySQL 8 (InnoDB, transactions), SQLite |
| 3D & Interactive | Godot 4, Blender, PBR workflows, AnimationTree, PhantomCamera |
| Testing & Tooling | pytest, automated browser/security test suites, Git, GitHub, Wrangler, FastAPI Cloud |

---

## Featured Projects

### AI Lead Research & Qualification Pipeline *(Public Repo)*
**FastAPI · Pydantic v2 · SQLite · pytest**

Reads a company's public website, scores the lead across six weighted parameters and keeps a trace of each step. Scoring uses keyword rules by default, or Gemini/OpenAI when a key is set. Website fetching is protected against requests to private networks. [Repo](https://github.com/ahmedhaythamwahdan-create/ai-lead-pipeline)

### LLM Evaluation Harness *(Public Repo)*
**Python CLI · pytest · CI quality gate**

Grades model replies on support-ticket classification with a seven-part weighted rubric. Includes 150 tickets in English, standard, Egyptian and Gulf Arabic, and Franco-Arabic, and runs against Gemini or OpenAI. Model results are not published yet. [Repo](https://github.com/ahmedhaythamwahdan-create/llm-eval-harness)

### Bilingual (EN/AR) Policy & FAQ RAG Assistant *(Public Repo)*
**FastAPI · Arabic normalization · citations · RTL/LTR web UI**

Answers from uploaded documents with citations and refuses low-relevance questions. On 18 deliberately hard questions, keyword retrieval answers 58% correctly; an embeddings option is included but not yet measured. [Repo](https://github.com/ahmedhaythamwahdan-create/bilingual-rag-assistant)

### FormuCost AI — Licensed Web App
**Cloudflare Workers · SQLite Durable Objects · Argon2id · Gemini Vision API · Private repository**

A deployed commercial web application for product costing and receipt scanning, engineered for single-license access control and reliable cloud persistence.

- **Security & licensing:** Argon2id password hashing, 1-device / 1-session enforcement, admin token stored exclusively in macOS Keychain, and automatic account snapshots/backups via CLI admin tooling.
- **AI receipt OCR:** Server-side Gemini Vision proxy extracts line items and totals directly from receipt photos (verified live).
- **Verification:** Passed **14/14** security tests and **237/237** browser tests.
- **Live:** [app.formucost.workers.dev](https://app.formucost.workers.dev) *(account-gated; licensed production deployment)*

### AI Lead Responder & Client Kit
**FastAPI · Gemini · SQLite · WhatsApp Cloud API · Private repository**

A bilingual Arabic/English AI assistant platform built for service businesses to answer enquiries around the clock, qualify leads, book appointments, and escalate to a human owner dashboard.

- **Key engineering:** Per-turn EN ↔ AR language switching with server-side reply language enforcement, multi-client webhook routing with signature verification, backup LLM fallback, email alerts, web embed widget, and an owner dashboard for reviewing leads.
- **Public landing page:** [ahmedhaythamwahdan-create.github.io/ai-enquiry-assistant](https://ahmedhaythamwahdan-create.github.io/ai-enquiry-assistant/)

### Trilingual WhatsApp AI Booking Bots
**FastAPI · Gemini · SQLite · Google Sheets API · Meta Cloud API · Private repositories**

Reusable WhatsApp Cloud API booking architecture adapted for two real-world service verticals — **IGCSE Science Tutoring** and **Dental Clinic Triage & Booking** — complete with interactive browser `/demo` UIs that run without external credentials.

- **Trilingual flow:** Detects and responds naturally in **English**, **Egyptian Arabic (العامية المصرية)**, and **Franco-Arabic**.
- **Reliability & safety:** Zero-hallucination lookups strictly from tool calls against SQLite / Google Sheets, atomic seat/slot reservation with `asyncio.Lock`, `Africa/Cairo` scheduling, `wamid` idempotency, 20 msg/min per-phone rate limiting, prompt-injection refusal, and immediate escalation/triage flags (e.g., urgent dental pain).
- **Verification:** **31/31** pytest tests (IGCSE bot) and **29/29** pytest tests (Dental clinic bot), plus live interactive demos with `dry_run` alerts.
- **Live demos:** [IGCSE Science Bot Demo](https://dr-sohile-science-bot.fastapicloud.dev/demo) · [Dental Clinic Bot Demo](https://dentalite-clinic-bot.fastapicloud.dev/demo) *(sample prices & schedules)*

### Gymmy — Fitness & Social iOS App
**SwiftUI · MapKit · Arabic/RTL · Private repository**

An iOS fitness prototype focused on gym discovery, community occupancy reporting, workout tracking, and local gym connection.

- **Implemented features:** Smouha pilot-area MapKit discovery, map/list browsing, Discover filters, exercise search & descriptions, workout timers, body metrics tracking, workout history, and Arabic/RTL UI with Settings.
- **Current scope:** Offline simulator-tested prototype; authentication, cloud sync, and multi-user live occupancy are not yet implemented.

### El Mahrousa — Alexandria-Inspired 3D Open-World Game
**Godot 4 · Blender · Private repository**

A 3D open-world game prototype inspired by Alexandria, Egypt, featuring a four-island archipelago layout, data-driven roads and landmarks, terrain/bridges, and street life systems.

- **Recent milestone (Human Overhaul):** 35 Rocketbox MIT humans, police `AnimationTree`, `PhantomCamera` arrest cutscene, surrender reset, grounded rideable trams, 6 ahwas, and 2K city PBR assets.
- **Current scope:** Active development prototype; full world, simulation, and gameplay systems are not yet release-ready.

---

## Academic & Open-Source Projects

### Smart Municipal Waste Management
**Individual web interface + academic optimisation project · JavaScript, Python, ANN, GA, ACO**

Built and deployed a JavaScript web interface for a smart waste-management project. The accompanying academic implementation explores a three-stage workflow: neural-network waste-demand estimation, Genetic Algorithm truck assignment, and Ant Colony Optimization route planning.

- [Open the live web demo](https://smart-waste-management.fastapicloud.dev)
- [View project source and technical notes](projects/smart-municipal-waste-collection/README.md)

### Event & Ticket Booking System
**University team project · MySQL 8, InnoDB**

Relational database for event publishing, ticket tiers, bookings, inventory, and reporting. My contribution focused on transactional booking operations, inventory updates, error handling, `COMMIT`, `ROLLBACK`, and `SAVEPOINT`.

- [View project files and contribution notes](projects/event-ticket-booking-system/README.md)

### Spam SMS Length Analysis
**Probability & Statistics II team project · Python, Pandas, NumPy, SciPy, Matplotlib**

Analysed 747 spam SMS messages from the UCI dataset using descriptive statistics, outlier detection, normal-model parameter estimation, and a 95% confidence interval. Contributed to report writing, the conclusion, and the presentation.

---

## Education

**B.Sc. in Computer & Data Science (Intelligent Systems Program)**  
Alexandria University — Faculty of Computer & Data Science

---

*Building, testing, documenting, and shipping practical software one project at a time.*
