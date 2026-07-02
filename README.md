# SignalWatch AI

SignalWatch AI is a project that monitors competitor websites and detects changes automatically. Instead of checking websites manually every day, the application tracks updates, compares them with previous snapshots, generates AI summaries, and sends reports to users.

## Technologies Used

- Python
- FastAPI
- PostgreSQL
- Redis
- Playwright
- SQLAlchemy
- OpenAI API

---

## Setup

Clone the repository

```bash
git clone <repository-url>
cd SignalWatch-AI
```

Create a virtual environment

```bash
python -m venv venv
```

Activate it

**Windows**

```bash
venv\Scripts\activate
```

**Linux/macOS**

```bash
source venv/bin/activate
```

Install the required packages

```bash
pip install -r requirements.txt
```

Install Playwright browser

```bash
playwright install
```

Create a `.env` file and add your required environment variables like database, Redis, OpenAI API key, email credentials, etc.

---

## Running the project

### Start the FastAPI server

```bash
uvicorn app.main:app
```

By default the API runs at

```
http://127.0.0.1:8000
```

Swagger documentation is available at

```
http://127.0.0.1:8000/docs
```

---

### Start the background worker

Open another terminal and run

```bash
python -m app.run_worker
```

The worker handles background tasks such as generating AI summaries and sending email reports.

---

## How it works

- Add competitor websites.
- The application crawls those websites.
- Content is compared with previous data.
- Any important changes are detected.
- AI generates a summary of the changes.
- The worker sends reports to users.

---

## Project Structure

```
app/
├── api/
├── core/
├── db/
├── models/
├── routes/
├── services/
├── workers/
└── main.py
```

---

## Notes

- Make sure PostgreSQL and Redis are running before starting the project.
- Run the API server and worker in separate terminals.
- If Playwright is not installed, run `playwright install` once.
