"""
This script should be run on your **SMO machine** (not inside any container).

❗ IMPORTANT:
Make sure this script is always running in the background if you want rApp auto-deployment to work.

📌 This script monitors logs from at-rapp pods in the 'rapp' namespace.
    - If the log line contains any rApp name from the predefined list, it triggers a Helm install for that rApp.

💡 Design benefits:
    - Automatically installs multiple rApps when their deployment log appears.
    - Resilient to pod restarts (watches for new pods and reconnects).
    - Uses threads for concurrent non-blocking monitoring of multiple pods.
    - Prevents repeated Helm install for the same app by tracking deployment status.
"""

import subprocess
import threading
import time

# === Configurations ===

# The prefix used to identify relevant pods
pod_prefix = "ta-rapp"

# The Kubernetes namespace where the pods reside
namespace = "rapp"

# Dictionary mapping rApp names to their Helm install commands
rapp_helm_commands = {
    "es-rapp-noml": ["sudo", "helm", "install", "es-rapp-noml", "./es-rapp-noml-0.1.0.tgz", "--namespace=nonrtric"],
    "ho-xapp": ["sudo", "helm", "install", "ho-xapp", "./ho-xapp-0.1.0.tgz", "--namespace=nonrtric"],
    "kpimon-go-xapp": ["sudo", "helm", "install", "kpimon-go-xapp", "./kpimon-go-xapp-0.1.0.tgz", "--namespace=nonrtric"],
    # Add other apps here as needed
}

# Keep track of which rApps have been successfully deployed to avoid repeated installations
deployed_rapps = set()

# A dictionary to keep track of currently monitored pods and their log processes
monitored_pods = {}

def monitor_pod_logs(pod_name):
    """
    Monitor logs of a specific pod in real-time.
    When a log line contains any rApp name from rapp_helm_commands,
    triggers the corresponding Helm install if not already deployed.
    """
    print(f" Start listening logs from '{pod_name}'...")

    # Start streaming logs with 'kubectl logs -f' from the given pod
    cmd = ["kubectl", "logs", "-f", "--tail=100", pod_name, "-n", namespace]
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    # Save the process in the monitored_pods dictionary
    monitored_pods[pod_name] = process

    try:
        for line in process.stdout:
            line = line.strip()
            # Check if any rApp name appears in the log line
            for rapp_name, helm_cmd in rapp_helm_commands.items():
                if rapp_name in line:
                    # If this rApp has already been deployed, skip deployment
                    if rapp_name in deployed_rapps:
                        print(f" [{pod_name}] Deployment trigger for '{rapp_name}' detected but already deployed. Skipping.")
                        break
                    print(f" [{pod_name}] Detected deployment trigger for '{rapp_name}': {line}")
                    print(" Running Helm install...")
                    helm_result = subprocess.run(helm_cmd, text=True)
                    if helm_result.returncode == 0:
                        print(f" Helm install for '{rapp_name}' succeeded.")
                        deployed_rapps.add(rapp_name)  # Mark as deployed
                    else:
                        print(f" Helm install for '{rapp_name}' failed with code {helm_result.returncode}")
                    break  # Avoid multiple deployments triggered by the same line

    except Exception as e:
        print(f" Log monitor error in {pod_name}: {e}")
    finally:
        print(f" Log listener for {pod_name} stopped.")
        monitored_pods.pop(pod_name, None)

def pod_watcher_loop():
    """
    Main loop that continuously watches for pods with the specified prefix in the namespace.
    Starts log monitoring threads for new pods and terminates monitoring for pods that disappear.
    """
    print(" Pod watcher started. Monitoring forever...")

    while True:
        try:
            # Get all pod names in the target namespace
            get_pod_cmd = [
                "kubectl", "get", "pods", "-n", namespace,
                "-o", "jsonpath={.items[*].metadata.name}"
            ]
            result = subprocess.run(get_pod_cmd, capture_output=True, text=True)

            if result.returncode == 0:
                pods = result.stdout.strip().split()

                # Filter pods matching the prefix
                matching_pods = [p for p in pods if p.startswith(pod_prefix)]

                # Start monitoring new pods
                for pod in matching_pods:
                    if pod not in monitored_pods:
                        t = threading.Thread(target=monitor_pod_logs, args=(pod,))
                        t.daemon = True
                        t.start()

                # Stop monitoring pods that no longer exist
                for pod in list(monitored_pods.keys()):
                    if pod not in matching_pods:
                        print(f"🧹 Pod '{pod}' no longer exists. Killing its log monitor.")
                        monitored_pods[pod].terminate()
                        monitored_pods.pop(pod)

            else:
                print(f"❌ Failed to get pods: {result.stderr}")

        except Exception as e:
            print(f"❌ Pod watcher loop error: {e}")

        # Poll interval before next check
        time.sleep(10)

if __name__ == "__main__":
    try:
        pod_watcher_loop()
    except KeyboardInterrupt:
        print("\n Exiting. Terminating all log monitors.")
        for proc in monitored_pods.values():
            proc.terminate()
