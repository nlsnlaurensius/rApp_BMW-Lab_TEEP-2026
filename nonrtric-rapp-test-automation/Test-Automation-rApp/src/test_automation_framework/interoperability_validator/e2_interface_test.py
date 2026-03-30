import os
import json
import requests
import time

def load_init_conf(filename):
    """
    Load configuration from a simple key=value text file.

    Input:
    - filename: path to configuration file (init.conf)

    Output:
    - Dictionary containing configuration key-value pairs

    Behavior:
    - Ignores empty lines and comment lines starting with '#'
    - Parses lines with format key=value
    - Strips whitespace and surrounding quotes from values
    """
    config = {}
    with open(filename, "r") as f:
        for line in f:
            line = line.strip()
            # Skip empty lines and comment lines
            if not line or line.startswith("#"):
                continue
            # Parse lines with key=value format
            if "=" in line:
                key, val = line.split("=", 1)
                # Strip whitespace and surrounding quotes from value
                config[key.strip()] = val.strip().strip('"')
    return config

def test_e2_interface():
    """
    Perform E2 interface connectivity test by querying gNB connection states.

    Input:
    - Reads Near_RT_RIC_IP and E2_Mgr_NODEPORT from init.conf (with default fallbacks)
    - Sends HTTP GET request to query gNB states

    Output:
    - Prints each gNB name and connection status
    - Prints pass/fail test result report to stdout
    - Returns True if at least one gNB is CONNECTED; False otherwise
    """
    # Determine the path of the configuration file relative to this script
    base_dir = os.path.dirname(os.path.abspath(__file__))
    conf_path = os.path.normpath(os.path.join(base_dir, "..", "..", "config", "init.conf"))
    
    # Load configuration from init.conf file
    conf = load_init_conf(conf_path)

    # Retrieve RIC IP and E2 Manager port with default fallback values
    near_rt_ric_ip = conf.get("Near_RT_RIC_IP", "192.168.8.111")
    e2_mgr_nodeport = conf.get("E2_Mgr_NODEPORT", "30007")

    # Construct the URL to query the gNB connection states
    url = f"http://{near_rt_ric_ip}:{e2_mgr_nodeport}/v1/nodeb/states"
    
    test_name = "E2 Interface Connectivity Test"
    print("="*60)
    print(f"TEST START: {test_name}")
    print("-"*60)

    try:
        # Send HTTP GET request to the URL with a timeout of 10 seconds
        response = requests.get(url, timeout=10)

        # Check if HTTP response status is OK (200)
        if response.status_code != 200:
            print(f"[FAIL] HTTP request failed with status code: {response.status_code}")
            print_report(test_name, passed=False)
            return False

        # Parse JSON response containing list of gNBs and their connection status
        gnb_list = response.json()

        # Warn if the response contains no gNB entries
        if not gnb_list:
            print("[WARN] No gNB entries found in the response.")

        # Filter gNBs that are currently connected
        connected_gnbs = [gnb for gnb in gnb_list if gnb.get("connectionStatus") == "CONNECTED"]

        # Print each gNB's name and connection status
        for gnb in gnb_list:
            name = gnb.get("inventoryName", "Unknown")
            status = gnb.get("connectionStatus", "UNKNOWN")
            print(f" - gNB Name: {name:30} | Status: {status}")

        # Evaluate and print test result based on connection status
        if connected_gnbs:
            print(f"\n[PASS] At least one gNB is CONNECTED. Total connected: {len(connected_gnbs)}")
            print_report(test_name, passed=True)
            time.sleep(5)
            return True
        else:
            print("\n[FAIL] No gNBs are in CONNECTED status.")
            print_report(test_name, passed=False)
            return False

    except requests.exceptions.RequestException as e:
        # Handle network or HTTP errors
        print(f"[ERROR] HTTP request exception: {e}")
        print_report(test_name, passed=False)
        return False

    except ValueError:
        # Handle JSON parsing errors
        print("[ERROR] Failed to parse JSON response.")
        print_report(test_name, passed=False)
        return False

def print_report(test_name, passed):
    """
    Print formatted test report result.

    Input:
    - test_name: name of the test as a string
    - passed: boolean, True if test passed, False otherwise

    Output:
    - Prints pass/fail report to stdout
    """
    print("-"*60)
    if passed:
        print(f"RESULT: {test_name} => PASSED ✅")
    else:
        print(f"RESULT: {test_name} => FAILED ❌")
    print("="*60)
