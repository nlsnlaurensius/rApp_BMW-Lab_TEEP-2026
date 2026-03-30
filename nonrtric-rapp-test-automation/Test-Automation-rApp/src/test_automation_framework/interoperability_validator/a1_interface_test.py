import os
import json
import requests
import time
import logging

logger = logging.getLogger(__name__)

def load_init_conf(filename):
    """
    Load configuration key-value pairs from a simple init.conf file.

    Input:
    - filename: path to the init.conf file

    Output:
    - config: dictionary of config keys and values

    Behavior:
    - Ignores empty lines and lines starting with '#'
    - Strips inline comments after values (anything after '#')
    - Strips surrounding quotes from values
    - Logs error if file not found and returns empty dict
    """
    config = {}
    try:
        with open(filename, "r") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, val = line.split("=", 1)
                    # Remove inline comments in val
                    val = val.split("#", 1)[0].strip()
                    config[key.strip()] = val.strip().strip('"')
    except FileNotFoundError:
        logger.error(f"[ERROR] init.conf not found at: {filename}")
    return config

def test_a1_interface():
    """
    Perform A1 interface connectivity test by uploading and deleting a policy type.

    Input:
    - Reads Near_RT_RIC_IP and A1_Mediator_PORT from init.conf (with defaults if missing)
    - Reads JSON payload from local 'a1-policy-type.json'

    Output:
    - Sends HTTP PUT request to upload a policy type to A1 Mediator
    - Sends HTTP DELETE request to delete the policy type
    - Prints test progress and results to stdout
    - Returns True if both upload and delete succeed, otherwise False
    """
    test_name = "A1 Interface Connectivity Test"

    # Load configuration from init.conf
    base_dir = os.path.dirname(os.path.abspath(__file__))
    conf_path = os.path.normpath(os.path.join(base_dir, "..", "..", "config", "init.conf"))
    conf = load_init_conf(conf_path)

    # Get IP and port from config, fallback to defaults if missing
    ric_ip = conf.get("Near_RT_RIC_IP", "192.168.8.111")
    a1_port = conf.get("A1_Mediator_PORT", "32080")

    # Construct the base URL dynamically for the test policy type
    base_url = f"http://{ric_ip}:{a1_port}/a1mediator/A1-P/v2/policytypes/20005"

    headers = {
        "accept": "application/json",
        "Content-Type": "application/json"
    }

    current_dir = os.path.dirname(os.path.abspath(__file__))
    json_path = os.path.join(current_dir, "a1-policy-type.json")

    print("="*60)
    print(f"TEST START: {test_name}")
    print("-"*60)

    try:
        with open(json_path, "r") as f:
            payload = json.load(f)
    except FileNotFoundError:
        print(f"[ERROR] File '{json_path}' not found.")
        print_report(test_name, passed=False)
        return False

    try:
        # Upload policy type via PUT request
        put_response = requests.put(base_url, headers=headers, json=payload)

        if put_response.status_code == 201:
            print("[PASS] Upload successful: Policy Type created.")
            time.sleep(5)
            # Delete policy type to clean up
            delete_response = requests.delete(base_url)
            if delete_response.status_code in [200, 204]:
                print("[PASS] Deletion successful: Policy Type deleted.")
                print_report(test_name, passed=True)
                return True
            else:
                print(f"[FAIL] Deletion failed. Status code: {delete_response.status_code}")
                print(f"Response body: {delete_response.text}")
        else:
            print(f"[FAIL] Upload failed. Status code: {put_response.status_code}")
            print(f"Response body: {put_response.text}")

    except requests.exceptions.RequestException as e:
        print(f"[ERROR] Request failed: {e}")

    print_report(test_name, passed=False)
    return False

def print_report(test_name, passed):
    """
    Print a formatted test result report to stdout.

    Input:
    - test_name: string, the name of the test
    - passed: boolean, True if test passed, False otherwise

    Output:
    - Prints test result summary to stdout
    """
    print("-"*60)
    if passed:
        print(f"RESULT: {test_name} => PASSED ✅")
    else:
        print(f"RESULT: {test_name} => FAILED ❌")
    print("="*60)
