import uuid
from datetime import datetime
from sqlalchemy import Column, String, Float, DateTime, Integer, Boolean, ForeignKey, JSON, Date
from sqlalchemy.orm import relationship
from .database import Base

def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String, nullable=False)
    daily_capacity_hours = Column(Float, default=8.0)
    preferences = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    goals = relationship("Goal", back_populates="user", cascade="all, delete-orphan")

class Goal(Base):
    __tablename__ = "goals"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"))
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    importance = Column(String, default="medium")  # high, medium, low
    status = Column(String, default="active")       # active, achieved, abandoned
    progress = Column(Float, default=0.0)           # 0.0 to 1.0
    deadline = Column(DateTime, nullable=True)
    success_criteria = Column(String, nullable=True)
    dependencies = Column(JSON, default=list)       # Goal IDs
    constraints = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", back_populates="goals")
    projects = relationship("Project", back_populates="goal", cascade="all, delete-orphan")

class Project(Base):
    __tablename__ = "projects"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    goal_id = Column(String, ForeignKey("goals.id"))
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    status = Column(String, default="active")       # active, completed, delayed, canceled
    priority = Column(String, default="medium")     # high, medium, low
    deadline = Column(DateTime, nullable=True)
    milestones = Column(JSON, default=list)
    risks = Column(JSON, default=list)              # Risk logs
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    goal = relationship("Goal", back_populates="projects")
    tasks = relationship("Task", back_populates="project", cascade="all, delete-orphan")

class Task(Base):
    __tablename__ = "tasks"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    project_id = Column(String, ForeignKey("projects.id"))
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    priority = Column(Integer, default=2)            # 1 = low, 2 = medium, 3 = high
    status = Column(String, default="todo")          # todo, in_progress, completed
    estimated_duration = Column(Float, default=0.0)  # hours
    actual_duration = Column(Float, default=0.0)     # hours
    deadline = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    scheduled_date = Column(Date, nullable=True)     # For daily scheduling
    dependencies = Column(JSON, default=list)        # Task IDs
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    project = relationship("Project", back_populates="tasks")

class Activity(Base):
    __tablename__ = "activities"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    timestamp = Column(DateTime, default=datetime.utcnow)
    duration = Column(Float, default=0.0)            # hours
    category = Column(String, nullable=False)        # deep_work, meeting, administrative, health, leisure
    source = Column(String, default="user")          # user, calendar, integrations
    context = Column(JSON, default=dict)             # context payload
    participants = Column(JSON, default=list)
    outcome = Column(String, nullable=True)
    energy_level = Column(Integer, nullable=True)    # 1 to 5
    confidence = Column(Float, default=1.0)          # source confidence
    created_at = Column(DateTime, default=datetime.utcnow)

class Event(Base):
    __tablename__ = "events"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    event_type = Column(String, nullable=False)      # e.g., task.completed, project.created
    timestamp = Column(DateTime, default=datetime.utcnow)
    source = Column(String, default="system")        # system, user, external
    payload = Column(JSON, default=dict)             # structured change info
    context = Column(JSON, default=dict)             # C(t) context snapshot at event time
    confidence = Column(Float, default=1.0)
    created_at = Column(DateTime, default=datetime.utcnow)

class Memory(Base):
    __tablename__ = "memories"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    memory_type = Column(String, nullable=False)     # episodic, semantic, procedural, goal, prediction
    content = Column(String, nullable=False)
    source = Column(String, default="system")
    source_event_id = Column(String, nullable=True)  # Links memory to triggering event
    valid_from = Column(DateTime, default=datetime.utcnow)
    valid_until = Column(DateTime, nullable=True)
    confidence = Column(Float, default=1.0)
    status = Column(String, default="active")        # active, superseded, expired
    version = Column(Integer, default=1)
    extra_metadata = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)

class Prediction(Base):
    __tablename__ = "predictions"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    prediction_type = Column(String, nullable=False)  # deadline_risk, task_rollover, goal_trajectory
    target_entity_id = Column(String, nullable=False) # ID of task, project, or goal
    predicted_value = Column(JSON, nullable=False)    # Predicted outcome or metric value
    confidence = Column(Float, default=1.0)          # Data quality adjusted confidence
    evidence = Column(JSON, default=dict)             # Contributing factors / feature weights
    provenance = Column(JSON, default=dict)           # Historical data sources used
    created_at = Column(DateTime, default=datetime.utcnow)
    
    outcomes = relationship("PredictionOutcome", back_populates="prediction", cascade="all, delete-orphan")

class PredictionOutcome(Base):
    __tablename__ = "prediction_outcomes"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    prediction_id = Column(String, ForeignKey("predictions.id"))
    actual_value = Column(JSON, nullable=False)
    evaluated_at = Column(DateTime, default=datetime.utcnow)
    error_metric = Column(Float, nullable=True)       # calculation of prediction error
    is_accurate = Column(Boolean, nullable=True)
    feedback = Column(String, nullable=True)          # Optional text or rating
    
    prediction = relationship("Prediction", back_populates="outcomes")

class Recommendation(Base):
    __tablename__ = "recommendations"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    text = Column(String, nullable=False)
    category = Column(String, nullable=False)        # workload, deadline, capacity, habit
    priority = Column(String, default="medium")      # high, medium, low
    status = Column(String, default="pending")       # pending, accepted, dismissed, expired, completed
    trigger_reason = Column(String, nullable=True)
    provenance = Column(JSON, default=dict)           # Input data tracing
    confidence = Column(Float, default=1.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Feedback(Base):
    __tablename__ = "feedback"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    entity_type = Column(String, nullable=False)     # prediction, recommendation, ai_response, simulation
    entity_id = Column(String, nullable=False)       # UUID or hash of entity
    rating = Column(Integer, nullable=False)         # 1 to 5 stars
    comments = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Snapshot(Base):
    __tablename__ = "snapshots"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    timestamp = Column(DateTime, default=datetime.utcnow)
    snapshot_type = Column(String, default="daily")  # daily, weekly, custom
    state_payload = Column(JSON, nullable=False)     # Serialized twin state
    created_at = Column(DateTime, default=datetime.utcnow)
