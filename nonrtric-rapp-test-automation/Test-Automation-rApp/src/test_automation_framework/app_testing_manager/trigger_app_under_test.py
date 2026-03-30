import subprocess
import os
import json
import requests

def load_init_conf(filename):
    """
    Load key-value pairs from the init.conf file.

    Input:
    - filename: path to the init.conf configuration file.

    Output:
    - config: dictionary of configuration keys and values.
    """
    config = {}
    with open(filename, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                # Skip empty lines and comments
                continue
            if "=" in line:
                key, val = line.split("=", 1)
                config[key.strip()] = val.strip()
    return config

def deploy_xapp(xapp_list):
    """
    Deploy multiple xApps by modifying the JSON payload to include all apps,
    then send one PUT request to the A1 Mediator service,
    then immediately delete the policy type to clean up.

    Args:
        xapp_list (list of str): List of xApp names to deploy together.
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    conf_path = os.path.normpath(os.path.join(base_dir, "..", "..", "config", "init.conf"))
    conf = load_init_conf(conf_path)

    near_rt_ric_ip = conf.get("Near_RT_RIC_IP")
    a1_mediator_port = conf.get("A1_Mediator_PORT")

    if not near_rt_ric_ip or not a1_mediator_port:
        print("❌ Missing Near_RT_RIC_IP or A1_Mediator_PORT in init.conf")
        return

    json_path = os.path.join(base_dir, "policy-type-deploy.json")

    # Create JSON payload including all xApps in 'additionalProperties'
    policy_json = {
        "name": "Deploy_policy",
        "description": "Deploy xApp",
        "policy_type_id": 11113,
        "create_schema": {
            "$schema": "http://json-schema.org/draft-07/schema#",
            "title": "Deploy_policy",
            "description": "Deploy_policy type",
            "type": "object",
            "properties": {
                "UEID": {
                    "type": "string"
                }
            },
            "additionalProperties": xapp_list
        }
    }

    try:
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(policy_json, f, indent=2, ensure_ascii=False)
        print(f"✅ Updated policy-type-deploy.json with apps: {xapp_list}")
    except Exception as e:
        print(f"❌ Failed to write JSON file: {e}")
        return

    url = f"http://{near_rt_ric_ip}:{a1_mediator_port}/a1mediator/A1-P/v2/policytypes/11113"
    
    # Deploy policy via curl PUT
    curl_cmd = [
        "curl", "-v", "-X", "PUT",
        url,
        "-H", "accept: application/json",
        "-H", "Content-Type: application/json",
        f"-d@{json_path}"
    ]

    try:
        print(f"🚀 Deploying xApps {xapp_list} via A1 Policy...")
        result = subprocess.run(curl_cmd, text=True)
        if result.returncode == 0:
            print("✅ xApps deployment request sent successfully.")
        else:
            print(f"❌ Deployment request failed with exit code {result.returncode}.")
            return
    except Exception as e:
        print(f"❌ Exception occurred during deployment: {e}")
        return

    # Immediately delete the policy type
    print("🗑️ Deleting policy type 11113...")
    try:
        response = requests.delete(url)
        if response.status_code in (200, 204):
            print("✅ Policy type deleted successfully.")
        else:
            print(f"❌ Failed to delete policy type. Status: {response.status_code}, Response: {response.text}")
    except Exception as e:
        print(f"❌ Exception occurred during policy deletion: {e}")
