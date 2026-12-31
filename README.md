# Ahmed Wahdan

**Intelligent Systems Undergraduate | Alexandria University — Faculty of Computer & Data Science**

I design and ship practical software across **applied AI**, **full-stack web**, **WhatsApp automation**, **iOS**, **databases**, and **3D interactive environments** — from architecture and security hardening to automated testing and live deployment.

[LinkedIn](https://www.linkedin.com/in/ahmed-haytham-wahdan-626272358/) · [Email](mailto:ahmedhaythamwahdan@gmail.com) · [GitHub](https://github.com/ahmedhaythamwahdan-create)

---

## Live Demos & Shipped Highlights

| Project | Stack | Status / Live Link |
|---|---|---|
| **Prompt Coach Studio (`ai-engineer-lab`)** | HTML/CSS/JS, 3-Tier Model Router, Token X-Ray Diff, Loop Rescue, GitHub Pages | [Live Interactive App](https://ahmedhaythamwahdan-create.github.io/ai-engineer-lab/) · [Source](https://github.com/ahmedhaythamwahdan-create/ai-engineer-lab) |
| **AI Lead Research & Qualification Pipeline** *(Flagship)* | FastAPI, Pydantic v2, SQLite, SSRF-safe URL Researcher, Tool Calling | [Public Repo](https://github.com/ahmedhaythamwahdan-create/ai-lead-pipeline) |
| **LLM Evaluation Harness & Prompt Optimizer** *(Flagship)* | Python CLI, pytest, 7-Param Weighted Rubric, Platform Optimizer, CI Gates | [Public Repo](https://github.com/ahmedhaythamwahdan-create/llm-eval-harness) · [Try Prompt Coach](https://ahmedhaythamwahdan-create.github.io/ai-engineer-lab/) |
| **Bilingual (EN/AR) RAG Assistant** | FastAPI, Arabic Normalization, TF-IDF + Char N-grams, Guardrails | [Public Repo](https://github.com/ahmedhaythamwahdan-create/bilingual-rag-assistant) |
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
| AI & Applied LLM Engineering | RAG (chunking, citations, Arabic normalization, hybrid TF-IDF/n-grams), LLM Evaluation & Regression Harnesses (weighted rubrics, CI gates, p95 latency, cost/1k tracking), Structured Outputs (Pydantic v2 / JSON Schema), Tool Calling & Traceability, Prompt-Injection & Relevance Guardrails, Gemini API (text & vision OCR), WhatsApp Cloud API, bilingual/trilingual NLP (EN / Egyptian Arabic / Franco-Arabic) |
| Backend, Security & Edge | FastAPI, Cloudflare Workers, SQLite Durable Objects, Argon2id auth, SSRF-safe URL crawling & HTML parsing, session/device locking, Google Sheets API |
| Frontend & Mobile | HTML/CSS/JavaScript (EN/AR RTL), SwiftUI, MapKit |
| Data & Optimisation | NumPy, Pandas, SciPy, Matplotlib, ANN, Genetic Algorithms, Ant Colony Optimization |
| Databases | MySQL 8 (InnoDB, transactions), SQLite |
| 3D & Interactive | Godot 4, Blender, PBR workflows, AnimationTree, PhantomCamera |
| Testing & Tooling | pytest, automated browser/security test suites, Git, GitHub, Wrangler, FastAPI Cloud |

---

## Featured Projects

### AI Lead Research & Qualification Pipeline *(Flagship — Public Repo)*
**FastAPI · Pydantic v2 · SQLite · SSRF-Safe URL Researcher · Tool Calling · pytest**

A B2B lead research and qualification engine that turns public company URLs or notes into strict, validated JSON records with a **6-parameter weighted grading rubric (0–100 + Grades A–D)**, disqualification risk flags, recommended outreach channel, and inspectable tool-call traces.

- **Public URL researcher (`POST /api/leads/research`):** Safely crawls public pages (`/`, `/about`, `/team`, `/careers`) with SSRF protection (blocking localhost/private IPs) to extract social links, tech stack clues, hiring/buying-intent snippets, and publicly listed decision makers (`schema.org` JSON-LD / team HTML).
- **Compliant social discovery:** Never scrapes behind login walls or fabricates names — pairs public HTML extraction with **one-click Google X-Ray search links** for LinkedIn decision makers and social intent posts, plus an optional `TAVILY_API_KEY` hook.
- **Verification & Live Demo:** **6/6** pytest tests passing · [Repo](https://github.com/ahmedhaythamwahdan-create/ai-lead-pipeline) · [Try in AI Engineer Lab](https://ahmedhaythamwahdan-create.github.io/ai-engineer-lab/)

### LLM Evaluation Harness & Prompt Regression Tester *(Flagship — Public Repo)*
**Python CLI · pytest · JSON Schema Grading · Cost/1k Estimator · CI Quality Gates**

A lightweight evaluation harness that grades LLM prompts against a golden EN/AR support triage dataset using a **7-parameter weighted rubric** (`Category Acc 25%`, `Priority Acc 20%`, `Valid JSON 15%`, `Schema Complete 15%`, `Enum Valid / No Hallucination 10%`, `Language Match 10%`, `Summary Concise 5%`) and blocks bad prompt changes in CI via `--fail-below`.

- **Measured regression benchmark (16 EN/AR tickets):** Improved pass rate from **31.2%** (`v1_naive`, weighted `74.1%`) to **93.8%** (`v2_structured`, weighted **`98.4%`**), reaching **100.0%** valid JSON, schema completeness, enum validity, language preservation, and conciseness at `p95 = 0.005 ms` (local simulator).
- **Platform Prompt Optimizer & Studio (`harness/optimizer.py` + [Live Prompt Coach](https://ahmedhaythamwahdan-create.github.io/ai-engineer-lab/)):** Evaluates prompts for **Claude Code**, **Google Antigravity**, **OpenAI Codex**, **Claude**, **Gemini**, and **ChatGPT** with a 3-tier model router (`Claude 5.5/5.6`, `Gemini 3.5/4`, `GPT-6`), Token X-Ray Diff, Live 3-Tier Cost Simulator, Retry-Loop Rescue mode, Slash/Skill `.md` exporter, persistent memory, shareable `?p=` links, Quick-Launch (bookmarklet / VS Code task / CLI alias), and optional BYOK rewrites.
- **Verification & Live Demo:** **7/7** pytest tests passing · [Repo](https://github.com/ahmedhaythamwahdan-create/llm-eval-harness) · [Try Prompt Coach](https://ahmedhaythamwahdan-create.github.io/ai-engineer-lab/)

### Bilingual (EN/AR) Policy & FAQ RAG Assistant *(Public Repo)*
**FastAPI · Heading-Aware Chunking · Arabic Normalization · Guardrails · RTL/LTR Web UI**

Grounded English/Arabic RAG assistant with clickable inline citations (`[1]`, `[2]`), relevance-threshold refusal gates, prompt-injection blocking, and per-request token/cost/latency observability.

- **Measured eval (20 EN/AR/refusal cases):** Tuned retrieval (headings + Arabic normalization + 3-char n-grams) lifted keyword accuracy from **94.1%** to **100.0%** with **100.0%** Hit@1 and refusal accuracy.
- **Verification & Live Demo:** **9/9** pytest tests passing · [Repo](https://github.com/ahmedhaythamwahdan-create/bilingual-rag-assistant) · [Try in AI Engineer Lab](https://ahmedhaythamwahdan-create.github.io/ai-engineer-lab/)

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
