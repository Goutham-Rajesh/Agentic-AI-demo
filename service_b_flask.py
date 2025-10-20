from flask import Flask, jsonify
import requests
import logging
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

logging.basicConfig(
    filename="service_b.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

SERVICE_A_URL = "http://127.0.0.1:8001/data"

@app.route("/process")
def process():
    """
    Calls Service A. Fails if A fails.
    """
    logging.info("Calling Service A...")
    try:
        res = requests.get(SERVICE_A_URL, timeout=3)
        if res.status_code != 200:
            logging.error(f"Service A failed with {res.status_code}")
            return jsonify({"error": f"Service A failure ({res.status_code})"}), res.status_code
        data = res.json()
        result = {"processed_value": data["value"] * 2, "from": "Service B"}
        logging.info(f"Processed successfully: {result}")
        return jsonify(result)
    except Exception as e:
        logging.error(f"Service B exception: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8002)