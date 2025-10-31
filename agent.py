# FocusSphere_SaaS/agent.py

import time
import requests
import json
import random 
from datetime import datetime

# Import configuration variables from config.py
from config import FIREBASE_API_KEY, REALTIME_DB_URL

# --- CONFIGURATION (The "AI" logic MVP) ---
# Define what the agent considers a "Focus" or "Distraction" app
FOCUS_APPS = [
    "vscode", "pycharm", "jira", "trello", "figma", "notion", 
    "excel", "word", "outlook" # Lowercase for easy matching
]

DISTRACTION_APPS = [
    "youtube", "netflix", "instagram", "facebook", "twitter", 
    "spotify", "game", "steam", "whatsapp"
]

# --- VARIABLES ---
# Generate an anonymous ID for this session
EMPLOYEE_ID = f"Employee_{random.randint(100, 999)}" 
FOCUS_MINUTES = 0
SWITCH_COUNT = 0
LAST_APP_TYPE = "NEUTRAL"
LAST_SENT_TIME = time.time()

# Realtime Database URL structure: Base URL + path/metrics + .json + auth key
FIREBASE_URL = f"{REALTIME_DB_URL}/metrics.json?auth={FIREBASE_API_KEY}" 

# --- FUNCTIONS ---

def get_active_window_title_simulated():
    """Simulates active app detection by asking for user input."""
    # In a real app, this would use a library like pynput or psutil to read the OS
    return input(f"\n[{datetime.now().strftime('%H:%M:%S')}] Enter active app name (e.g., 'vscode', 'youtube', 'outlook') for {EMPLOYEE_ID}: ").lower().strip()

def calculate_scores(current_app):
    """
    Core AI Behavioral Analytics MVP Logic:
    1. Classifies app type.
    2. Calculates focus minutes.
    3. Calculates context switch count (Burnout Indicator).
    """
    global FOCUS_MINUTES, SWITCH_COUNT, LAST_APP_TYPE
    
    app_type = "NEUTRAL"

    # 1. App Classification
    if any(app in current_app for app in FOCUS_APPS):
        app_type = "FOCUS"
        FOCUS_MINUTES += 1 # Every minute (loop iteration) in focus adds to the count
    elif any(app in current_app for app in DISTRACTION_APPS):
        app_type = "DISTRACTION"
    
    # 2. Burnout/Context Switch Logic
    # Detects switches between a Focus state and a Distraction state
    if (LAST_APP_TYPE == "FOCUS" and app_type == "DISTRACTION") or \
       (LAST_APP_TYPE == "DISTRACTION" and app_type == "FOCUS"):
        SWITCH_COUNT += 1
        
    # Update the last app type, ignoring neutral apps
    if app_type != "NEUTRAL":
        LAST_APP_TYPE = app_type

    # 3. Burnout Score Calculation (Higher score = Higher risk)
    # The score is SWITCH_COUNT divided by Total Active Time (Focus Minutes + 1 to prevent /0)
    # A high number of switches in a short focus time leads to a high score.
    burnout_score = min(1.0, SWITCH_COUNT / (FOCUS_MINUTES + 1)) 

    # Prepare data payload (Only anonymized metrics are included)
    return {
        "employee_id": EMPLOYEE_ID,
        "timestamp": datetime.now().isoformat(),
        "focus_minutes": FOCUS_MINUTES,
        "context_switch_count": SWITCH_COUNT,
        "burnout_score": round(burnout_score, 2)
    }

def send_data_to_firebase(data):
    """Sends the calculated, ANONYMIZED metrics to the Firebase Realtime Database."""
    try:
        # Data is sent as a POST request to add a new record to the 'metrics' path
        response = requests.post(FIREBASE_URL, data=json.dumps(data))
        response.raise_for_status()
        print(f"  --> Data SENT. Focus: {data['focus_minutes']} min | Switches: {data['context_switch_count']} | Burnout: {data['burnout_score']}")
    except requests.exceptions.RequestException as e:
        print(f"❌ Error sending data. Check config.py and Firebase rules: {e}")
        

# --- MAIN LOOP ---
if __name__ == "__main__":
    print("-" * 50)
    print(f"FocusSphere Agent Running for ID: {EMPLOYEE_ID}")
    print("🔒 **PRIVACY MODE:** Only calculated metrics are sent to the cloud.")
    print("Agent is designed to detect app switches every 60 seconds (simulated minute).")
    print("-" * 50)
    print("Press Ctrl+C to stop the agent.")
    
    while True:
        try:
            # 1. Collect Data (Simulated Input)
            current_app = get_active_window_title_simulated()

            # 2. Calculate Metrics (AI Logic MVP)
            metrics = calculate_scores(current_app)
            
            # 3. Send Anonymized Metrics to Cloud
            send_data_to_firebase(metrics)
            
            # Wait for 60 seconds (simulating 1 minute of work)
            time.sleep(60) # Wait for a full minute
            
        except KeyboardInterrupt:
            print("\nAgent stopped by user. Final Focus Minutes:", FOCUS_MINUTES)
            break
        except Exception as e:
            print(f"An unexpected error occurred: {e}")
            time.sleep(5)