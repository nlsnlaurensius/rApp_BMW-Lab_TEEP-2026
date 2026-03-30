
# Project Evaluation — Thesis Claims vs Repository Implementation

This document evaluates whether the **test specification (input) claim** in the thesis section “Test Specification (Input)” matches what is implemented in this repository.

Scope of evaluation:

- The thesis claim under evaluation is in [docs/thesis_test specs claim.tex](thesis_test%20specs%20claim.tex).
- The “source of truth” test spec/config in this repo is under [Test-Automation-rApp/src/config/](../Test-Automation-rApp/src/config/), especially [Test-Automation-rApp/src/config/viavi_config/test_spec.json](../Test-Automation-rApp/src/config/viavi_config/test_spec.json).
- Parsing/consumption is verified by reading the current code paths:
	- [Test-Automation-rApp/src/test_automation_framework/test_spec_handler/parse_test_spec.py](../Test-Automation-rApp/src/test_automation_framework/test_spec_handler/parse_test_spec.py)
	- [Test-Automation-rApp/src/test_automation_framework/simulator_config_generator/generate_rictest_config.py](../Test-Automation-rApp/src/test_automation_framework/simulator_config_generator/generate_rictest_config.py)
	- [Test-Automation-rApp/src/test_automation_framework/app_testing_manager/evaluate_app_performance.py](../Test-Automation-rApp/src/test_automation_framework/app_testing_manager/evaluate_app_performance.py)
	- [Test-Automation-rApp/src/test_automation_framework/app_testing_manager/trigger_app_under_test.py](../Test-Automation-rApp/src/test_automation_framework/app_testing_manager/trigger_app_under_test.py)

## Evaluation Summary

Overall conclusion: **partially correct**.

- The thesis is **directionally correct** that the framework consumes a “test specification” and splits the content into multiple conceptual areas.
- However, the thesis claim that the test spec is composed of exactly these four components with the described fields is **not identical to the current repo’s actual schema and behavior**.
- The largest mismatch is the **Test Config** claim: the repo does **not** implement the “rApp Images / xApp Images” image-based deployment model end-to-end.

## End-to-end Process Evaluation (as implemented in this repo)

This section evaluates the overall testing process implemented by the TA rApp pipeline.

### 1) Test spec ingestion and decomposition

Status: **works**, but input contract is not yet production-grade.

- The current pipeline consumes a VIAVI-oriented test spec (see [Test-Automation-rApp/src/config/viavi_config/test_spec.json](../Test-Automation-rApp/src/config/viavi_config/test_spec.json)).
- The test spec handler decomposes the input into intermediate artifacts (the `temp_json/input_*.json` family).
- Production concern: the repo does not enforce a canonical, versioned JSON Schema at upload time, so the “test spec format” is not yet a stable product contract.

### 2) Simulator-specific artifact generation

Status: **works for VIAVI**, not portable by design.

- Simulator config generation updates VIAVI configuration artifacts (e.g., `RIC_Test_Config` / `Updated_RIC_Test_Config`) based on the parsed cells/UE context.
- Production concern: simulator behavior depends on VIAVI-specific schema conventions; there is no adapter layer that maps from a canonical simulator-agnostic model.

### 3) Simulation execution

Status: **works for VIAVI**.

- Simulation execution is triggered against the simulator platform.
- Note: simulator control is a VIAVI integration concern; internal SMO-module integration in this repo is not “REST-only”.

### 4) Interoperability validation (A1/E2/O1)

Status: **implemented**.

- A1/E2/O1 interface checks exist and are wired into the framework.
- Production concern: hard-coded endpoints/credentials must be moved into config/secrets for a sellable deployment.

### 5) KPI evaluation and report generation

Status: **implemented**.

- The framework evaluates KPIs against pass criteria and produces a report.
- Production concern: KPI naming, units, and scope should be validated against what SMO/InfluxDB actually stores to avoid silent mis-evaluation.

### 6) SMO integration model

Status: **partially implemented; needs hardening**.

- Correct statement for this repo: communication between SMO modules and the rApp aligns with **O-RAN R1 integration patterns** and uses **Kafka-based messaging** where applicable.
- Production concern: configuration must be externalized and standardized (no hard-coded lab settings).

## Gaps vs Thesis Claim (what is not implemented yet)

These items represent the main deltas between the thesis claim and the current repository:

1) **Image-based deployment in Test Config** is not implemented end-to-end (apps are handled primarily as names/targets).
2) **Canonical 4-part test spec schema** is not implemented as a strict, versioned contract; current input is VIAVI-oriented.
3) **gNB parameter table = input schema** is not 1:1; the repo uses a more nested DU/cell/carrier model.
4) **Automatic baseline + post-deploy two-run workflow** is not clearly implemented as a guaranteed process.

## Production-ready Perspective (VIAVI-facing)

If the goal is to productize and sell this as a VIAVI-integrated solution, the **format and semantics of the test specification** must be treated as a stable, versioned contract.

Key production gaps to address:

1) Test spec contract is not yet “canonical”

- Today: the input format is effectively **VIAVI-oriented** (see [Test-Automation-rApp/src/config/viavi_config/test_spec.json](../Test-Automation-rApp/src/config/viavi_config/test_spec.json)).
- For production: define a **canonical, versioned JSON Schema** (simulator-agnostic) and implement a VIAVI adapter that maps canonical fields to VIAVI configuration artifacts.

2) Image-based app deployment is not implemented

- If the product spec (or thesis) claims “images”, implement `appsUnderTest` with `image/helm/manifest` deployment references.
- Otherwise: adjust the written claim to “name-based app targeting” and clearly scope deployment as future work.

3) SMO-module integration is not REST-only (and that is OK)

- Corrected statement for this repo: communication between SMO modules and the rApp follows **O-RAN R1 integration patterns** and uses **Kafka-based messaging** where applicable.
- Action item: remove hard-coded endpoints/credentials and configure Kafka/R1 integration via config + Secrets.

## Component-by-component Cross-check

### A) Simulator Configuration (Cells + UEs)

Thesis claim:

- Simulator config defines **cells** (deployment scale, band, DL/UL ratio, number of cells, azimuth/tilt/height, geo location).
- Simulator config defines **UEs** (UE count, location, throughput, slice, QoS id, mobility model/speed).

Repository status: **mostly supported (conceptually)**.

- A VIAVI-oriented test spec exists at [Test-Automation-rApp/src/config/viavi_config/test_spec.json](../Test-Automation-rApp/src/config/viavi_config/test_spec.json).
- The parser reads simulator-related data and produces intermediate JSON artifacts in `temp_json/` (for later config generation).
- The VIAVI RIC Test configuration is updated by `update_rictest_config(...)` which applies the generated cell profiles and UE group configuration.

Mismatch details:

- The repo’s concrete keys and nesting are **VIAVI-oriented** (e.g., `testMetadata.configurationParameters`, `testMetadata.additionalContext.ueContexts`) rather than a clean “Simulator Configuration” object with the thesis table’s field names.
- Some thesis field names differ from implementation naming conventions (e.g., `UECount` in thesis vs `numberOfUE` in the sample spec).

### B) gNB Configuration

Thesis claim:

- gNB configuration is 3GPP-compliant and contains a set of gNB parameters (IDs, PCI/TAC, ARFCNs, channel bandwidth, SSB params, MCC/MNC, etc.).

Repository status: **partially supported**.

- The parser recognizes a `gNB Config` section embedded inside `configurationParameters` in the VIAVI sample spec.
- The repo can generate a TE&IV payload from a gNB config and write intermediate artifacts (e.g., input gNB config).

Mismatch details:

- The thesis table lists a **flat** set of gNB fields, but the repo expects/handles a **nested** model (e.g., `gNB-DU-Function`, `NR-Cell-DU`, `NR-Sector-Carrier` style structures). This is not a 1:1 match to the thesis table as written.
- Transport to TE&IV is not cleanly implemented as “REST” in the current code path; the existing sender uses Kafka and includes hard-coded values (see future work notes).

### C) Pass Criteria

Thesis claim:

- Pass criteria have: target name, condition, value, unit, scope.

Repository status: **supported (with caveats)**.

- Pass criteria are read from `testSpecifications[*].expectationTargets` and used during KPI evaluation.
- Some fields are used explicitly in config generation (e.g., selecting metric fields based on `targetScope`).

Mismatch details:

- The repo uses `targetValueRange` (range/list) rather than a single scalar “Target Value” in some code paths.

### D) Test Config (Interfaces, Apps, Images, Simulation Time)

Thesis claim:

- Test config includes **rApp images**, **xApp images**, **target interface**, and **simulation time**.

Repository status: **partially supported**, with a key mismatch.

- Target interfaces are supported via `testMetadata.interfaceUnderTest` and drive which validators run.
- App targets are provided as names via `testMetadata.ricappUnderTest`.

Mismatch details (important):

- The codebase does **not** implement a consistent “images list” model for deployment.
- The current “deployment” logic is name/list-based and uses an A1 policy-type pattern; it does not deploy apps from image references.
- Therefore, the thesis “images” claim is **not correct for the current repository state**.

## Overall Verdict

The thesis claim is correct at a **high-level conceptual decomposition**, but it is **not correct as a strict statement about the current repository’s implemented schema**.

The repo behaves more like:

- A **VIAVI-compatible test spec** format is the primary input.
- The pipeline produces intermediate artifacts and updates **VIAVI RIC Test config**.
- Interface validation and KPI evaluation are implemented.
- App deployment is **not image-driven** and is incomplete compared to the thesis description.

## Impact of the Mismatch

- Reproducibility risk: readers expecting a portable, simulator-agnostic “4-part test spec” will not be able to run the pipeline with only 3GPP/O-RAN fields.
- Portability risk: adding a second simulator (e.g., ns-3) becomes harder if the “test spec” is implicitly tied to VIAVI structures.
- Scientific claim risk: the paper’s “input model” is currently closer to a **desired architecture** than a description of the implemented code.

## Recommendations (to make the paper claim true)

1. Define a **canonical**, simulator-agnostic test spec (JSON Schema) with exactly the four components described in the thesis.
2. Implement a simulator adapter layer so VIAVI- and ns-3-specific knobs are handled outside the canonical spec.
3. Implement image-based deployment if the thesis claims image lists:
	 - define `appsUnderTest` with `name`, `type`, `image`, `helmChart` or `k8sManifest`, etc.
	 - update the deployment manager to deploy those artifacts.
4. Ensure that gNB/RAN configuration is represented in a **3GPP/O-RAN aligned model**, and map it to TE&IV payloads in an adapter/transformation step.

