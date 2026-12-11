# ASCEND
### Academic & Personal Development System

**Build Your Progress. Shape Your Future.**

ASCEND is a Django-based web application designed to help users manage academic activities, organize daily productivity, build consistent habits, and track personal development goals through an integrated platform.

All application data is managed through Django ORM and stored in MariaDB. SQLite fallback is not supported.

---

## Overview

ASCEND provides a centralized platform for managing academic performance and personal development.

The application combines academic management, task organization, scheduling, habit tracking, goal management, and lightweight RPG-inspired gamification to make personal progress more structured and measurable.

Unlike a traditional Learning Management System (LMS), ASCEND focuses on individual academic management and personal productivity.

## Core Modules

| Module | Description |
|---|---|
| **Dashboard** | Account-based overview of academic and personal progress. |
| **Academic Management** | Semester, course, grade, IPS, IPK, and GPA simulation management. |
| **Tasks & Schedule** | Task management, interactive calendar, and focus timer. |
| **Habit Tracking** | Habit check-ins, streaks, activity history, and monthly calendar. |
| **Goal Management** | Personal goals, target dates, and milestone tracking. |
| **RPG Progression** | XP, level progression, and daily/weekly quests. |

## Key Features

### Academic Management
- Manage semesters and courses.
- Record course grades and credits (SKS).
- Automatically calculate semester GPA (IPS) and cumulative GPA (IPK).
- Simulate hypothetical grades without modifying actual academic records.

### Tasks & Schedule
- Organize academic and personal tasks.
- Set priorities, deadlines, and completion status.
- Manage schedules through an interactive calendar.
- Detect overlapping schedules.
- Track study sessions using a focus timer.

### Habit Tracking
- Create and manage daily habits.
- Record daily habit check-ins.
- Monitor current and longest streaks.
- Review habit history through a monthly calendar.

### Goal Management
- Create academic and personal goals.
- Set target dates.
- Divide goals into milestones.
- Monitor completion progress.

### RPG Progression
- Accumulate XP through completed activities.
- Progress through levels.
- Complete daily and weekly quests.
- Receive XP rewards for eligible activities.

---

## Technology Stack

| Category | Technology |
|---|---|
| Programming Language | Python 3.13 |
| Backend Framework | Django 5.2 LTS |
| Frontend | Django Templates, HTML5 |
| CSS Framework | Tailwind CSS 4 |
| Client-side Scripting | Vanilla JavaScript |
| Database | MariaDB |
| ORM | Django ORM |
| Data Visualization | Chart.js |
| Calendar | FullCalendar |
| Package Management | npm |
| Version Control | Git & GitHub |
| CI/CD | GitHub Actions |
| Containerization | Docker Compose (optional) |

---

## Database & Models

ASCEND uses Django's built-in authentication model for user management.

The core application models are:

| Model | Responsibility |
|---|---|
| `User` | Built-in Django user authentication. |
| `Semester` | Stores academic semester information. |
| `Course` | Stores course details, credits, and grades. |
| `Task` | Manages academic and personal tasks. |
| `Schedule` | Stores academic and personal schedules. |
| `Habit` | Manages user habits. |
| `HabitLog` | Records daily habit activities. |
| `Goal` | Stores personal and academic goals. |
| `Milestone` | Tracks individual goal milestones. |
| `UserProgress` | Stores XP and level information. |
| `Quest` | Manages daily and weekly quests. |
| `FocusSession` | Stores focus timer session history. |

`FocusSession` is an additional model introduced to support persistent focus session records.

All user-specific data must remain isolated between authenticated accounts.

---

## Project Requirements

Make sure the following tools are installed:

- Python 3.13
- Django 5.2 LTS
- MariaDB 10.5 or newer
- Node.js and npm
- Git
- XAMPP or another MariaDB environment

**Database compatibility note:** Django 5.2 does not support MariaDB 10.4.32 from older XAMPP installations. Ensure that the active MariaDB server meets the required minimum version.

Current ASCEND development environment: **MariaDB 12.3.4**.

The database must use `utf8mb4` encoding.

---

## Installation Guide (Windows)

### 1. Clone the Repository

```powershell
git clone <YOUR_REPOSITORY_URL>
cd ASCEND
```

### 2. Create a Virtual Environment

If the virtual environment has not been created:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install Python Dependencies

Run from the project root:

```powershell
python -m pip install -r backend\requirements.txt
```

### 4. Configure Environment Variables

Copy `.env.example` to `.env` and configure the required variables.

Example local configuration:

```dotenv
DJANGO_SECRET_KEY=your-random-secret-key
DEBUG=True

DB_NAME=ascend_db
DB_USER=root
DB_PASSWORD=
DB_HOST=127.0.0.1
DB_PORT=3306
```

Generate a secure Django secret key and never upload `.env` to GitHub.

### 5. Create the Database

Start MariaDB through XAMPP or your installed database service.

Create the database using phpMyAdmin or the MariaDB command line:

```sql
CREATE DATABASE ascend_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
```

Ensure that the configured database credentials have the required permissions.

### 6. Install Frontend Dependencies

Run from the project root:

```powershell
Push-Location frontend
npm ci
npm run build
Pop-Location
```

This installs the frontend dependencies and builds the Tailwind CSS and JavaScript assets.

### 7. Run Database Migrations

Execute Django commands from the `backend` directory:

```powershell
Push-Location backend

python manage.py check
python manage.py migrate

Pop-Location
```

### 8. Start the Development Server

```powershell
Push-Location backend
python manage.py runserver
```

Open the application:

**http://127.0.0.1:8000/**

Create an account through the registration page to start using ASCEND.

To automatically rebuild frontend assets during development, run the following command from the `frontend` directory:

```powershell
npm run watch
```

---

## Calculation Logic

ASCEND uses the following calculation rules:

### 1. GPA Calculation

Semester GPA (IPS) and cumulative GPA (IPK) use a credit-weighted average:

```text
GPA = SUM(Grade Point × Credits) / SUM(Credits)
```

Only courses with recorded grades are included.

### 2. Default Grade Point Mapping

| Grade | Grade Point |
|---|---:|
| A | 4.0 |
| AB | 3.5 |
| B | 3.0 |
| BC | 2.5 |
| C | 2.0 |
| D | 1.0 |
| E | 0.0 |

The mapping can be adjusted through `GRADE_POINTS` in `backend/ascend/settings.py` according to institutional grading policies.

### 3. GPA What-If Simulator

- Simulated grades replace selected course grades only during calculation.
- Simulation results are not saved as actual academic records.
- Target GPA calculations use the same `GRADE_POINTS` configuration.
- Required average grade points are calculated using the credits of the selected courses.

### 4. Goal Progress

Goal progress is calculated from the percentage of completed milestones.

Goals without milestones have 0% progress.

### 5. XP & Level Progression

- Every 100 XP represents one level progression.
- Level calculation:

```python
level = floor(total_xp / 100) + 1
```

### 6. Habit Tracking

- Daily streaks use consecutive calendar dates.
- Weekly streaks use Monday–Sunday calendar weeks.
- Habit completion percentages use the last 30 days or the last four weeks.

### 7. Schedule Management

The calendar displays schedules and task deadlines belonging to the authenticated account.

Overlapping schedules are rejected during validation.

### 8. Focus Timer

- Focus sessions are stored in MariaDB.
- Idempotency tokens prevent duplicate session records during refresh.
- Remaining time is calculated server-side when sessions are paused, resumed, or completed.

### 9. Weekly Progress Review

Task completion statistics use `Task.completed_at`.

Older tasks without historical completion timestamps are not assigned estimated completion dates.

### 10. Quest System

- Task-based and habit-based quests can automatically award XP after their requirements are fulfilled.
- XP rewards are awarded only once.
- Manual quests still require user completion.

---

## Testing

ASCEND uses the Django Test Framework to validate application functionality.

The database user must have permission to create test databases, including `test_ascend_db`.

Run the following commands from the `backend` directory:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py test
```

### Testing Coverage

Tests cover:

- Authentication and user data isolation.
- GPA calculations and GPA simulations.
- Schedule conflict detection.
- Focus session management.
- Habit check-ins and calendar data.
- Weekly progress aggregation.
- Goal and milestone progress.
- Quest completion and idempotent XP rewards.

---

## Project Structure

```text
ASCEND/
│
├── backend/
│   ├── Django project
│   ├── Django applications
│   ├── Models, Views, Forms
│   ├── URLs and Business Logic
│   └── requirements.txt
│
├── frontend/
│   ├── Templates
│   ├── Static Files
│   ├── Tailwind CSS
│   ├── JavaScript
│   └── package.json
│
├── docs/
│   ├── ERD
│   ├── UML Diagrams
│   └── Deployment Documentation
│
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

`.env` contains local configuration and must never be committed to the repository.

---

## Deployment & CI/CD

ASCEND includes a deployment and automation workflow.

- GitHub Actions for automated checks and testing.
- MariaDB integration during CI testing.
- Tailwind CSS asset compilation.
- Django system checks and test execution.
- Linux, Nginx, and Gunicorn deployment documentation.

Refer to [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for deployment instructions.

---

## Docker Compose (Optional)

ASCEND also supports an optional Docker Compose development environment.

Copy `.env.example` to `.env`, then configure the Django secret and the dedicated Docker database credentials.

Start the containers:

```powershell
docker compose up --build
```

The development server is available at:

**http://127.0.0.1:8000/**

Docker Compose uses a separate MariaDB container rather than the MariaDB service provided by XAMPP.

Do not use the development Compose configuration as a production deployment setup.

---

## Project Status

**Currently in Development**

ASCEND is an ongoing software development project. Its features, architecture, and implementation may evolve as development progresses.

---

## Development Goals

- Improve academic management and evaluation.
- Support better personal productivity and time management.
- Encourage consistent habit development.
- Provide measurable personal development progress.
- Build a maintainable and scalable web application.

---

**ASCEND — Build Your Progress. Shape Your Future.**
