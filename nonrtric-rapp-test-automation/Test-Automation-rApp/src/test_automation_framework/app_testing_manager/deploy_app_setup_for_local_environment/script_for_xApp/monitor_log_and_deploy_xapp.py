import subprocess

# === Configurations ===
pod_prefix = "deployment-ricplt-a1mediator"  # Pod prefix
namespace = "ricplt"                         # Namespace
target_string = "key a1.policy_type.11113"   # Trigger keyword in logs
script_path = "./deployxApp.sh"              # Shell script path

# === Find Pod Name ===
get_pod_cmd = ["kubectl", "get", "pods", "-n", namespace, "-o", "jsonpath={.items[*].metadata.name}"]
result = subprocess.run(get_pod_cmd, capture_output=True, text=True)

if result.returncode != 0:
    print(f"❌ Failed to list pods: {result.stderr}")
    exit(1)

pods = result.stdout.strip().split()
matching_pods = [p for p in pods if p.startswith(pod_prefix)]

if not matching_pods:
    print(f"❌ No pod found with prefix '{pod_prefix}' in namespace '{namespace}'")
    exit(1)

pod_name = matching_pods[0]
print(f"🔍 Found pod: {pod_name}")

# === Start Listening to Logs ===
cmd = ["kubectl", "logs", "-f", "--tail=0", pod_name, "-n", namespace]
process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

print(f"📡 Listening to logs from pod '{pod_name}'...")

try:
    for line in process.stdout:
        line = line.strip()
        if target_string in line:
            print(f"✅ Target '{target_string}' detected in log line: {line}")
            print(f"🚀 Executing script: {script_path}")

            deploy_result = subprocess.run(["bash", script_path], text=True)

            if deploy_result.returncode == 0:
                print("✅ Script executed successfully.")
            else:
                print(f"❌ Script failed with return code {deploy_result.returncode}")

            process.terminate()
            break

except KeyboardInterrupt:
    print("👋 Log listener manually stopped.")
    process.terminate()
