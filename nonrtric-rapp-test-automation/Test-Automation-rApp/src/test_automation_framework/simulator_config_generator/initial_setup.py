import os
import json

# ==== Input/Output Explanation ====
# Input:
# 1. './config/init.conf' - Plain text config file with key=value pairs (e.g., IP addresses, ports, flags).
# 2. './config/RIC_Test_Config' - JSON config file containing "config" with "O1" and "E2 Test" sections.
#
# Output:
# 1. Overwrites './config/RIC_Test_Config' JSON file by updating:
#    - O1 section: enable_o1 flag, VES Collector URLs, frequency, and granularity.
#    - E2 Test section: RIC_address field.
# 2. Prints updated values to console for verification.
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))      # simulator_config_generator
BASE_DIR = os.path.abspath(os.path.join(CURRENT_DIR, '..', '..'))  # src

CONF_PATH = os.path.join(BASE_DIR, 'config', 'init.conf')
JSON_FILE = os.path.join(BASE_DIR, 'config','viavi_config','RIC_Test_Config')  

def parse_conf(file_path):
    """
    Parse the init.conf file.
    Input: path to init.conf file.
    Output: dictionary of key-value configuration parameters.
    - Reads lines with key=value format.
    - Skips empty lines and lines starting with '#'.
    - Removes inline comments after '#'.
    """
    conf = {}
    with open(file_path, 'r') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                # Skip empty lines and full-line comments
                continue
            if '#' in line:
                # Remove inline comments after '#'
                line = line.split('#', 1)[0].strip()
            if '=' in line:
                # Split key and value, strip whitespace and quotes
                key, val = line.split('=', 1)
                conf[key.strip()] = val.strip().strip('"')
    return conf

def update_o1_e2_sections(conf_dict, json_file):
    """
    Update O1 and E2 Test sections of the JSON config file.
    Input: 
      - conf_dict: dict with config parameters from init.conf
      - json_file: path to JSON config file to update
    Output: 
      - Updates and overwrites the JSON config file with new O1 and E2 values.
      - Prints updated values to console.
    """
    with open(json_file, 'r') as f:
        data = json.load(f)

    config = data.get("config", {})

    # Update O1 section if present
    if "O1" in config:
        o1 = config["O1"]

        # Update enable_o1 flag (boolean)
        if "enable_o1" in conf_dict:
            enable_o1_val = conf_dict["enable_o1"].lower() == 'true'
            o1["enable_o1"] = enable_o1_val
            print(f'Setting O1 enable_o1 to: {enable_o1_val}')

        # Update VES Collector URLs based on SMO_IP and VES_Collector_PORT
        if "SMO_IP" in conf_dict and "VES_Collector_PORT" in conf_dict:
            ip = conf_dict["SMO_IP"]
            port = conf_dict["VES_Collector_PORT"]
            url = f"http://{ip}:{port}/eventListener/v7"
            o1["ves_collector"]["ves_address"] = url
            o1["ves_collector"]["ves_notification"] = url
            print(f'Setting O1 ves_collector URLs to: {url}')

        # Update VES Collector frequency (integer)
        if "VES_Collector_Frequency" in conf_dict:
            freq_val = int(conf_dict["VES_Collector_Frequency"])
            o1["ves_collector"]["frequency"] = freq_val
            print(f'Setting VES Collector frequency to: {freq_val}')

        # Update VES Collector granularity (integer)
        if "VES_Collector_Granularity" in conf_dict:
            gran_val = int(conf_dict["VES_Collector_Granularity"])
            o1["ves_collector"]["granularity"] = gran_val
            print(f'Setting VES Collector granularity to: {gran_val}')


    # Update E2 Test section if present
    if "E2 Test" in config:
        e2 = config["E2 Test"]
        topology = e2.get("topology", {})

        # Compose RIC_address using Near_RT_RIC_IP and E2_Mgr_NODEPORT
        if "Near_RT_RIC_IP" in conf_dict and "E2_Mgr_NODEPORT" in conf_dict:
            ip = conf_dict["Near_RT_RIC_IP"]
            port = conf_dict["E2_Mgr_NODEPORT"]
            topology["RIC_address"] = f"{ip}:{port}"
            print(f'Setting E2 Test RIC_address to: {ip}:{port}')
        e2["topology"] = topology

    # Write updated JSON config back to file with indentation
    data["config"] = config
    with open(json_file, 'w') as f:
        json.dump(data, f, indent=2)

def initialize_config():
    """
    Main initialization process:
    1. Parse init.conf to get configuration parameters.
    2. Update O1 and E2 Test sections in JSON config file.
    3. Print confirmation messages.
    """
    conf = parse_conf(CONF_PATH)
    update_o1_e2_sections(conf, JSON_FILE)
    print(f'Updated O1 and E2 Test sections in: {JSON_FILE}')
