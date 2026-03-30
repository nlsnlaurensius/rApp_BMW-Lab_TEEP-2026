# Test Automation rApp
## 📑 Table of Contents
- [ Project Structure](#-project-structure)
- [ System Architecture](#-system-architecture)
- [ MSC for main Workflow (VIAVI-Specific)](#-msc-for-main-workflow-viavi-specific)
- [ MSC for main1 Workflow (All Test Case Support)](#-msc-for-main1-workflow-all-test-case-support)
- [ TA rApp User Guide](#-ta-rapp-user-guide)
  - [ Rebuild & Deploy TA rApp](#-rebuild--deploy-ta-rapp)
  - [ Upload Test Specification](#-upload-test-specification-to-ta-rapp)
- [ Appendix](#-appendix)
## 📁 Project Structure

```plaintext
at-rapp/                             # Helm chart and application root
├── Chart.yaml                       # Helm chart metadata
├── Dockerfile                       # Container build instructions
├── templates/                       # Helm templates for deployment
├── values.yaml                      # Default Helm values
└── src/                             # Source code
    ├── main.py                      # Main entry point of the test automation rApp
    ├── config/                      # Configuration files (e.g., logger, test params)
    └── test_automation_framework/   # Core framework components
        ├── app_testing_manager/         # Test execution, KPI/report management, and scripts for automated xApp/rApp deployment
        ├── interoperability_validator/  # O1, A1, E2 interface validation
        ├── simulator_config_generator/  # UE/Cell/simulation scenario generator
        ├── simulator_controller/        # Simulator start/stop lifecycle manager
        └── test_spec_handler/           # TestSpec parsing, DB storage, TEIV generation
```
## System Architecture

![image](https://github.com/user-attachments/assets/33505074-5a29-48af-a0bc-7e9f2dc29d73)

## MSC for main Workflow (VIAVI-Specific Implementation)
**Description:**
The primary main function that manages the test automation workflow integrated with TME. It requires test specifications to be uploaded via the TME API and enforces RIC Test format compliance. This function is intended for standardized, controlled test execution in production-like environments.

<img width="2113" height="3264" alt="msc" src="https://github.com/user-attachments/assets/ea3a342a-9883-49ba-96c6-0e49a6afcaec" />

## MSC for main1 Workflow (All Test Case Support)
**Description:**
An alternative main function designed for flexible, local testing. It does NOT require test specifications to be uploaded through the TME API. Users can freely upload any JSON-format config files without being restricted to the RIC Test format. This approach provides greater flexibility for development and debugging, bypassing TME and RIC Test format limitations. Additionally, main1 uses if-else logic to handle different incoming test specifications differently based on their type.

<img width="486" height="808" alt="Untitled" src="https://github.com/user-attachments/assets/1aa257c4-c936-4b41-a8f8-121b7ba52edf" />

## TA rApp User Guide

This guide provides step-by-step instructions to rebuild and deploy the TA rApp, and to upload a test specification to it using curl. It covers:

- Cloning the repository and building the TA rApp image.

- Deploying the TA rApp via Helm.

- Finding the TA rApp service port.

- Uploading a test specification to the running TA rApp instance.

### 🔍 Rebuild & Deploy TA rApp
#### 0. Clone repository
```bash
sudo git clone https://github.com/bmw-ece-ntust/nonrtric-rapp-test-automation.git
# Example Output:
# Cloning into 'nonrtric-rapp-test-automation'...
# Username for 'https://github.com': joe
# Password for 'https://joe@github.com': 
# remote: Enumerating objects: 822, done.
# remote: Counting objects: 100% (148/148), done.
# remote: Compressing objects: 100% (112/112), done.
# remote: Total 822 (delta 62), reused 89 (delta 33), pack-reused 674 (from 1)
# Receiving objects: 100% (822/822), 2.15 MiB | 7.95 MiB/s, done.
# Resolving deltas: 100% (473/473), done.
```
#### 1. Remove existing TA rApp
```bash
sudo helm uninstall -n rapp ta-rapp
# Example Output:
# release "ta-rapp" uninstalled
```
#### 2. Navigate to TA rApp directory
```bash
cd nonrtric-rapp-test-automation/Test-Automation-rApp/
```
#### 3. Build TA rApp Docker image
```bash
sudo nerdctl build -t joechang1030/ta-rapp:1.0.0 .
# Example Output:
# [+] Building 12.0s (12/12) FINISHED
#  => [internal] load .dockerignore                             0.0s
#  => => transferring context: 2B                               0.0s
#  => [internal] load build definition from Dockerfile          0.0s
#  => => transferring dockerfile: 659B                          0.0s
#  => [internal] load metadata for docker.io/library/python:3.9  3.0s
#  => [auth] library/python:pull token for registry-1.docker.io 0.0s
#  => [1/6] FROM docker.io/library/python:3.9-slim@sha256:9141  0.1s
#  => => resolve docker.io/library/python:3.9-slim@sha256:9141  0.1s
#  => [internal] load build context                             0.1s
#  => => transferring context: 1.01MB                           0.1s
#  => CACHED [2/6] WORKDIR /app                                 0.0s
#  => CACHED [3/6] RUN apt-get update && apt-get install -y cu  0.0s
#  => CACHED [4/6] RUN pip install --no-cache-dir flask reques  0.0s
#  => CACHED [5/6] RUN pip install --no-cache-dir pandas reque  0.0s
#  => CACHED [6/6] COPY src/ .                                  0.0s
#  => exporting to docker image format                          8.5s
#  => => exporting layers                                       0.0s
#  => => exporting manifest sha256:d05d74c0c4f52d8c4c220cc1f49  0.0s
#  => => exporting config sha256:c52b373530d8a8dae4e70334639a9  0.0s
#  => => sending tarball                                        8.4s
# Loaded image: docker.io/joechang1030/ta-rapp:1.0.0
```
#### 4. Go back to repository root (Under nonrtric-rapp-test-automation)
```bash
cd ..
```
#### 5. Package Helm chart
```bash
sudo helm package Test-Automation-rApp/
# Example Output:
# Successfully packaged chart and saved it to: /home/ksmo/joe-AT/0818/nonrtric-rapp-test-automation/nonrtric-rapp-test-automation-0.1.0.tgz
```
#### 6. Install TA rApp using Helm
```bash
sudo helm install ta-rapp ./nonrtric-rapp-test-automation-0.1.0.tgz --namespace=rapp
# Example Output:
# NAME: ta-rapp
# LAST DEPLOYED: Sun Aug 17 21:22:21 2025
# NAMESPACE: rapp
# STATUS: deployed
# REVISION: 1
# NOTES:
# 1. Get the application URL by running these commands:
#   export NODE_PORT=$(kubectl get --namespace rapp -o jsonpath="{.spec.ports[0].nodePort}" services ta-rapp-nonrtric-rapp-test-automation)
#   export NODE_IP=$(kubectl get nodes --namespace rapp -o jsonpath="{.items[0].status.addresses[0].address}")
#   echo http://$NODE_IP:$NODE_PORT
```

### 🔍 Upload Test Specification to TA rApp   ([Test Spec Info](https://hackmd.io/@Joechanghong/Syg4Cmwllg))
1. List all services and find the TA rApp service Node port:
```bash
sudo kubectl get svc -A
# Example Output:
# NAMESPACE   NAME                                         TYPE       CLUSTER-IP      EXTERNAL-IP   PORT(S)           AGE
# rapp        ta-rapp-nonrtric-rapp-test-automation        NodePort   10.233.48.227   <none>        80:30082/TCP      21h
```


2. Upload your test specification JSON file:
```bash
cd nonrtric-rapp-test-automation/Test-Automation-rApp/src/config/viavi_config
# This directory contains Test Spec configuration files
sudo curl -X POST http://<NodeIP>:<NodePort>/upload_test_spec \
     -H "Content-Type: application/json" \
     -d @<test_spec_file.json>

# Example:
#    sudo curl -X POST http://192.168.8.121:30082/upload_test_spec \
#      -H "Content-Type: application/json" \
#      -d @test_spec.json

# Example Output:
# {"status":"test spec uploaded, simulation started"}
```

Replace placeholders:

- NodeIP: IP address of your Kubernetes node, e.g. 192.168.8.121

- NodePort: Port number from step 1, e.g. 30082

- test_spec_file.json: Your test specification file, e.g. [test_spec.json](https://drive.google.com/file/d/1r-yt_Ma_E2UEaHN-Ld1uqp3b5jJmB9hz/view?usp=sharing) [(Link)](https://drive.google.com/file/d/1r-yt_Ma_E2UEaHN-Ld1uqp3b5jJmB9hz/view?usp=sharing)

⚠️ Note: Your JSON file must contain the "test_type" field.
Example:
```bash
{"test_type": "test_case"}
```

## Appendix

### Check TA rApp Pod Status

```bash
sudo kubectl get pods -n rapp
# This command lists all Pods in the rapp namespace so you can verify that the TA rApp is running
# Example Output:
# NAME                                                     READY   STATUS    RESTARTS      AGE
# detection-pod                                            1/1     Running   1 (10d ago)   10d
# python-client                                            1/1     Running   1 (44d ago)   52d
# ta-rapp-nonrtric-rapp-test-automation-5497d6785d-qdvnh   1/1     Running   0             18m
```

### View TA rApp Logs
```bash
sudo kubectl logs -f -n rapp <pod-name>
# Replace <pod-name> with the name of your TA rApp Pod (from the previous kubectl get pods command).
```

### Delete A1 Policy 

```bash
sudo curl -s -X DELETE "http://192.168.8.111:32080/a1mediator/A1-P/v2/policytypes/20005"
# This command deletes the policy with ID 20005 from the A1 Mediator. Ensure that the A1 Mediator service is running and reachable at the given IP and port before executing.
```

### Automated Deployment of rApp/xApp
#### 1. rApp Deployment (in SMO Local Environment)

- 1.1. To automate the deployment of an rApp, execute the following script in the SMO local environment:
```bash
cd nonrtric-rapp-test-automation/Test-Automation-rApp/src/test_automation_framework/app_testing_manager/deploy_app_setup_for_local_environment
sudo python3 monitor_log_and_deploy_rapp.py
```

#### 2. xApp Deployment (in Near-RT RIC Local Environment)

- 2.1. Copy all scripts under:

```bash
nonrtric-rapp-test-automation/Test-Automation-rApp/src/test_automation_framework/app_testing_manager/deploy_app_setup_for_local_environment/script
```
to the Near-RT RIC into the same target directory
- 2.2. Log in to the Near-RT RIC and run:
```bash
sudo python3 monitor_log_and_deploy_xapp.py
# Note: Running monitor_log_and_deploy_xapp.py will automatically trigger deployxApp.sh, so you only need to execute the Python script.
```


