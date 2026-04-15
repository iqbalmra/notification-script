import os
from dotenv import load_dotenv

load_dotenv()

# DataAnnotation URLs
BASE_URL = "https://app.dataannotation.tech"
WORKER_URL = f"{BASE_URL}/workers/projects"
LOGIN_URL = f"{BASE_URL}/users/sign_in"

# Projects to Ignore (Exact Name matching)
IGNORED_PROJECTS = [
    "Welcome! (Click here to get started on the platform)",
    "[Reference Version] Learn to write amazing rationale comments! [Multilingual]",
    "Hiding 1 projects",
    "[TRAINING] First Part 1️⃣ - Gemini and Task Mechanics - Learn to complete Metis multilingual projects! [‼️ REQUIRED TO GET LOTS OF $26+/h WORK!!]",
    "[TRAINING] First Part 1️⃣ - Gemini and Task Mechanics - Learn to complete Metis multilingual projects!",
    "[TRAINING] Second Part 2️⃣ - Task Specifics - Learn to complete Metis multilingual projects! [‼️ REQUIRED TO GET LOTS OF $26+/h WORK!!]",
    "[TRAINING] Second Part 2️⃣ - Task Specifics - Learn to complete Metis multilingual projects!",
    "[TRAINING] Third Part 3️⃣ - Quality - Learn to complete Metis multilingual projects! [‼️ REQUIRED TO GET LOTS OF $26+/h WORK!!]",
    "[TRAINING] Third Part 3️⃣ - Quality - Learn to complete Metis multilingual projects!",
    "[REFRESHER - Reference Version] Write great rationales for Metis multilingual projects! 📝"
    # Add other project names here as needed
]

# Timing Settings (in seconds)
REFRESH_INTERVAL = 300  # 5 minutes
PROJECT_WAIT_TIME = 420 # 7 minutes inside a project
ACTION_DELAY = 2        # Short delay between actions to be human-like

# Email Configuration
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
EMAIL_SENDER = os.getenv("EMAIL_SENDER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
EMAIL_RECEIVER = os.getenv("EMAIL_RECEIVER")

# User Data Directory for Playwright (to persist login)
USER_DATA_DIR = "./user_data"
