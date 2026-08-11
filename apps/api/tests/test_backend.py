import pytest
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app import models
from app.services.prediction_engine import PredictionEngine
from app.services.context_engine import ContextEngine
from app.services.memory_service import MemoryService
from app.services.simulation_engine import SimulationEngine
from app.services.ai_provider import GeminiProvider

# In-memory database setup for testing
@pytest.fixture(name="db")
def db_fixture():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    try:
        yield db
    finally:
        db.close()
        engine.dispose()

def test_user_creation(db):
    user = models.User(name="Test User", daily_capacity_hours=8.0)
    db.add(user)
    db.commit()
    
    saved_user = db.query(models.User).filter(models.User.name == "Test User").first()
    assert saved_user is not None
    assert saved_user.daily_capacity_hours == 8.0

def test_prediction_engine_data_quality(db):
    # Empty DB has some default fallback quality
    dq = PredictionEngine.calculate_data_quality(db)
    assert "overall_quality_score" in dq
    assert dq["completeness"] == 1.0 # 0 active tasks means 100% complete estimates
    assert dq["consistency"] == 1.0 # 0 tasks means consistent

def test_task_rollover_probability_calculation(db):
    user = models.User(name="Test User", daily_capacity_hours=8.0)
    db.add(user)
    db.commit()
    
    # Create an active project
    goal = models.Goal(user_id=user.id, title="Test Goal")
    db.add(goal)
    db.commit()
    
    project = models.Project(goal_id=goal.id, title="Test Project")
    db.add(project)
    db.commit()
    
    # Task scheduled for today with 10 hours estimate (exceeds capacity of 8.0)
    task = models.Task(
        project_id=project.id,
        title="Big Task",
        estimated_duration=10.0,
        status="todo",
        priority=2,
        scheduled_date=datetime.utcnow().date()
    )
    db.add(task)
    db.commit()
    
    PredictionEngine.recalculate_all_predictions(db)
    
    pred = db.query(models.Prediction).filter(
        models.Prediction.prediction_type == "task_rollover",
        models.Prediction.target_entity_id == task.id
    ).first()
    
    assert pred is not None
    assert "rollover_probability" in pred.predicted_value
    # Workload > capacity, rollover prob should be relatively high
    prob = pred.predicted_value["rollover_probability"]
    assert 0.0 <= prob <= 1.0

def test_context_engine(db):
    user = models.User(name="Test User", daily_capacity_hours=6.0)
    db.add(user)
    db.commit()
    
    ctx = ContextEngine.calculate_context(db, datetime.utcnow(), user_energy=4)
    assert ctx["temporal"]["is_weekend"] is not None
    assert ctx["workload"]["capacity_hours"] == 6.0
    assert ctx["environmental"]["user_energy_level"] == 4

def test_memory_versioning(db):
    key = "morning_focus"
    content_v1 = "User focuses best between 9 AM and 11 AM."
    
    # Save V1
    m1 = MemoryService.save_versioned_semantic_fact(db, key, content_v1, confidence=0.9)
    assert m1.version == 1
    assert m1.status == "active"
    assert m1.content == content_v1
    
    # Save V2
    content_v2 = "User focuses best between 8 AM and 10 AM."
    m2 = MemoryService.save_versioned_semantic_fact(db, key, content_v2, confidence=0.95)
    
    db.refresh(m1)
    assert m1.status == "superseded"
    assert m1.valid_until is not None
    assert m2.version == 2
    assert m2.status == "active"
    assert m2.content == content_v2

def test_simulation_engine(db):
    # Setup baseline data
    user = models.User(name="Test User", daily_capacity_hours=8.0)
    db.add(user)
    db.commit()
    
    goal = models.Goal(user_id=user.id, title="Main Goal")
    db.add(goal)
    db.commit()
    
    project = models.Project(goal_id=goal.id, title="Main Project", status="active", deadline=datetime.utcnow() + timedelta(days=5))
    db.add(project)
    db.commit()
    
    # Add a task to Main Project
    task = models.Task(
        project_id=project.id,
        title="Existing Work",
        estimated_duration=4.0,
        status="todo",
        priority=3,
        scheduled_date=datetime.utcnow().date(),
        deadline=datetime.utcnow() + timedelta(days=3)
    )
    db.add(task)
    db.commit()
    
    # Run simulation adding a simulated project with 2 tasks (Total 6 hours)
    simulated_tasks = [
        {"title": "Sim Task 1", "estimated_duration": 3.0, "deadline_days_from_now": 4},
        {"title": "Sim Task 2", "estimated_duration": 3.0, "deadline_days_from_now": 4}
    ]
    
    sim_result = SimulationEngine.run_simulation(
        db=db,
        project_title="New Venture",
        tasks_data=simulated_tasks,
        target_goal_id=goal.id,
        target_deadline_days=5
    )
    
    assert "scenario_a_status_quo" in sim_result
    assert "scenario_b_projected" in sim_result
    assert sim_result["impact_diff"]["total_hours_added"] == 6.0
    # Assert database remains untouched
    assert db.query(models.Project).count() == 1 # Only original project exists
    assert db.query(models.Task).count() == 1 # Only original task exists

def test_ai_provider_missing_key():
    # Verify provider fails gracefully when API key is missing
    provider = GeminiProvider()
    provider.api_key = None # Explicitly clear
    res = provider.generate("hello")
    assert "[ERROR: GEMINI_API_KEY is missing" in res
