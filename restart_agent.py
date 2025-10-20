# agent_gemini.py
import os
import time
import re
import subprocess
import socket
from pathlib import Path
import requests
from datetime import datetime

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import Tool, initialize_agent, AgentType

# --- Configuration (hardcoded key, for demo) ---
GOOGLE_API_KEY = "AIzaSyCeg3vo1SDIF3uPMoj-NHIrRvBlRxd9Y8E"
GEMINI_MODEL = "gemini-2.5-flash"  # or a suitable variant
# The log path that Service A uses
LOG_PATH = Path("service_a.log")
# The script filename (or command) to restart Service A
SERVICE_A_SCRIPT = "service_a_flask.py"
# The URL to test whether Service A is alive
SERVICE_A_DATA_URL = "http://127.0.0.1:8001/data"
COOLDOWN_SECONDS = 10

# --- Initialize Gemini LLM via LangChain ---
llm = ChatGoogleGenerativeAI(
    model=GEMINI_MODEL,
    google_api_key=GOOGLE_API_KEY,
    temperature=0.0,
    max_retries=2
)

def is_port_open(host="127.0.0.1", port=8001):
    """Check if port is accepting connections."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex((host, port)) == 0

def is_service_alive():
    """Ping Service A's /data endpoint to verify health."""
    try:
        resp = requests.get(SERVICE_A_DATA_URL, timeout=2)
        return resp.status_code == 200
    except Exception:
        return False

def restart_service(_: str = "") -> str:
    """Restart Service A process safely."""
    try:
        subprocess.Popen(["python", SERVICE_A_SCRIPT])
        msg = f"[{datetime.now().strftime('%H:%M:%S')}] Restarted Service A via subprocess"
        print(msg)
        return msg
    except Exception as e:
        msg = f"Failed to restart Service A: {e}"
        print(msg)
        return msg

# LangChain Tool
restart_tool = Tool(
    name="restart_service_a",
    func=restart_service,
    description="Restart Service A if it's confirmed down or unresponsive."
)

# Agent initialization
agent = initialize_agent(
    tools=[restart_tool],
    llm=llm,
    agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
    verbose=True
)

# --- Main logic ---

def tail_and_monitor():
    """Tail Service A log file and act intelligently on new errors."""
    if not LOG_PATH.exists():
        open(LOG_PATH, "w").close()

    print(f"🕵️ Agent watching logs at: {LOG_PATH}")
    last_size = 0
    last_restart = 0

    while True:
        curr_size = os.path.getsize(LOG_PATH)
        if curr_size > last_size:
            with open(LOG_PATH, "r") as f:
                f.seek(last_size)
                new_lines = f.read().splitlines()
            last_size = curr_size

            for line in new_lines:
                print("LOG:", line)

                # Detect critical error
                if re.search(r"500|CRITICAL|ERROR|fail|exception", line, re.IGNORECASE):
                    alive = is_service_alive()
                    port_open = is_port_open()

                    print(f"→ Health check: alive={alive}, port_open={port_open}")

                    # Only restart if service is actually down and cooldown passed
                    if (not alive or not port_open) and (time.time() - last_restart > COOLDOWN_SECONDS):
                        prompt = (
                            f"Service A logged this line: '{line}'.\n"
                            f"alive={alive}, port_open={port_open}.\n"
                            f"If this means Service A crashed or is unreachable, restart it using the tool."
                        )
                        try:
                            result = agent.run(prompt)
                            print("Agent decision:", result)
                            last_restart = time.time()
                        except Exception as e:
                            print("Agent error:", e)
                    else:
                        print("🟡 Ignored — Service still alive or cooldown active.")
        time.sleep(3)

if __name__ == "__main__":
    tail_and_monitor()