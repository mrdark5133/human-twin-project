# AI-Driven Human - Updated Implementation Plan

This implementation plan incorporates all 21 improvements requested to establish a robust, database-grounded personal Digital Twin.

---

## Technical Specifications & Architecture

### 1. Database Layer (authoritative source of truth)
We will use **SQLite + SQLAlchemy** for portability. The LLM has read access via API tools but **cannot** silently write to the database. All state mutations must happen through formal API endpoints, which automatically trigger **Events** and log audits.

#### Updated Database Models:
- **`User` / `Profile`**: `id` (UUID), `name`, `daily_capacity_hours` (default: 8.0), `preferences` (JSON), `created_at`, `updated_at`.
- **`Goal`**: `id`, `title`, `description`, `deadline`, `status` (active, achieved, abandoned), `progress` (0.0 to 1.0), `importance` (high, medium, low), `created_at`, `updated_at`.
- **`Project`**: `id`, `goal_id`, `title`, `description`, `deadline`, `status`, `priority`, `risks` (JSON), `created_at`, `updated_at`.
- **`Task`**: `id`, `project_id`, `title`, `description`, `status` (todo, in_progress, completed), `priority` (1 to 3), `estimated_duration` (hours), `actual_duration` (hours), `deadline`, `completed_at`, `scheduled_date`, `created_at`, `updated_at`.
- **`Activity`**: `id`, `timestamp`, `duration` (hours), `category` (deep_work, meeting, administrative, health, leisure), `source`, `context` (JSON), `outcome`, `energy_level` (1 to 5), `created_at`.
- **`Event`**: `id` (UUID), `event_type` (e.g. `task.completed`, `goal.created`), `timestamp`, `source` (system, user, external), `payload` (JSON), `context` (JSON - temporal, workload, etc.), `confidence` (0.0 to 1.0), `created_at`.
- **`Memory`**: `id`, `memory_type` (episodic, semantic, procedural, goal, prediction), `content` (text), `source`, `source_event_id`, `valid_from`, `valid_until`, `confidence` (0.0 to 1.0), `status` (active, superseded, expired), `version` (int), `metadata` (JSON), `created_at`.
- **`Prediction`**: `id`, `prediction_type` (deadline_risk, task_rollover, goal_trajectory), `target_entity_id`, `predicted_value` (JSON), `confidence` (0.0 to 1.0), `evidence` (JSON contributing factors), `provenance` (JSON data sources/features used), `created_at`.
- **`PredictionOutcome`**: `id`, `prediction_id`, `actual_value` (JSON), `evaluated_at`, `error_metric` (float), `is_accurate` (bool), `feedback` (text/rating).
- **`Recommendation`**: `id`, `text`, `category`, `priority`, `status` (pending, accepted, dismissed, expired, completed), `trigger_reason`, `provenance` (JSON inputs), `confidence` (0.0 to 1.0), `created_at`, `updated_at`.
- **`Feedback`**: `id`, `entity_type` (prediction, recommendation, ai_response, simulation), `entity_id` (UUID or hash), `rating` (1 to 5), `comments`, `created_at`.
- **`Snapshot`**: `id` (UUID), `timestamp`, `snapshot_type` (daily, weekly, custom), `state_payload` (JSON containing serialized goal progress, tasks completed, workload, capacity metrics), `created_at`.

### 2. Context & Data Quality Engine
- **Data-Quality Assessment**:
  Before running any predictions, the system computes quality metrics:
  - **Completeness**: Fraction of tasks with valid duration estimates (goal is 100%).
  - **Freshness**: Hours since the last activity or task check-in.
  - **Consistency**: Overlapping events or task states.
  - **Coverage**: Days with logged activities in the current evaluation window.
  - *Mitigation*: If coverage is < 5 days or completeness < 50%, prediction confidence is scaled down proportionally, and the engine flags "Insufficient data to predict with high confidence".

- **Context (`C(t)`) Calculation**:
  For any event, the system fetches:
  - *Workload Load*: (Sum of task estimates scheduled for $t$ + meeting durations) / User Daily Capacity.
  - *Recent meeting overhead*: Meeting activities duration over the last 3 days.
  - *Contextual factors*: Flags like weekend work, evening hours, or low energy levels.

### 3. Prediction Engine (Heuristics with Traceability)
- **Task Rollover Probability**: Predicts rollover of task $T$ scheduled for $D$:
  $$P(\text{rollover}) = \text{logistic}(1.5 \cdot \text{workload\_load} + 0.5 \cdot \text{duration} - 1.0 \cdot \text{priority} + 2.0 \cdot \text{historical\_rollover\_rate})$$
  - Exposes contributing factors (e.g. "Workload is 1.5x capacity (60% weight)", "Meeting hours exceeded 4h (20% weight)").
- **Deadline Risk**: Ratio of expected time remaining vs actual time remaining.
- **Goal Trajectory**: Calculates trajectory flags (`on_track`, `at_risk`, etc.) with clear data triggers.

### 4. Simulation Engine (Isomorphic State Modeling)
- Simulates scenarios on a *copy* of the current active state in-memory.
- Merges existing database tasks with projected ones.
- **Never** writes simulation updates to actual goals, tasks, or activities tables. Output displays a visual projection comparison.

### 5. Memory Engine (Versioned Facts)
- When a semantic or procedural fact updates (e.g., "User is most focused in mornings"), the existing memory row is updated to `status = superseded`, and `valid_until` is set to current time.
- A new versioned row is inserted with `version = previous_version + 1` and `valid_from = current_time`.

### 6. AI Orchestrator & Provider Abstraction
We will define an `AIProvider` base interface to abstract LLM calls.
```python
class AIProvider(ABC):
    @abstractmethod
    def generate(self, prompt: str, system_instruction: str = None, tools: list = None) -> dict:
        pass
```
Configuration is loaded via environment variables:
- `AI_PROVIDER` (e.g. `gemini`)
- `AI_MODEL` (e.g. `gemini-2.5-flash` or similar)
- `GEMINI_API_KEY` (secret)

The system mounts tools for the AI to query endpoints:
- `get_current_twin_state()`
- `get_predictions()`
- `get_life_brief()`
- `simulate_scenario(change)`

The orchestrator enforces response formats separated into:
- **FACT**: Authenticated database values.
- **INFERENCE**: Context-enriched explanations.
- **PREDICTION**: Output of the prediction models.
- **RECOMMENDATION**: Action items generated by rules/prescriptions.

---

## Verification & Test Suites
- **Unit Tests (`tests/unit/`)**: Test database relations, prediction formulas, context-enrichment calculations, and versioned memory increments.
- **Integration Tests (`tests/integration/`)**: Test event subscribers, API CRUD operations, simulation dry-runs, and mock LLM calls.
- **End-to-End validation (`tests/e2e/`)**: Execute full scenarios: creation of profile $\rightarrow$ active goals $\rightarrow$ projects $\rightarrow$ tasks $\rightarrow$ mock activities $\rightarrow$ prediction trigger $\rightarrow$ "Life Brief" query $\rightarrow$ feedback recording.
