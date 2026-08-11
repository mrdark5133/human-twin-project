# AI-Driven Human - System Architecture

This document describes the modules, event pipelines, and design constraints of the AI-Driven Human Personal Digital Twin.

---

## Conceptual Block Diagram

```mermaid
graph TD
    User([User]) <--> Frontend[React/Vite Dashboard & Chat UI]
    Frontend <--> API_Layer[FastAPI Endpoints]
    
    subgraph Backend [FastAPI Backend Server]
        API_Layer <--> State_Service[Digital Twin State Service]
        API_Layer <--> Simulation_Engine[Simulation Engine]
        API_Layer <--> AI_Orch[AI Orchestrator]
        
        State_Service <--> Database[(Authoritative SQLite DB)]
        
        Event_Service[Event Service] --> Context_Engine[Context Engine]
        Context_Engine --> Memory_Service[Memory Service]
        Context_Engine --> Prediction_Engine[Prediction Engine]
        
        Database -.-> Event_Service
        Prediction_Engine -.-> Database
        Memory_Service -.-> Database
    end
    
    subgraph AI_Core [AI Core]
        AI_Orch <--> AI_Prov[AI Provider Abstraction]
        AI_Prov <--> Gemini_API[Gemini API]
    end
```

---

## Key Design Patterns & Guidelines

### 1. Database-First State Authority
* The database (SQLite) is the **sole source of truth**.
* The LLM **cannot** execute SQL queries or write to the database directly.
* The LLM interacts with the state via tools/endpoints that wrap the business logic.
* Every state modification generates a structured **Event** in the database.

### 2. Digital Twin Snapshots
* At scheduled points (daily/weekly) or upon manual trigger, a serialized state of the twin (goals, projects, workloads, capacity metrics) is saved into the `Snapshot` table.
* This allows comparison of goal progress, workload velocity, and rollover rates across different dates.

### 3. Versioned Memory System
* Semantic and procedural facts are versioned:
  ```
  [Memory Table]
  - id: UUID
  - memory_type: semantic
  - content: "User is most focused in mornings"
  - version: 1
  - valid_from: 2026-08-11T00:00:00Z
  - valid_until: 2026-08-12T14:30:00Z
  - status: superseded
  ```
* When an update happens, the old record is flagged as `superseded` and a new record with `version = 2`, `valid_from = current_time`, `valid_until = NULL`, `status = active` is written.

### 4. Ephemeral Simulations
* Simulations are run by cloning the current active database objects into memory or a temporary SQLite connection context, modifying the database copy, and re-running the predictions.
* The main database tables are **never** mutated during simulation.

### 5. Prediction Traceability & Data Quality
* Predictions are saved with:
  * `evidence` (JSON): The specific values contributing to the prediction.
  * `provenance` (JSON): Source datasets, IDs of tasks/activities utilized.
* Data quality is calculated (completeness, freshness, consistency, coverage) and used to penalize prediction confidence when data is insufficient.

### 6. Separation of Concerns in AI Responses
* Every response sent to the user must divide the analysis into:
  * **FACT**: Verifiable raw data from the twin state (e.g. Completed 3/5 tasks).
  * **INFERENCE**: Sub-context explanations (e.g. Missed tasks coincided with a 6-hour meeting day).
  * **PREDICTION**: Estimates from the prediction models (e.g. 40% rollover risk).
  * **RECOMMENDATION**: Suggested user actions (e.g. Schedule a 2-hour focus block tomorrow).
  * **SIMULATION**: Conditional outputs of what-if scenarios (e.g. Accepting Project X would increase Project Y risk to 75%).
