import os
import json
import logging

logger = logging.getLogger(__name__)

def get_interfaces_under_test():
    """
    Reads the test_spec.json file and returns a list of interface names in lowercase.

    Input:
    - Reads 'test_spec.json' from the '../../config/' directory relative to this script.

    Output:
    - Returns a list of interface names as lowercase strings.
    - If the file cannot be read or the key is missing, returns an empty list.
    - Logs info or error messages about the interfaces found or any file reading issues.
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))  # Current script directory
    config_dir = os.path.abspath(os.path.join(current_dir, "..", "..", "config","viavi_config"))
    json_path = os.path.join(config_dir, "test_spec.json")

    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        logger.info(f"[ERROR] Failed to read test_spec.json at {json_path}: {e}")
        return []

    interfaces = data.get("testMetadata", {}).get("interfaceUnderTest", [])
    interface_names = [iface.lower() for iface in interfaces]

    logger.info(f"[INFO] Interfaces under test: {', '.join(interface_names) if interface_names else 'None found'}")
    return interface_names


def get_ricapps_under_test():
    """
    Reads the test_spec.json file and returns a list of RIC app names in lowercase.

    Input:
    - Reads 'test_spec.json' from the '../../config/' directory relative to this script.

    Output:
    - Returns a list of RIC app names as lowercase strings.
    - If the file cannot be read or the key is missing, returns an empty list.
    - Logs info or error messages about the RIC apps found or any file reading issues.
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))  # Current script directory
    config_dir = os.path.abspath(os.path.join(current_dir, "..", "..", "config","viavi_config"))
    json_path = os.path.join(config_dir, "test_spec.json")

    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        logger.info(f"[ERROR] Failed to read test_spec.json at {json_path}: {e}")
        return []

    ricapps = data.get("testMetadata", {}).get("ricappUnderTest", [])
    ricapp_names = [app.lower() for app in ricapps]

    logger.info(f"[INFO] RIC apps under test: {', '.join(ricapp_names) if ricapp_names else 'None found'}")
    return ricapp_names