from flask import Flask, jsonify, Response
import random
import time
import logging
import os

app = Flask(__name__)

# Configure logging
logging.basicConfig(
    filename="service_a.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

@app.route("/data")
def get_data():
    """
    Randomly fail with HTTP 500 or return a random value.
    """
    time.sleep(0.5)
    if random.random() < 0.3:
        logging.error("500 ERROR: Simulated internal server error. Service will shut down.")
        os._exit(1)
    value = random.randint(1, 100)
    logging.info(f"200 OK: Returned value={value}")
    return jsonify({"value": value})

@app.route("/restart", methods=["POST"])
def restart():
    """
    Dummy restart endpoint.
    """
    logging.info("Service A restarted successfully (dummy).")
    return jsonify({"message": "Service A restarted"})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8001,use_reloader=False)