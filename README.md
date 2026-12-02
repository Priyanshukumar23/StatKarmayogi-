<div align="center">

![StatKarmayogi AI Banner](docs/images/hero-banner.jpg)

# StatKarmayogi AI

**An AI-Powered Learning, Competency Gap Analysis & Personalized Study Plan Platform**

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.2-092E20?style=for-the-badge&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-v4-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Groq AI](https://img.shields.io/badge/Groq-LLM_API-F55036?style=for-the-badge)](https://groq.com/)

</div>

---

## Overview

**StatKarmayogi AI** is a full-stack Django web platform designed for structured self-paced learning, automated MCQ assessment generation, topic-level competency gap detection, and AI-driven study planning.

Learners enroll in courses, study syllabi and reference materials, complete unlocked assessments (requiring **75%** to mark a course completed), analyze their strengths and gaps across topics, and generate tailored **7-day AI study plans** powered by the Groq API.

---

## Platform Workflow

![StatKarmayogi AI Learning Workflow](docs/images/learning-workflow.jpg)

1. **Course & Syllabus Study:** Learners explore courses, enroll, review uploaded syllabi (PDF/DOCX/TXT), documentation, and video links, and mark self-paced learning done.
2. **AI MCQ Assessments:** Admins create assessments manually or generate MCQs directly from uploaded PDFs using Groq LLM, then review and approve questions before learners attempt them.
3. **Competency Gap Analysis:** Submitted attempt answers are aggregated per topic into three performance bands:
   - **High Gap:** `< 60%`
   - **Moderate Gap:** `60% – 80%`
   - **Proficient:** `> 80%`
4. **7-Day AI Study Plan:** Using the learner's enrolled course competency gaps, Groq generates an actionable 7-day plan with daily objectives and interactive task checklists.

---

## Key Features

### Learner Experience
- **Role-Based Dashboard:** Tracks enrolled courses, self-paced completion, assessment attempts, overall competency status, and study plans.
- **Course Catalog & Enrollment:** Live search and filtering across subjects and topics, inline PDF syllabus viewing, and course progress tracking.
- **Personal Learning Materials:** Upload `.pdf`, `.docx`, or `.txt` files with automatic server-side text extraction (`pypdf` / `python-docx`).
- **Interactive Assessments:** Attempt approved MCQs, get instant scoring and answer review, retry until passing (`>= 75%`), and view full attempt history.
- **Competency Analytics & AI Study Plans:** Visual breakdown of weak vs. proficient topics and one-click generation of a 7-day study checklist.
- **Light & Red Noir Dark Theme:** Persistent theme switcher (`localStorage`) with responsive mobile sidebar navigation.

### Admin Experience
- **Subject & Topic Management:** Full CRUD for courses, syllabus uploads, documentation links, and video links.
- **AI Question Generator:** Extract text from PDFs and generate structured JSON MCQs via Groq, queued with `is_approved=False` for human-in-the-loop review.
- **Approval Workflow:** Approve, edit, or reject AI-generated questions before they appear in learner assessments.

### Security & Validation
- **Strict Password Policy:** Enforces **8–16 characters**, at least **1 uppercase letter**, **1 number**, and **1 special character** on registration, login, and password updates.
- **Role-Based Access Control:** `@login_required` and `@user_passes_test` decorators separate `admin` and `learner` capabilities alongside object-level ownership checks.
- **Environment Secrets Protection:** API keys (`GROQ_API_KEY`) and secret settings are loaded via `python-dotenv` from `.env` (excluded from Git via `.gitignore`).
- **Upload Validation:** Extension and file-size validation on uploaded syllabi, learning materials, and PDF inputs.

---

## Project Architecture

StatKarmayogi follows Django's modular **MVT (Model–View–Template)** pattern split into four focused apps plus an AI service layer:

| App | Responsibility | Key Models |
| :--- | :--- | :--- |
| **`accounts`** | Custom user model, registration, login/logout, password policy validator, learner profile | `User` (`role`: `learner` / `admin`) |
| **`learning`** | Subjects, topics, syllabus/material uploads & text extraction, course enrollment & completion | `Subject`, `Topic`, `LearningMaterial`, `CourseEnrollment` |
| **`assessment`** | Assessments, manual/AI MCQs, approval workflow, quiz attempts, grading & competency analysis | `Assessment`, `Question`, `AssessmentAttempt`, `AttemptAnswer` |
| **`recommendations`** | Competency-driven 7-day AI study plan generation and daily task progress tracking | `StudyPlan`, `StudyPlanTask` |

```mermaid
flowchart LR
    A[accounts: User] --> B[learning: CourseEnrollment]
    B --> C[learning: Subject & Topic]
    C --> D[assessment: Assessment & Question]
    A --> E[assessment: AssessmentAttempt & AttemptAnswer]
    D --> E
    E --> F[Competency Gap Analysis]
    F --> G[recommendations: StudyPlan & StudyPlanTask]
```

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Backend** | Python, Django `5.2.19` |
| **Database** | SQLite (`db.sqlite3`) |
| **Frontend** | Django Templates, Tailwind CSS, Vanilla JavaScript |
| **AI / LLM** | Groq Python SDK (`GROQ_API_KEY`, configurable `GROQ_MODEL`) |
| **Document Parsing** | `pypdf`, `python-docx` |
| **Configuration** | `python-dotenv` |

---

## Local Setup

### 1. Clone the Repository
```bash
git clone https://github.com/Priyanshukumar23/StatKarmayogi-.git
cd StatKarmayogi-
```

### 2. Create & Activate a Virtual Environment
```bash
# Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy `.env.example` to `.env` and add your Groq API key:
```bash
cp .env.example .env
```

`.env` variables:
```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-20b
SECRET_KEY=replace-with-a-strong-random-django-secret-key
DEBUG=True
```

### 5. Run Migrations & Create an Admin User
```bash
python manage.py migrate
python manage.py createsuperuser
```
*(After creating the superuser, set their `role` to `'admin'` in `/admin/accounts/user/` or via Django shell so they can access the in-app Admin Portal.)*

### 6. Start the Development Server
```bash
python manage.py runserver
```
Open **http://127.0.0.1:8000/** in your browser.

---

## Running Tests

```bash
python manage.py test accounts learning assessment recommendations
```

---

## Project Structure

```text
statkarmayogi/
├── accounts/           # Custom User, auth forms, password complexity validator, profile
├── assessment/         # Assessments, AI MCQ service (Groq), grading & gap analysis
├── learning/           # Subjects, topics, material extraction, enrollments
├── recommendations/    # 7-day AI study plan generator & task tracker
├── statkarmayogi/      # Project settings, root URLs, role-based dashboard view
├── static/             # CSS (input.css / output.css) and JS (main.js)
├── templates/          # Django HTML templates across all apps
├── docs/images/        # README visual assets
├── .env.example        # Environment variable template (safe to commit)
├── .gitignore          # Excludes .env, API keys, db.sqlite3, venv/, media/
├── manage.py
└── requirements.txt
```
