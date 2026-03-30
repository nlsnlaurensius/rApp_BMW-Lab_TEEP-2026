import requests
from datetime import datetime

def trigger_ns3_execute():
    # get current time, transfer format to ISO 8601
    current_time = datetime.now().strftime('%Y-%m-%dT%H:%M:%S')

    # JSON payload
    payload = {"time": current_time}

    # target URL
    execute_url = "http://192.168.8.98:5000/execute"

    # Sending POST request
    response = requests.post(execute_url, json=payload, headers={"Content-Type": "application/json"})

    # show result
    print(f"Sent time: {current_time}")
    print(f"Status Code: {response.status_code}")
    print(f"Response Text: {response.text}")

