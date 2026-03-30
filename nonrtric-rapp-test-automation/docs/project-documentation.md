# Project Documentation — Test Automation rApp (TA rApp)

## Table of Contents

Tip: Auto-generate a TOC in VS Code using the “Markdown All in One” extension.

- [Introduction](#introduction)
- [Execution Status](#execution-status)
- [Minimum Requirements](#minimum-requirements)
- [System Architecture](#system-architecture)
  - [Software Requirements and Versions](#software-requirements-and-versions)
  - [Components Explanation](#components-explanation)
- [Use Case Diagram](#use-case-diagram)
- [Message Sequence Chart (MSC)](#message-sequence-chart-msc)
  - [UC1: Upload Test Specification](#uc1-upload-test-specification)
  - [UC2: Generate Configuration Artifacts](#uc2-generate-configuration-artifacts)
  - [UC3: Run Simulation + Interface Validation](#uc3-run-simulation--interface-validation)
  - [UC4: Evaluate KPIs and Produce Report](#uc4-evaluate-kpis-and-produce-report)
- [Flowchart](#flowchart)
- [Class Diagram](#class-diagram)
- [System Parameters](#system-parameters)
  - [Test Specification Model (Designed Here)](#test-specification-model-designed-here)
  - [Simulator Configuration Model](#simulator-configuration-model)
  - [RAN Configuration Model](#ran-configuration-model)
  - [Test Configuration Model](#test-configuration-model)
  - [Pass Criteria Model](#pass-criteria-model)
  - [Runtime Configuration (init.conf / function_select.conf)](#runtime-configuration-initconf--function_selectconf)
- [Thesis Claims Cross-Check (Thesis ↔ Code)](#thesis-claims-cross-check-thesis--code)
- [References](#references)
- [Checklist: Upgrade Roadmap (Scalability, Patterns, Spec Models)](#checklist-upgrade-roadmap-scalability-patterns-spec-models)

## Introduction

Open RAN / O-RAN introduces standardized open interfaces and a disaggregated control architecture (Non-RT RIC rApps, Near-RT RIC xApps). While this enables a vendor-neutral ecosystem, it also makes end-to-end testing harder: developers must validate their rApps/xApps against realistic network conditions and multiple interfaces (A1/E2/O1), often with limited access to vendor tooling.

This repository implements a **Test Automation rApp (TA rApp)** packaged as a Helm-deployable container. It provides an **automated testing pipeline** that:

- Accepts a **test specification** (JSON)
- Generates simulator and topology artifacts
- Starts a simulator run (primarily **VIAVI RIC Test**, with partial hooks for **ns-3**)
- Executes **interoperability checks** for O1 (NETCONF + PM reports), A1 (policy type create/delete), and E2 (gNB state query)
- Collects and evaluates metrics via **InfluxDB** and produces a test report

Primary constraints observed in the current codebase:

- Several integrations are **environment-specific** (hard-coded IPs/ports or credentials). To keep this project reproducible and not proprietary, this document explicitly identifies those coupling points and provides a checklist to migrate them into configuration and adapter layers.

## Execution Status

Status icons:

- ✅ Completed
- ⏳ In progress / partially implemented
- ❌ Missing / not implemented in this repository

| Item | Status | Evidence in repo | Notes |
| --- | ---: | --- | --- |
| TA rApp is containerized and Helm-deployable | ✅ | [Test-Automation-rApp/Dockerfile](../Test-Automation-rApp/Dockerfile), [Test-Automation-rApp/Chart.yaml](../Test-Automation-rApp/Chart.yaml), [Test-Automation-rApp/values.yaml](../Test-Automation-rApp/values.yaml) | Default command runs `main1.py` |
| Upload test specification via HTTP endpoint | ✅ | [README.md](../README.md), [Test-Automation-rApp/src/main1.py](../Test-Automation-rApp/src/main1.py) | Endpoint is implemented in `main1.py` |
| Parse test spec into intermediate JSON artifacts | ✅ | [Test-Automation-rApp/src/test_automation_framework/test_spec_handler/parse_test_spec.py](../Test-Automation-rApp/src/test_automation_framework/test_spec_handler/parse_test_spec.py) | Produces `temp_json/input_*.json` |
| Generate VIAVI simulator configuration | ✅ | [Test-Automation-rApp/src/test_automation_framework/simulator_config_generator/](../Test-Automation-rApp/src/test_automation_framework/simulator_config_generator/) | `update_rictest_config(...)` updates VIAVI config files |
| Start/stop VIAVI simulation from rApp | ✅ | [Test-Automation-rApp/src/test_automation_framework/simulator_controller/rictest_controller.py](../Test-Automation-rApp/src/test_automation_framework/simulator_controller/rictest_controller.py) | Uses REST call via `curl` |
| O1 interface test (NETCONF + PM reports) | ✅ | [Test-Automation-rApp/src/test_automation_framework/interoperability_validator/o1_interface_test.py](../Test-Automation-rApp/src/test_automation_framework/interoperability_validator/o1_interface_test.py) | PM reports are read from a mounted folder |
| A1 interface test | ✅ | [Test-Automation-rApp/src/test_automation_framework/interoperability_validator/a1_interface_test.py](../Test-Automation-rApp/src/test_automation_framework/interoperability_validator/a1_interface_test.py) | PUT+DELETE policy type |
| E2 interface test | ✅ | [Test-Automation-rApp/src/test_automation_framework/interoperability_validator/e2_interface_test.py](../Test-Automation-rApp/src/test_automation_framework/interoperability_validator/e2_interface_test.py) | Queries `/v1/nodeb/states` |
| KPI evaluation from InfluxDB + report generation | ✅ | [Test-Automation-rApp/src/test_automation_framework/app_testing_manager/evaluate_app_performance.py](../Test-Automation-rApp/src/test_automation_framework/app_testing_manager/evaluate_app_performance.py) | Compares two runs and generates a report |
| Automated xApp deployment for test run | ⏳ | [Test-Automation-rApp/src/test_automation_framework/app_testing_manager/trigger_app_under_test.py](../Test-Automation-rApp/src/test_automation_framework/app_testing_manager/trigger_app_under_test.py) | Uses A1 policy-type trick; doesn’t manage images |
| ns-3 execution integration | ⏳ | [Test-Automation-rApp/src/test_automation_framework/simulator_config_generator/ns3_simulator_config.py](../Test-Automation-rApp/src/test_automation_framework/simulator_config_generator/ns3_simulator_config.py) | Hard-coded endpoint; not integrated into the main pipeline end-to-end |
| “Query test spec from TME API” path (`main.py`) | ❌/⏳ | [Test-Automation-rApp/src/main.py](../Test-Automation-rApp/src/main.py), [Test-Automation-rApp/src/test_automation_framework/test_spec_handler/query_test_spec.py](../Test-Automation-rApp/src/test_automation_framework/test_spec_handler/query_test_spec.py) | `query_test_spec.py` currently duplicates TEIV Kafka sender, not a query implementation |

## Minimum Requirements

This section focuses on what is required to run the TA rApp and its intended integrations.

| Category | Minimum | Notes |
| --- | --- | --- |
| OS | Linux (recommended) / macOS for dev | Deployment targets Kubernetes; development can be local |
| Container runtime | Docker or containerd (nerdctl) | Dockerfile uses `python:3.9-slim` |
| Kubernetes | Any recent Kubernetes | Helm chart provided in [Test-Automation-rApp](../Test-Automation-rApp/) |
| Helm | Helm v3 | Used to deploy chart |
| Python | 3.9 inside container | Container image pins base to Python 3.9 |
| External systems (optional but expected) | VIAVI RIC Test, Near-RT RIC, SMO services, InfluxDB | Many IPs/ports come from `init.conf` |
| Storage | PM reports volume (hostPath) | See [Test-Automation-rApp/values.yaml](../Test-Automation-rApp/values.yaml) |

Reproducibility warning:

- The repository-level [requirements.txt](../requirements.txt) contains non-PyPI lines (e.g., environment notes and IPs). Use the container build ([Test-Automation-rApp/Dockerfile](../Test-Automation-rApp/Dockerfile)) as the canonical dependency path until `requirements.txt` is cleaned.

## System Architecture

### High-level architecture

```mermaid
flowchart LR

  User[Test Engineer / Developer]
  TA[TA rApp (Flask + orchestrator)
  main1.py default]

  subgraph K8s[Kubernetes Cluster]
    TA
  end

  Spec[Test Spec JSON]
  Temp[temp_json artifacts
  input_* / output_*]
  Viavi[VIAVI RIC Test
  simulator platform]
  Ns3[ns-3 controller
  (external REST hook)]
  NearRT[Near-RT RIC
  A1 Mediator + E2 Manager]
  O1[O1 NETCONF endpoint + PM reports]
  Influx[InfluxDB
  (KPI store/query)]
  TEIV[SMO TEIV ingestion
  Kafka topic]

  User -->|POST /upload_test_spec| TA
  TA --> Spec
  TA --> Temp
  TA -->|start/stop simulation| Viavi
  TA -->|optional trigger| Ns3
  TA -->|A1 policytype test / deploy trigger| NearRT
  TA -->|E2 state query| NearRT
  TA -->|NETCONF get-config + PM file watch| O1
  TA -->|query/write| Influx
  TA -->|send topology payload| TEIV
```

### Software Requirements and Versions

The following versions are grounded in repository artifacts where possible.

| Component | Version / Source | Purpose |
| --- | --- | --- |
| TA rApp runtime | Python 3.9 (Docker base) | Runs the orchestrator |
| Web framework | Flask (installed in Dockerfile) | REST API (`/upload_test_spec`, etc.) |
| O1 NETCONF client | `ncclient` | O1 NETCONF `get-config` |
| Metrics | InfluxDB client libraries | KPI evaluation and report generation |
| Kafka client | `kafka-python` | TEIV ingestion (current implementation) |
| Helm chart | Chart version 0.1.0 | Deploy TA rApp |
| VIAVI RIC Test | Thesis + repo context mentions 2.4.1 | External simulator platform |

### Components Explanation

This section maps the thesis “functional blocks” to the repository structure.

1. Test Specification Handler
   - Parses the uploaded test spec into intermediate artifacts.
   - Primary code: [Test-Automation-rApp/src/test_automation_framework/test_spec_handler/parse_test_spec.py](../Test-Automation-rApp/src/test_automation_framework/test_spec_handler/parse_test_spec.py)

2. Simulator Config Generator
   - Produces simulator-ready config (cells, UEs, coordinates, VIAVI config updates).
   - Primary code: [Test-Automation-rApp/src/test_automation_framework/simulator_config_generator/](../Test-Automation-rApp/src/test_automation_framework/simulator_config_generator/)

3. Simulator Controller
   - Starts/stops VIAVI simulation via REST call.
   - Primary code: [Test-Automation-rApp/src/test_automation_framework/simulator_controller/rictest_controller.py](../Test-Automation-rApp/src/test_automation_framework/simulator_controller/rictest_controller.py)

4. Interoperability Validator
   - O1: NETCONF connection + PM file generation checks.
   - A1: policy type create/delete.
   - E2: gNB state query.
   - Primary code: [Test-Automation-rApp/src/test_automation_framework/interoperability_validator/](../Test-Automation-rApp/src/test_automation_framework/interoperability_validator/)

5. Database / Metrics Handler
   - Reads KPIs from InfluxDB, computes averages, compares runs.
   - Primary code: [Test-Automation-rApp/src/test_automation_framework/app_testing_manager/evaluate_app_performance.py](../Test-Automation-rApp/src/test_automation_framework/app_testing_manager/evaluate_app_performance.py)

6. RIC Application Deployment Handler
   - Triggers xApp deployment by creating a policy type payload (A1 Mediator).
   - Primary code: [Test-Automation-rApp/src/test_automation_framework/app_testing_manager/trigger_app_under_test.py](../Test-Automation-rApp/src/test_automation_framework/app_testing_manager/trigger_app_under_test.py)
   - Limitation: the thesis describes “image-based deployment”; this repo currently deploys by *name/list* (see cross-check section).

7. Orchestrator / API entry points
   - `main1.py` (default in container) accepts uploaded specs and runs the pipeline.
   - `main.py` appears to target a “pull spec from TME” workflow but is not currently functional due to missing query implementation.
   - Primary code: [Test-Automation-rApp/src/main1.py](../Test-Automation-rApp/src/main1.py), [Test-Automation-rApp/src/main.py](../Test-Automation-rApp/src/main.py)

## Use Case Diagram

```mermaid
flowchart TB
  User[Test Engineer / Developer]
  TA[TA rApp]
  Viavi[VIAVI RIC Test]
  NearRT[Near-RT RIC]
  Influx[InfluxDB]

  User -->|UC1 Upload Test Spec| TA
  TA -->|UC2 Generate Config Artifacts| TA
  TA -->|UC3 Run Simulation| Viavi
  TA -->|UC3 Validate A1/E2/O1| NearRT
  TA -->|UC4 Store + Evaluate KPIs| Influx
  TA -->|UC4 Produce Report| User
```

## Message Sequence Chart (MSC)

The pipeline is implemented as a procedural orchestrator (primarily in `main1.py`). The following MSCs describe the intended behavior.

### UC1: Upload Test Specification

```mermaid
sequenceDiagram
  autonumber
  participant U as User
  participant TA as TA rApp (Flask)

  U->>TA: POST /upload_test_spec (JSON)
  TA-->>U: 200 OK {"status": "test spec uploaded, ..."}
  note over TA: Saves spec to config/viavi_config/test_spec.json
```

### UC2: Generate Configuration Artifacts

```mermaid
sequenceDiagram
  autonumber
  participant TA as TA rApp
  participant Parser as Test Spec Handler
  participant Gen as Simulator Config Generator

  TA->>Parser: parse_test_spec(test_spec)
  Parser-->>TA: Writes temp_json/input_{cell,ue,gnb,test,pass_criteria}.json
  TA->>Gen: generate_cell_profiles + generate_ue_profiles
  Gen-->>TA: Writes temp_json/output_{cell,ue}_config.json, positions, coordinates
  TA->>Gen: update_rictest_config(...)
  Gen-->>TA: Updated VIAVI config under config/viavi_config/
```

### UC3: Run Simulation + Interface Validation

```mermaid
sequenceDiagram
  autonumber
  participant TA as TA rApp
  participant Viavi as VIAVI RIC Test
  participant O1 as O1 (NETCONF + PM files)
  participant A1 as A1 Mediator
  participant E2 as E2 Manager

  TA->>Viavi: POST /sba/tests/run (Updated_RIC_Test_Config)
  Viavi-->>TA: 200 + test id
  par interface tests
    TA->>O1: NETCONF get-config
    O1-->>TA: rpc-reply
    TA->>O1: Watch PM reports directory
    O1-->>TA: New PM XML detected
  and
    TA->>A1: PUT policytype (connectivity test)
    A1-->>TA: 201 Created
    TA->>A1: DELETE policytype
    A1-->>TA: 200/204
  and
    TA->>E2: GET /v1/nodeb/states
    E2-->>TA: gNB state list
  end
```

### UC4: Evaluate KPIs and Produce Report

```mermaid
sequenceDiagram
  autonumber
  participant TA as TA rApp
  participant DB as InfluxDB
  participant Report as Report Generator

  TA->>DB: Query metrics (baseline run)
  DB-->>TA: DataFrame
  TA->>DB: Query metrics (post-deploy run)
  DB-->>TA: DataFrame
  TA->>Report: compare_two_runs(baseline, post, pass_criteria, interface_results)
  Report-->>TA: test_report.json
```

## Flowchart

```mermaid
flowchart TD
  A[Start] --> B[Receive test spec]
  B --> C{test_type?}
  C -->|viavi| D[Persist test_spec.json]
  C -->|other| Z[Other flows (partial)]
  D --> E[Parse test spec -> temp_json inputs]
  E --> F[Generate cell/UE profiles + coordinates]
  F --> G[Update VIAVI config]
  G --> H[Start simulation]
  H --> I{ENABLE_INTERFACE_CHECK?}
  I -->|yes| J[Run O1/A1/E2 tests]
  I -->|no| K[Skip interface checks]
  J --> L[Query KPI data from InfluxDB]
  K --> L
  L --> M[Compare runs vs pass criteria]
  M --> N[Write report]
  N --> O[End]
```

## Class Diagram

Current implementation is largely script-oriented. To make the project scalable and non-proprietary, the following class diagram captures a **recommended target design** (see final checklist), while mapping cleanly onto existing modules.

```mermaid
classDiagram
  class TestAutomationService {
    +run(testSpec)
  }

  class TestSpecParser {
    +parse(testSpec) ParsedSpec
  }

  class ParsedSpec {
    +simulatorConfig
    +ranConfig
    +testConfig
    +passCriteria
  }

  class SimulatorAdapter {
    <<interface>>
    +configure(simulatorConfig)
    +start()
    +stop()
  }

  class ViaviRicTestAdapter {
    +configure(...)
    +start()
    +stop()
  }

  class Ns3Adapter {
    +configure(...)
    +start()
    +stop()
  }

  class InterfaceValidator {
    +validateAll(testConfig) ValidationResult
  }

  class MetricsRepository {
    +fetchAverages(window) dict
    +writeSpec(parsedSpec)
  }

  class ReportGenerator {
    +generate(baseline, post, passCriteria, validation) report
  }

  TestAutomationService --> TestSpecParser
  TestAutomationService --> SimulatorAdapter
  SimulatorAdapter <|.. ViaviRicTestAdapter
  SimulatorAdapter <|.. Ns3Adapter
  TestAutomationService --> InterfaceValidator
  TestAutomationService --> MetricsRepository
  TestAutomationService --> ReportGenerator
  TestSpecParser --> ParsedSpec
```

## System Parameters

### Test Specification Model (Designed Here)

This documentation defines the **canonical model** for a test specification so that:

- the project becomes reproducible across environments
- vendor-specific simulator details are isolated in adapter/config layers
- the 4 components are clearly separated: **Simulator Configuration**, **RAN Configuration**, **Test Configuration**, **Pass Criteria**

This is the section where the models are designed and described.

At the moment, the repository uses a mixture of:

- a VIAVI-oriented test spec (e.g., [Test-Automation-rApp/src/config/viavi_config/test_spec.json](../Test-Automation-rApp/src/config/viavi_config/test_spec.json))
- intermediate “input_*” JSON artifacts generated by the parser in `temp_json/`
- a separate “test_case.json” shape for OAI/host automation (e.g., [Test-Automation-rApp/src/config/gNB_config/test_case.json](../Test-Automation-rApp/src/config/gNB_config/test_case.json))

To stabilize this, the recommended approach is:

- Keep the **upload payload** as a single `TestSpec` document.
- Define explicit sub-objects for the 4 components.
- Validate using JSON Schema (or Pydantic models) at ingestion time.

#### Canonical top-level object

| Field | Type | Required | Description |
| --- | --- | ---: | --- |
| `schemaVersion` | integer | ✅ | Version of this spec schema |
| `testId` | string | ✅ | Unique test identifier |
| `testType` | string | ✅ | `functional`, `performance`, `regression`, ... |
| `dutName` | string | ✅ | Name of the rApp/xApp under test |
| `simulatorConfig` | object | ✅ | Simulator configuration component |
| `ranConfig` | object | ✅ | RAN configuration component |
| `testConfig` | object | ✅ | Test config component |
| `passCriteria` | object | ✅ | Pass criteria component |
| `metadata` | object | optional | Free-form annotations (author, timestamp, tags) |

### Simulator Configuration Model

Purpose: describe the simulated environment (cells, UE distributions/mobility, scenario topology), independent of the simulator vendor.

Minimum fields (recommended):

| Field | Type | Required | Notes |
| --- | --- | ---: | --- |
| `simulatorType` | enum | ✅ | `viavi-ric-test`, `ns-3`, `other` |
| `deploymentScale` | enum | ✅ | `micro`, `macro` |
| `cells` | array | ✅ | List of cells / sectors |
| `ues` | array | ✅ | UE groups |
| `durationSec` | number | ✅ | Total simulation time |

Mapping to current repo:

- `cells` is currently derived from `testMetadata.configurationParameters[*].geoLocGrp` and written to `temp_json/input_cell_config.json`.
- UE groups are derived from `testMetadata.additionalContext.ueContexts` and written to `temp_json/input_ue_config.json`.

### RAN Configuration Model

Purpose: describe RAN node / topology configuration sent to SMO TEIV or other provisioning systems.

Minimum fields (recommended):

| Field | Type | Required | Notes |
| --- | --- | ---: | --- |
| `gnb` | object | ✅ | gNB identifiers and cell relations |
| `cells` | array | ✅ | cell identifiers (NRCellDU/sector mappings) |
| `topologyPayloadFormat` | enum | ✅ | e.g. `teiv-kafka`, `teiv-rest` |
| `destination` | object | ✅ | endpoint / topic name, but provided via config |

Mapping to current repo:

- The “gNB config forwarder” is implemented as a Kafka sender (`send_payload_to_teiv_kafka`) in both [Test-Automation-rApp/src/test_automation_framework/test_spec_handler/query_test_spec.py](../Test-Automation-rApp/src/test_automation_framework/test_spec_handler/query_test_spec.py) and [Test-Automation-rApp/src/test_automation_framework/test_spec_handler/teiv_service_sender.py](../Test-Automation-rApp/src/test_automation_framework/test_spec_handler/teiv_service_sender.py), but currently contains hard-coded credentials.

### Test Configuration Model

Purpose: define what is being tested (interfaces, app targets, number of runs, baseline/post-deploy behavior).

Minimum fields (recommended):

| Field | Type | Required | Notes |
| --- | --- | ---: | --- |
| `interfacesUnderTest` | array[string] | ✅ | `smo.o1`, `near-rt-ric.a1`, `near-rt-ric.e2` |
| `appsUnderTest` | array[object] | ✅ | name + type + optional image reference |
| `numberOfSimulations` | integer | ✅ | number of repeated runs |
| `phases` | object | ✅ | baseline vs post-deploy phases |

Mapping to current repo:

- Current interface list is read from `testMetadata.interfaceUnderTest` (see [Test-Automation-rApp/src/test_automation_framework/interoperability_validator/fetch_target_interfaces.py](../Test-Automation-rApp/src/test_automation_framework/interoperability_validator/fetch_target_interfaces.py)).
- The uploaded VIAVI sample spec includes `ricappUnderTest` (names) in [Test-Automation-rApp/src/config/viavi_config/test_spec.json](../Test-Automation-rApp/src/config/viavi_config/test_spec.json).
- The thesis describes “rApp Images / xApp Images” for this section; the current codebase does not consistently support image-based deployment (see cross-check section).

### Pass Criteria Model

Purpose: define measurable verdict rules.

Recommended structure:

| Field | Type | Required | Description |
| --- | --- | ---: | --- |
| `targets` | array | ✅ | List of expectation targets |

Each target:

| Field | Type | Required | Description |
| --- | --- | ---: | --- |
| `targetName` | string | ✅ | KPI name (e.g., `PEE.AvgPower`, `DRB.UEThpDl`) |
| `targetCondition` | enum | ✅ | `IS_LESS_THAN_OR_EQUAL_TO`, ... |
| `targetValueRange` | array[number] | ✅ | thresholds |
| `targetUnit` | string | optional | unit |
| `targetScope` | string | optional | scope |

Mapping to current repo:

- Pass criteria are read from `testSpecifications[*].expectationTargets` and written to [Test-Automation-rApp/src/test_automation_framework/simulator_config_generator/temp_json/input_pass_criteria.json](../Test-Automation-rApp/src/test_automation_framework/simulator_config_generator/temp_json/input_pass_criteria.json).

### Runtime Configuration (init.conf / function_select.conf)

The orchestration behavior and target endpoints are controlled via:

- `config/function_select.conf` (feature flags)
- `config/init.conf` (IP/ports, DB config, etc.)

Feature flags (observed in orchestrators):

- `ENABLE_KAFKA_SEND`
- `ENABLE_TEST_SPEC_GENERATION`
- `ENABLE_INTERFACE_CHECK`
- `ENABLE_FIRST_SIM`
- `ENABLE_SECOND_SIM`

Key runtime integration parameters (observed across modules):

- `RIC_TEST_IP`, `RIC_TEST_PORT` (VIAVI RIC Test REST)
- `RIC_TEST_SERVICE_NODEPORT` (O1 NETCONF)
- `Near_RT_RIC_IP`, `A1_Mediator_PORT`, `E2_Mgr_NODEPORT`
- `pm_reports_dir` (PM report folder)
- InfluxDB connection keys used by `read_db_config()`

## Thesis Claims Cross-Check (Thesis ↔ Code)

This section cross-checks **claims that are testable from this repository** against the actual implementation.

Scope and limitations:

- This repo allows validating *whether features exist* (e.g., interface tests, simulator control, KPI evaluation).
- It does **not** allow independently validating thesis-reported experimental results (e.g., accuracy percentages, measured KPIs from a specific deployment) unless the raw experiment datasets and scripts are included.

| Thesis claim (paraphrased from thesis text) | Status | Evidence in repo | Notes |
| --- | ---: | --- | --- |
| “Automated testing tool (rApp) can deploy simulators and xApps/rApps automatically, run tests, and collect performance metrics.” | ⏳ | [Test-Automation-rApp/src/main1.py](../Test-Automation-rApp/src/main1.py), [Test-Automation-rApp/src/test_automation_framework/simulator_controller/rictest_controller.py](../Test-Automation-rApp/src/test_automation_framework/simulator_controller/rictest_controller.py), [Test-Automation-rApp/src/test_automation_framework/app_testing_manager/trigger_app_under_test.py](../Test-Automation-rApp/src/test_automation_framework/app_testing_manager/trigger_app_under_test.py), [Test-Automation-rApp/src/test_automation_framework/app_testing_manager/evaluate_app_performance.py](../Test-Automation-rApp/src/test_automation_framework/app_testing_manager/evaluate_app_performance.py) | Simulator start/stop + KPI evaluation exist. “Deploy apps” exists but is name-based and does not manage container images as described in thesis. |
| “Interoperability validator verifies A1/E2/O1.” | ✅ | [Test-Automation-rApp/src/test_automation_framework/interoperability_validator/](../Test-Automation-rApp/src/test_automation_framework/interoperability_validator/) | O1 NETCONF+PM, A1 policy type ops, E2 gNB state query |
| “Test spec handler decomposes spec into Simulator Config, gNB Config, Test Config, Pass Criteria.” | ✅/⏳ | [Test-Automation-rApp/src/test_automation_framework/test_spec_handler/parse_test_spec.py](../Test-Automation-rApp/src/test_automation_framework/test_spec_handler/parse_test_spec.py) | Output exists as `temp_json/input_*`. Naming and boundaries need cleanup: cell/UE vs simulator config vs test config are currently mixed. |
| “gNB config is forwarded to TE&IV service via REST.” | ⏳ | [Test-Automation-rApp/src/test_automation_framework/test_spec_handler/teiv_service_sender.py](../Test-Automation-rApp/src/test_automation_framework/test_spec_handler/teiv_service_sender.py) | Implementation uses Kafka producer with hard-coded credentials; not REST; should be adapter-configured. |
| “Test config includes rApp images / xApp images.” | ❌/⏳ | [Test-Automation-rApp/src/config/viavi_config/test_spec.json](../Test-Automation-rApp/src/config/viavi_config/test_spec.json), [Test-Automation-rApp/src/test_automation_framework/app_testing_manager/trigger_app_under_test.py](../Test-Automation-rApp/src/test_automation_framework/app_testing_manager/trigger_app_under_test.py) | Current spec provides `ricappUnderTest` names. No consistent “image” schema or image deployment logic in repo. |
| “rApp can pull test specs from external system (TME API).” | ❌ | [Test-Automation-rApp/src/main.py](../Test-Automation-rApp/src/main.py), [Test-Automation-rApp/src/test_automation_framework/test_spec_handler/query_test_spec.py](../Test-Automation-rApp/src/test_automation_framework/test_spec_handler/query_test_spec.py) | `query_test_spec.py` does not implement a query; it duplicates the Kafka sender. |

## References

[1] J. (Joe) Chang, “Automated Testing rAPP” (NTUST Thesis), 2025. See [docs/Joe_s_NTUST_Thesis___Automated_Testing_rAPP.pdf](Joe_s_NTUST_Thesis___Automated_Testing_rAPP.pdf).

[2] O-RAN Alliance specifications, available at [https://specifications.o-ran.org/](https://specifications.o-ran.org/).

[3] 3GPP specifications, available at [https://www.3gpp.org/ftp/Specs/archive/](https://www.3gpp.org/ftp/Specs/archive/).

## Checklist: Upgrade Roadmap (Scalability, Patterns, Spec Models)

This is the final checklist to evolve the project into a reproducible, scalable, non-proprietary test automation rApp.

### 1) Scale to multiple simulators (VIAVI + ns-3 + future)

- [ ] Introduce a `SimulatorAdapter` interface (Strategy pattern) with `configure/start/stop`.
- [ ] Implement `ViaviRicTestAdapter` using the existing logic from `rictest_controller.py`.
- [ ] Implement `Ns3Adapter` using the existing hook in `ns3_simulator_config.py`, but move the endpoint to config.
- [ ] Move simulator-specific config generation behind the adapter (Adapter pattern) so the core pipeline consumes the same `SimulatorConfig` model.
- [ ] Add a simulator selection field (`simulatorConfig.simulatorType`) to the Test Spec.
- [ ] Add integration tests that mock each adapter and validate the pipeline can run without a live simulator.

### 1.1) Future Work: Remove proprietary coupling (3GPP-first spec, simulator adapters)

Goal: keep the **TA rApp test specification non-proprietary** and grounded in **3GPP/O-RAN concepts and KPIs** (as stored/queried via SMO + InfluxDB), while still supporting proprietary simulators (VIAVI) and open simulators (ns-3).

Core rule:

- The uploaded **Test Specification** should express *intent* in a simulator-agnostic way.
- Proprietary simulator knobs must live behind an **adapter layer** (or as optional “extensions”), never as required fields in the canonical spec.

Recommended architecture:

1) Canonical (non-proprietary) models

- Define `SimulatorConfiguration` with only scenario intent:
  - cells (deployment scale, band, spectrum, counts, geo groups)
  - UE groups (counts, traffic intent, mobility intent)
- Define `RANConfiguration` aligned with 3GPP/O-RAN inventory/topology (the inputs that TE&IV/SMO expects).
- Define `TestConfiguration` with:
  - interfaces under test
  - apps under test (name/type + optional deployment reference)
  - phases (baseline/post-deploy)
  - number of simulations and time budget
- Define `PassCriteria` aligned with KPI names/units/scopes that exist in InfluxDB.

2) Simulator adapters (vendor-specific translation)

- `ViaviRicTestAdapter` maps Canonical `SimulatorConfiguration` → VIAVI `RIC_Test_Config` / `Updated_RIC_Test_Config`.
- `Ns3Adapter` maps the same Canonical `SimulatorConfiguration` → ns-3 scenario config (topology, mobility, traffic models), and triggers execution.

Handling proprietary VIAVI simulation settings

- Treat VIAVI-only parameters (e.g., “Scenario_Generation” knobs, advanced traffic toggles, diagram/distribution formats) as adapter configuration defaults.
- Store those defaults in:
  - Kubernetes ConfigMap + Secret (recommended), or
  - `init.conf`-style config files mounted at runtime.
- If a VIAVI-only override is unavoidable, keep it under a clearly namespaced optional object, e.g. `extensions.viaviRicTest.*`, and ensure the pipeline still accepts a spec without that block.

Why this solves the ns-3 question:

- ns-3 can consume the same canonical spec and ignore `extensions.viaviRicTest` entirely.
- VIAVI can use its adapter mapping and only requires the canonical model + adapter defaults.

### 1.2) Future Work: Make “image-based Test Config” true (or change the claim)

The thesis describes “rApp images / xApp images” in Test Config.

If keeping that claim, implement:

- A concrete `appsUnderTest` model in the canonical spec:
  - `name`, `type` (rApp/xApp), `deployment` (e.g., `helm`, `kustomize`, `manifest`, or `image`), and optional version constraints.
- A deployment adapter layer:
  - `NearRtRicAppDeployer` for xApps
  - `NonRtRicAppDeployer` for rApps
- Support both:
  - real deployments (Kubernetes APIs / Helm), and
  - “validation-only mode” (skip deployment but still run interface tests).

If not implementing image deployment, then update the thesis/paper language to reflect the actual repo behavior: app targets are currently *name-based* and deployment is limited.

### 2) Apply suitable design patterns to the project

- [ ] Strategy: simulator adapters (`VIAVI`, `ns-3`, …).
- [ ] Adapter: normalize vendor-specific APIs into a stable interface.
- [ ] Factory: build adapters and validators based on config/spec.
- [ ] Repository: isolate InfluxDB reads/writes (`MetricsRepository`).
- [ ] Builder: build simulator config artifacts deterministically.
- [ ] Command: represent actions (`StartSimulation`, `ValidateO1`, `DeployApps`, …) to simplify orchestration and retries.
- [ ] Configuration management: load all endpoints/secrets from env + Kubernetes Secrets/ConfigMaps (no hard-coded IPs/passwords).

### 3) Define correct parameters + file models for the 4 test spec components

This documentation defines the models in the section: [Test Specification Model (Designed Here)](#test-specification-model-designed-here).

- [ ] Publish JSON Schema files under `docs/spec/` (e.g., `test-spec.schema.json`).
- [ ] Enforce schema validation at upload time (reject invalid specs early).
- [ ] Replace implicit “temp_json/input_*.json” artifacts with typed objects (dataclasses/Pydantic), and write artifacts only as optional debug outputs.
- [ ] Clearly separate:
  - Simulator Configuration (cells/UEs/scenario)
  - RAN Configuration (topology/provisioning)
  - Test Configuration (interfaces + apps + phases)
  - Pass Criteria (verdict rules)
- [ ] Provide at least one “portable” example spec that runs without VIAVI-specific assumptions.

### 4) Align KPI naming and scope with SMO/InfluxDB (3GPP-first)

If the intent is “no proprietary parameters” and “3GPP-compliant parameters gathered in InfluxDB SMO”, then the pass criteria and metric evaluation must be anchored to what the SMO actually stores.

- [ ] Publish a mapping table in `docs/` from canonical KPI names/scopes → InfluxDB measurement/field/tags.
- [ ] Normalize `targetName`/`targetScope` validation at upload time (fail fast if a KPI is unknown).
- [ ] Ensure unit handling is explicit (avoid comparing incompatible units).
- [ ] For simulator-specific KPIs (if any), treat them as optional extensions and avoid mixing them into the canonical pass criteria set.

### Reproducibility / Non-proprietary hardening

- [ ] Remove hard-coded secrets (Kafka, InfluxDB tokens) from code; read from env or `init.conf`.
- [ ] Remove fixed lab IP addresses from code; use config with documented defaults.
- [ ] Provide a “local dev mode” with Docker Compose for InfluxDB + mocked simulators.
- [ ] Add a minimal `requirements.in`/`requirements.txt` that is pip-installable (separate from environment notes).

