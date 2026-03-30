# 📋 Study Plan — Online Internship (TEEP)
**Topic:** Automatic WiFi/ns-3 Simulation using TA rApp  
**Period:** March 13 – June 24, 2026  
**Name:** Nelson Laurensius

---

## Overview

| Phase | Period | Goal | Deliverable |
|-------|--------|------|-------------|
| 1 | Mar 13 – Mar 31 | Study TA, ES, HO rApps | Repo notes |
| 2 | Mar 20 – Apr 15 | Define 3GPP-compliant parameters table | Parameters table document |
| 3 | Apr 01 – Apr 20 | Draft class diagrams | UML class diagram set |
| 4 | Apr 21 – May 10 | Draft Adapter & Abstract Factory blueprints | Design pattern blueprints |
| 5 | May 11 – May 31 | Prepare repo documentation draft | Sphinx/Doxygen + Mermaid docs |
| 6 | Jun 01 – Jun 20 | Prepare simulation scenario blueprints & KPI flows | Simulation design document |
| 7 | Jun 21 – Jun 24 | Finalize all design documents | Final document package |

---

## Phase 1 — Repo Study
**Mar 13 – Mar 31 · 2.5 weeks**

### Goal
Gain access to and deeply understand the three rApp/xApp repositories.

### Weekly Breakdown

**Week 1 (Mar 13–20)**
- [x] Clone / duplicate all three repos to your own GitHub account
- [x] Read all README files for TA rApp, ES rApp, and HO-xApp
- [x] Understand the high-level purpose of each application

**Week 2 (Mar 20–31)**
- [x] Study source code structure of each repo (folder by folder)
- [x] Understand the architecture: SMO → Non-RT RIC → Near-RT RIC → gNB
- [x] Understand how rApps are deployed (Docker + Helm)
- [x] Understand the three O-RAN interfaces: O1, A1, E2

### Key Concepts to Learn
- O-RAN architecture (SMO, Non-RT RIC, Near-RT RIC)
- Difference between xApp (near-real-time) and rApp (non-real-time)
- TA rApp main workflow: test spec → config generation → simulation → KPI comparison
- ES rApp algorithm: read KPI → ML inference → turn off cell via NETCONF
- HO-xApp: traffic steering using RMR + SDL + A1/E2

### Deliverable
> 📄 **Phase 1 Study Notes** 

---

## Phase 2 — 3GPP-Compliant Parameters Table
**Mar 20 – Apr 15 · ~3.5 weeks** *(overlaps with Phase 1)*

### Goal
Identify and document all input/output parameters used by the three applications, mapped to their 3GPP and O-RAN standard references.

### Weekly Breakdown

**Week 1 (Mar 20–31)**
- [ ] List all parameters currently used in ES rApp source code (`data.py`, `main.py`)
- [ ] List all parameters used in HO-xApp (`ts_xapp.cpp`)
- [ ] List all parameters referenced in TA rApp (`generate_cell_config.py`, `generate_ue_config.py`)

**Week 2 (Apr 1–7)**
- [ ] Map each parameter to its 3GPP TS 28.552 definition
- [ ] Find O-RAN references (O-RAN.WG2, O-RAN.WG10) for each parameter where applicable
- [ ] Add ns-3 mapping column (what the equivalent is in ns-3 simulation)

**Week 3 (Apr 8–15)**
- [ ] Draft final table with all columns filled
- [ ] Review and validate entries against the standard document
- [ ] Add a short description for each parameter

### Table Format (target)

| Parameter Name | Description | Target Entity | 3GPP TS 28.552 Ref | O-RAN Ref | Unit | Used In |
|---|---|---|---|---|---|---|
| `DRB_UEThpDl` | Avg downlink throughput | Cell, UE, QoS | §5.1.1.3.1 | — | Gbps | ES rApp |
| `PEE.AvgPower` | Avg power consumed | Cell | §5.1.1.19.2.1 | — | Watts | ES rApp |
| `RRU_PrbTotDl` | DL PRB usage (%) | Cell, mMIMO | §5.1.1.2.1 | — | % | ES rApp |
| `RRC.ConnMean` | Avg number of RRC connections | Cell | §5.1.1.1.1 | — | count | ES rApp |
| *(add more...)* | | | | | | |

### Deliverable
> 📄 **3GPP Parameters Table** document (spreadsheet or markdown table)
> 📄 **Phase 2 Study Notes** 

---

## Phase 3 — Class Diagrams
**Apr 1 – Apr 20 · 3 weeks**

### Goal
Design UML class diagrams that restructure the three apps using proper OOP principles, preparing for the refactoring phase onsite.

### Sub-tasks (as specified by mentor)

#### 3a. 3GPP-Compliant Parameters Table in OOP Context
Map Phase 2 parameters into class attributes (i.e., which class owns which parameter).

#### 3b. OOP Structuring Table & Relationships
Create a table listing each class, its responsibility, and its relationship to other classes (composition, aggregation, inheritance, association).

| Class | Responsibility | Relationship |
|---|---|---|
| `ESrApp` | Orchestrate energy saving loop | Aggregates `Database`, `MLClient`, `NetconfClient`, `PolicyManager` |
| `Database` | Read KPI data | Used by `ESrApp` |
| `MLClient` | Send data to ML rApp, receive predictions | Used by `ESrApp` |
| *(add more...)* | | |

#### 3c. Functions for Each Class
List every method/function each class should have, with input and return types.

| Class | Method | Input | Output | Description |
|---|---|---|---|---|
| `ESrApp` | `run()` | — | — | Main loop |
| `ESrApp` | `inference()` | — | — | Read → infer → act |
| `Database` | `read_data()` | — | `DataFrame` | Fetch KPI from DB |
| *(add more...)* | | | | |

#### 3d. Model & Controller Aggregation
Separate classes into **Model** (data/logic) and **Controller** (orchestration/flow) following MVC or similar patterns.

#### 3e. Class Relationship Diagram (UML)
Draw the final UML class diagram using **Mermaid** syntax. Example:

```mermaid
classDiagram
    class ESrApp {
        +DatabaseClient db
        +MLClient ml
        +NetconfClient netconf
        +PolicyManager policy
        +run()
        +inference()
    }
    ESrApp --> DatabaseClient
    ESrApp --> MLClient
    ESrApp --> NetconfClient
    ESrApp --> PolicyManager
```

### Weekly Breakdown

**Week 1 (Apr 1–7):** Sub-tasks 3a and 3b  
**Week 2 (Apr 8–14):** Sub-tasks 3c and 3d  
**Week 3 (Apr 15–20):** Sub-task 3e — finalize UML diagram for all three apps

### Deliverable
> 📄 **Class Diagram Document** — OOP structuring tables + Mermaid UML diagrams for TA rApp, ES rApp, and HO-xApp
> 📄 **Phase 3 Study Notes** 

---

## Phase 4 — Adapter & Abstract Factory Design Blueprints
**Apr 21 – May 10 · 3 weeks**

### Goal
Design two software design patterns that will be implemented during the onsite phase.

---

### Adapter Pattern

**Problem it solves:** TA rApp currently couples its logic directly to VIAVI (a specific simulator). If you want to also support ns-3, you'd need to rewrite the whole simulator controller.

**Solution:** Create a common `SimulatorAdapter` interface. Each simulator (VIAVI, ns-3) implements this interface. The main logic doesn't change.

```
         ┌──────────────────────┐
         │   SimulatorAdapter   │  ← Abstract interface
         │  + start_simulation()│
         │  + stop_simulation() │
         └──────────┬───────────┘
                    │
        ┌───────────┴───────────┐
        │                       │
┌───────▼───────┐     ┌─────────▼──────┐
│  ViaviAdapter │     │  NS3Adapter    │
│ (existing)    │     │ (your new work)│
└───────────────┘     └────────────────┘
```

**Blueprint tasks:**
- [ ] Define the `SimulatorAdapter` abstract interface (methods, parameters, return types)
- [ ] Map current VIAVI controller functions to adapter methods
- [ ] Design `NS3Adapter` — what ns-3 API calls will replace each VIAVI call?

---

### Abstract Factory Pattern

**Problem it solves:** Creating different types of simulation objects (cells, UEs, scenario configs) for different simulation environments requires many if-else branches.

**Solution:** Each environment (VIAVI, ns-3, WiFi) has its own Factory that knows how to create the right objects.

```
     ┌───────────────────────┐
     │   SimulationFactory   │  ← Abstract factory
     │  + create_cell()      │
     │  + create_ue()        │
     │  + create_scenario()  │
     └──────────┬────────────┘
                │
    ┌───────────┴───────────┐
    │                       │
┌───▼──────────┐    ┌───────▼──────────┐
│ ViaviFactory │    │   NS3Factory     │
│ (existing)   │    │  (your new work) │
└──────────────┘    └──────────────────┘
```

**Blueprint tasks:**
- [ ] Define the `SimulationFactory` abstract interface
- [ ] Design concrete `NS3Factory` class — how will each object be created for ns-3?
- [ ] Write pseudocode for each factory method

### Weekly Breakdown

**Week 1 (Apr 21–27):** Research design patterns, draft Adapter blueprint  
**Week 2 (Apr 28–May 4):** Draft Abstract Factory blueprint  
**Week 3 (May 5–10):** Review both blueprints, add Mermaid diagrams, finalize

### Deliverable
> 📄 **Design Pattern Blueprints** — Adapter + Abstract Factory with interface definitions, Mermaid diagrams, and pseudocode
> 📄 **Phase 4 Study Notes** 

---

## Phase 5 — Repository Documentation Draft
**May 11 – May 31 · 3 weeks**

### Goal
Prepare documentation for the codebase using documentation tools and diagrams, ready for the refactored code onsite.

### Tools to Use

| Tool | Purpose |
|------|---------|
| **Sphinx** (Python) | Auto-generate HTML docs from Python docstrings |
| **Doxygen** (C++) | Auto-generate HTML docs from C++ comments (HO-xApp) |
| **Mermaid** | Embed diagrams (class, sequence, flowchart) in Markdown |

### Weekly Breakdown

**Week 1 (May 11–17):** Learn Sphinx basics; write docstrings for ES rApp classes  
**Week 2 (May 18–24):** Learn Doxygen basics; write documentation comments for HO-xApp; add Mermaid sequence diagrams  
**Week 3 (May 25–31):** Document TA rApp framework; assemble all docs into a unified structure

### Documentation Structure (target)

```
docs/
├── index.rst / index.md       ← Entry point
├── architecture.md            ← System architecture overview
├── ta_rapp/
│   ├── overview.md
│   ├── class_diagram.md       ← From Phase 3
│   └── api_reference.md       ← From Sphinx
├── es_rapp/
│   ├── overview.md
│   └── api_reference.md
└── ho_xapp/
    ├── overview.md
    └── api_reference.md       ← From Doxygen
```

### Deliverable
> 📄 **Documentation Draft** — Sphinx/Doxygen config + Mermaid diagram files
> 📄 **Phase 5 Study Notes** 

---

## Phase 6 — Simulation Scenario Blueprints & KPI Flows
**Jun 1 – Jun 20 · 3 weeks**

### Goal
Design the WiFi/ns-3 simulation scenarios that will be implemented onsite. Define what will be simulated, how KPIs will be collected, and what success looks like.

### Simulation Scenarios to Design

| Scenario | Description |
|----------|-------------|
| **Baseline** | Normal cell operation, no rApp active |
| **Energy Saving** | ES rApp shuts down low-load cells; measure energy & throughput impact |
| **Handover** | STA (WiFi station) moves between cells; HO-xApp triggers handover |
| **Extended 52-cell** | Larger network scenario for scalability testing |

### KPI Flow Design

For each scenario, define:
1. **Input KPIs** — what data flows into the rApp
2. **Decision Logic** — what algorithm runs
3. **Output Actions** — what the rApp does
4. **Measurement KPIs** — what metrics prove the rApp worked

Example KPI flow for ES scenario:
```
[ns-3] → DRB_UEThpDl, PEE.AvgPower, RRU_PrbTotDl
                    ↓
           [ES rApp Algorithm]
                    ↓
         Turn off cell X (NETCONF)
                    ↓
  Measure: ΔEnergy saved, ΔQOS impact
```

### Weekly Breakdown

**Week 1 (Jun 1–7):** Design baseline and energy saving scenarios  
**Week 2 (Jun 8–14):** Design handover and extended 52-cell scenarios  
**Week 3 (Jun 15–20):** Write KPI flow diagrams in Mermaid; finalize all blueprints

### Deliverable
> 📄 **Simulation Scenario Document** — scenario descriptions + KPI flow diagrams (Mermaid)
> 📄 **Phase 6 Study Notes** 

---

## Phase 7 — Finalization
**Jun 21 – Jun 24 · 4 days**

### Goal
Package and finalize all design documents produced during the online phase for handover to onsite implementation.

### Tasks
- [ ] Review and cross-check all documents (Phase 2–6) for consistency
- [ ] Ensure all Mermaid diagrams render correctly
- [ ] Compile documents into a single structured folder / repo
- [ ] Submit final document package to professor

### Final Document Checklist
- [ ] 3GPP Parameters Table
- [ ] OOP Structuring Tables + UML Class Diagrams
- [ ] Adapter Pattern Blueprint
- [ ] Abstract Factory Pattern Blueprint
- [ ] Documentation Draft (Sphinx/Doxygen + Mermaid)
- [ ] Simulation Scenario Blueprints & KPI Flows

---


