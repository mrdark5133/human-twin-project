from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, date

# ----------------- User Schemas -----------------
class UserBase(BaseModel):
    name: str
    daily_capacity_hours: float = 8.0
    preferences: Dict[str, Any] = Field(default_factory=dict)

class UserCreate(UserBase):
    pass

class UserResponse(UserBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# ----------------- Task Schemas -----------------
class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    priority: int = 2  # 1 = low, 2 = medium, 3 = high
    status: str = "todo"  # todo, in_progress, completed
    estimated_duration: float = 0.0
    actual_duration: float = 0.0
    deadline: Optional[datetime] = None
    scheduled_date: Optional[date] = None
    dependencies: List[str] = Field(default_factory=list)

class TaskCreate(TaskBase):
    pass

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[int] = None
    status: Optional[str] = None
    estimated_duration: Optional[float] = None
    actual_duration: Optional[float] = None
    deadline: Optional[datetime] = None
    scheduled_date: Optional[date] = None
    dependencies: Optional[List[str]] = None

class TaskResponse(TaskBase):
    id: str
    project_id: str
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# ----------------- Project Schemas -----------------
class ProjectBase(BaseModel):
    title: str
    description: Optional[str] = None
    status: str = "active"
    priority: str = "medium"
    deadline: Optional[datetime] = None
    milestones: List[Dict[str, Any]] = Field(default_factory=list)
    risks: List[Dict[str, Any]] = Field(default_factory=list)

class ProjectCreate(ProjectBase):
    pass

class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    deadline: Optional[datetime] = None
    milestones: Optional[List[Dict[str, Any]]] = None
    risks: Optional[List[Dict[str, Any]]] = None

class ProjectResponse(ProjectBase):
    id: str
    goal_id: str
    created_at: datetime
    updated_at: datetime
    tasks: List[TaskResponse] = []

    class Config:
        from_attributes = True

# ----------------- Goal Schemas -----------------
class GoalBase(BaseModel):
    title: str
    description: Optional[str] = None
    importance: str = "medium"
    status: str = "active"
    progress: float = 0.0
    deadline: Optional[datetime] = None
    success_criteria: Optional[str] = None
    dependencies: List[str] = Field(default_factory=list)
    constraints: List[str] = Field(default_factory=list)

class GoalCreate(GoalBase):
    pass

class GoalUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    importance: Optional[str] = None
    status: Optional[str] = None
    progress: Optional[float] = None
    deadline: Optional[datetime] = None
    success_criteria: Optional[str] = None
    dependencies: Optional[List[str]] = None
    constraints: Optional[List[str]] = None

class GoalResponse(GoalBase):
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime
    projects: List[ProjectResponse] = []

    class Config:
        from_attributes = True

# ----------------- Activity Schemas -----------------
class ActivityBase(BaseModel):
    duration: float
    category: str  # deep_work, meeting, administrative, health, leisure
    source: str = "user"
    context: Dict[str, Any] = Field(default_factory=dict)
    participants: List[str] = Field(default_factory=list)
    outcome: Optional[str] = None
    energy_level: Optional[int] = None
    confidence: float = 1.0

class ActivityCreate(ActivityBase):
    timestamp: Optional[datetime] = None

class ActivityResponse(ActivityBase):
    id: str
    timestamp: datetime
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- Event Schemas -----------------
class EventResponse(BaseModel):
    id: str
    event_type: str
    timestamp: datetime
    source: str
    payload: Dict[str, Any]
    context: Dict[str, Any]
    confidence: float
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- Memory Schemas -----------------
class MemoryBase(BaseModel):
    memory_type: str  # episodic, semantic, procedural, goal, prediction
    content: str
    source: str = "system"
    source_event_id: Optional[str] = None
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    confidence: float = 1.0
    status: str = "active"
    version: int = 1
    extra_metadata: Dict[str, Any] = Field(default_factory=dict)

class MemoryCreate(MemoryBase):
    pass

class MemoryResponse(MemoryBase):
    id: str
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- Prediction Schemas -----------------
class PredictionResponse(BaseModel):
    id: str
    prediction_type: str
    target_entity_id: str
    predicted_value: Any
    confidence: float
    evidence: Dict[str, Any]
    provenance: Dict[str, Any]
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- PredictionOutcome Schemas -----------------
class PredictionOutcomeCreate(BaseModel):
    prediction_id: str
    actual_value: Any
    error_metric: Optional[float] = None
    is_accurate: Optional[bool] = None
    feedback: Optional[str] = None

class PredictionOutcomeResponse(PredictionOutcomeCreate):
    id: str
    evaluated_at: datetime

    class Config:
        from_attributes = True

# ----------------- Recommendation Schemas -----------------
class RecommendationUpdate(BaseModel):
    status: str  # accepted, dismissed, expired, completed

class RecommendationResponse(BaseModel):
    id: str
    text: str
    category: str
    priority: str
    status: str
    trigger_reason: Optional[str] = None
    provenance: Dict[str, Any]
    confidence: float
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# ----------------- Feedback Schemas -----------------
class FeedbackCreate(BaseModel):
    entity_type: str  # prediction, recommendation, ai_response, simulation
    entity_id: str
    rating: int = Field(..., ge=1, le=5)
    comments: Optional[str] = None

class FeedbackResponse(FeedbackCreate):
    id: str
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- Snapshot Schemas -----------------
class SnapshotResponse(BaseModel):
    id: str
    timestamp: datetime
    snapshot_type: str
    state_payload: Dict[str, Any]
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- Simulation Schemas -----------------
class SimulationRequest(BaseModel):
    title: str
    tasks: List[Dict[str, Any]] = Field(default_factory=list) # [{'title': str, 'estimated_duration': float, 'deadline_days_from_now': int}]
    target_goal_id: Optional[str] = None
    target_deadline_days_from_now: Optional[int] = None

class SimulationResponse(BaseModel):
    scenario_a_status_quo: Dict[str, Any]
    scenario_b_projected: Dict[str, Any]
    impact_diff: Dict[str, Any]
    recommendation: str

# ----------------- AI Chat Schemas -----------------
class ChatRequest(BaseModel):
    message: str
    energy_level: Optional[int] = None  # environmental/mood context input

class ChatResponse(BaseModel):
    response: str
    fact: str
    inference: str
    prediction: str
    recommendation: str
    simulation: Optional[str] = None
