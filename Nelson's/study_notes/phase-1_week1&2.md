# Study Notes #1

**Name:** Nelson Laurensius  
**Topic:** Automatic WiFi/ns-3 Simulation using TA rApp  
**Period:** March 13 – March 30, 2026  

---

## 1. What I Did

- Gained access to the three repositories:
  - `nonrtric-rapp-test-automation` (TA rApp)
  - `nonrtric-rapp-energysaving` (ES rApp)
  - `HO-xApp` (Handover xApp)
- Duplicated all three repositories to my personal GitHub account for independent study
- Read the README files and explored the folder structure of each repository
- Studied the main source code of each application:
  - `main.py` of TA rApp and ES rApp
  - `ts_xapp.cpp` of HO-xApp
- Studied the O-RAN architecture concepts: SMO, Non-RT RIC, Near-RT RIC, and gNB
- Learned the deployment workflow for rApps using Docker and Helm on Kubernetes
- Created a structured study plan covering all phases of the online internship (March–June 2026)

---

## 2. What I Learned

### O-RAN Architecture
The O-RAN architecture separates network intelligence into two control loops:
- **Non-RT RIC** (hosted inside SMO): manages rApps with a control loop > 1 second. Communicates with Near-RT RIC via the **A1 interface** to send policies and enrichment information.
- **Near-RT RIC**: manages xApps with a control loop between 10 ms and 1 second. Communicates directly with gNBs via the **E2 interface**.
- **SMO** communicates with gNBs via the **O1 interface** for configuration and performance data collection.

### TA rApp (Test Automation)
- A Python/Flask-based rApp that automates the testing of O-RAN components
- Accepts a test specification (JSON) via a REST API (`POST /upload_test_spec`)
- Runs two simulation phases: one without active apps (baseline) and one with apps deployed, then compares KPI results
- Internally structured into five sub-frameworks: `simulator_config_generator`, `simulator_controller`, `interoperability_validator`, `app_testing_manager`, and `test_spec_handler`
- Uses threading so simulations run in the background without blocking the API

### ES rApp (Energy Saving)
- A Python-based rApp that implements an energy saving algorithm
- Every minute, it reads KPI data from a database and sends it to an ML rApp for throughput prediction
- If the predicted throughput for a cell falls below a threshold (< 0.04), it sends an A1 policy and turns off the cell via **NETCONF**
- Key KPI parameters used (as defined in 3GPP TS 28.552):
  - `DRB_UEThpDl` - average downlink throughput (§5.1.1.3.1)
  - `PEE.AvgPower` - average power consumed (§5.1.1.19.2.1)
  - `RRU_PrbTotDl` - total DL PRB usage (§5.1.1.2.1)
  - `RRC.ConnMean` - average number of RRC connections

### HO-xApp (Handover / Traffic Steering)
- A C++ xApp deployed on the Near-RT RIC
- Uses **RMR (RIC Message Router)** for inter-component messaging
- Reads network data from **SDL (Shared Data Layer)**
- Implements a traffic steering algorithm that selects the optimal cell for each UE and sends handover commands via the A1/E2 interface

### rApp Deployment
- rApps are packaged as **Docker images** (all dependencies included) and deployed to Kubernetes using **Helm charts**
- Each repository contains a `Dockerfile` and a Helm chart directory (`Chart.yaml`, `values.yaml`, `templates/`)
- Deployment command: `helm install <app-name> <chart>.tgz --namespace=rapp`

---

## 3. Challenges

- Most of the Non-RT RIC and rApp concepts are new to me

---

## 4. Plan for Next 2 Weeks (Mar 31 – Apr 13)

- Begin Phase 2: identify and list all parameters used across the three repositories
- Map each parameter to its definition in **3GPP TS 28.552**
- Look for corresponding O-RAN references (O-RAN.WG2, O-RAN.WG10) where applicable
- Start drafting the 3GPP-compliant parameters table (spreadsheet format)
- Begin reading 3GPP TS 28.552 (v17.6.0) for parameter definitions

---

## References

[1] O-RAN Software Community, “O-RAN SC Non-RT RIC Documentation,” O-RAN SC Docs. [Online]. Available: https://docs.o-ran-sc.org/projects/o-ran-sc-nonrtric/en/latest/. [Accessed 30 Mar 2026].

[2] bmw-ece-ntust, “HO-xApp,” GitHub Repository. [Online]. Available: https://github.com/bmw-ece-ntust/HO-xApp. [Accessed 30 Mar 2026].

[3] bmw-ece-ntust, “nonrtric-rapp-test-automation,” GitHub Repository. [Online]. Available: https://github.com/bmw-ece-ntust/nonrtric-rapp-test-automation. [Accessed 30 Mar 2026].

[4] bmw-ece-ntust, “nonrtric-rapp-energysaving,” GitHub Repository. [Online]. Available: https://github.com/bmw-ece-ntust/nonrtric-rapp-energysaving. [Accessed 30 Mar 2026].
