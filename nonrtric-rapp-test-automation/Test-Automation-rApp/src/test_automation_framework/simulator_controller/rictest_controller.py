import subprocess
import os
import requests
import json
import logging
from urllib.parse import urlparse

# --------------------------
# Logging configuration
# --------------------------
# Configure logging with INFO level
# INFO level messages and above will be shown (INFO, WARNING, ERROR, CRITICAL)
# Format includes timestamp, log level, and message
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

# --------------------------
# Load init.conf
# --------------------------
def load_init_conf(filename="init.conf"):
    """
    Input:
    - filename: Path to the init.conf file containing key=value pairs.

    Process:
    - Reads the file line by line.
    - Ignores empty lines and lines starting with '#'.
    - Parses key=value pairs and strips whitespace.

    Output:
    - Returns a dictionary of configuration keys and values (strings).
    """
    config = {}
    with open(filename, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue  # Skip empty or comment lines
            if "=" in line:
                key, val = line.split("=", 1)
                config[key.strip()] = val.strip()
    return config


# --------------------------
# Set RIC Test connection parameters
# --------------------------
# Load init.conf path relative to this script
base_dir = os.path.dirname(os.path.abspath(__file__))
conf_path = os.path.join(base_dir, "..", "..", "config", "init.conf")
conf_path = os.path.normpath(conf_path)
conf = load_init_conf(conf_path)

# Retrieve RIC Test IP and port; provide defaults if missing
RIC_TEST_IP = conf.get("RIC_TEST_IP", "192.168.8.28")
RIC_TEST_PORT = int(conf.get("RIC_TEST_PORT", 30000))
BASE_URL = f"http://{RIC_TEST_IP}:{RIC_TEST_PORT}"

# --------------------------
# Start RIC Test Simulation
# --------------------------
def start_rictest_simulation(config_filename="Updated_RIC_Test_Config", config_dir="config/viavi_config"):
    """
    Input:
    - config_filename: The filename of the RIC test config to send.
    - config_dir: Directory where the config file is located.

    Process:
    - Checks existence of the config file.
    - Uses subprocess to run curl and POST the config file to the RIC test endpoint.
    - Saves server response to 'response.json'.
    - Logs target system IP and port.
    - Logs any curl error output.

    Output:
    - Returns the HTTP status code of the POST request as a string.
    - Returns None if an error occurs or file not found.
    """
    config_path = os.path.join(config_dir, config_filename)

    if not os.path.exists(config_path):
        logger.error("Configuration file '%s' not found.", config_path)
        return None

    # Parse BASE_URL to get IP and port
    parsed_url = urlparse(BASE_URL)
    target_ip = parsed_url.hostname
    target_port = parsed_url.port
    logger.info("Sending simulation request to target system at %s:%s", target_ip, target_port)

    try:
        # Use subprocess to POST config using curl
        result = subprocess.run(
            ["curl", "-s", "-o", "response.json", "-w", "%{http_code}",
             "-X", "POST", f"{BASE_URL}/sba/tests/run",
             "-H", "accept: application/json", "-H", "Content-Type: application/json",
             "-d", f"@{config_path}"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        status_code = result.stdout.strip()

        # Log any curl errors
        if result.stderr:
            logger.error("Curl error output: %s", result.stderr)

        logger.info("Simulation request returned HTTP status: %s", status_code)
        return status_code

    except Exception as e:
        logger.exception("Failed to send simulation request")
        return None

# --------------------------
# Stop RIC Test Simulation
# --------------------------
def stop_rictest_simulation():
    """
    Input:
    - No parameters; reads 'response.json' in current directory.

    Process:
    - Opens 'response.json' to extract 'id' (test ID).
    - Sends DELETE request to RIC Test endpoint to stop simulation with that test ID.
    - Handles missing file or missing 'id' gracefully.

    Output:
    - Returns a message string indicating success or failure of stopping the test.
    - Logs errors if exceptions occur.
    """
    try:
        json_path = os.path.join(os.getcwd(), "response.json")

        # Load response.json to get test ID
        with open(json_path, 'r') as f:
            data = json.load(f)

        test_id = data.get("id")
        if not test_id:
            logger.warning("'id' not found in JSON.")
            return "⚠️ 'id' not found in JSON."

        # Send DELETE request to stop the simulation
        url = f"{BASE_URL}/sba/tests/status/{test_id}"
        r = requests.delete(url)

        if r.ok:
            logger.info("Stopped RIC Test Simulation with Test ID: %s", test_id)
            return f"Stopping RIC Test Simulation with Test ID: {test_id} - Stopped"
        else:
            logger.error("Failed to stop simulation. HTTP status: %s", r.status_code)
            return f"Stopping RIC Test Simulation with Test ID: {test_id} - Failed ({r.status_code})"

    except Exception as e:
        logger.exception("Error stopping RIC Test Simulation")
        return f"❌ Error: {e}"
