from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from ..database import get_db
from .. import models, schemas
from ..services.analytics_engine import AnalyticsEngine
from ..services.prediction_engine import PredictionEngine
from ..services.simulation_engine import SimulationEngine
from ..services.ai_orchestrator import AIOrchestrator
from ..services.event_service import EventService

router = APIRouter()

# ----------------- Twin State & Snapshots -----------------
@router.get("/twin/state")
def get_twin_state(db: Session = Depends(get_db)):
    return AIOrchestrator.get_structured_context_data(db)

@router.post("/twin/snapshot", response_model=schemas.SnapshotResponse)
def create_twin_snapshot(snapshot_type: str = "custom", db: Session = Depends(get_db)):
    return EventService.create_snapshot(db, snapshot_type)

@router.get("/twin/history", response_model=List[schemas.SnapshotResponse])
def get_snapshot_history(db: Session = Depends(get_db)):
    return db.query(models.Snapshot).order_by(models.Snapshot.timestamp.desc()).all()

# ----------------- Analytics Endpoints -----------------
@router.get("/analytics/workload")
def get_workload_analysis(db: Session = Depends(get_db)):
    # Generates Level 1 Descriptive and Level 2 Diagnostic analysis
    analysis = AnalyticsEngine.get_workload_analysis(db)
    # Check and generate Level 4 Recommendations dynamically
    AnalyticsEngine.check_and_generate_prescriptions(db)
    return analysis

@router.get("/analytics/goals")
def get_goals_analysis(db: Session = Depends(get_db)):
    return AnalyticsEngine.get_goal_progress_analysis(db)

# ----------------- Prediction Endpoints -----------------
@router.get("/predictions", response_model=List[schemas.PredictionResponse])
def get_predictions(db: Session = Depends(get_db)):
    PredictionEngine.recalculate_all_predictions(db)
    return db.query(models.Prediction).order_by(models.Prediction.created_at.desc()).all()

@router.get("/predictions/quality")
def get_data_quality(db: Session = Depends(get_db)):
    return PredictionEngine.calculate_data_quality(db)

# ----------------- Recommendation Endpoints -----------------
@router.get("/recommendations", response_model=List[schemas.RecommendationResponse])
def get_recommendations(db: Session = Depends(get_db)):
    # Regenerate any workload/meeting prescriptions
    AnalyticsEngine.check_and_generate_prescriptions(db)
    return db.query(models.Recommendation).order_by(models.Recommendation.created_at.desc()).all()

@router.patch("/recommendations/{rec_id}", response_model=schemas.RecommendationResponse)
def update_recommendation(rec_id: str, rec_update: schemas.RecommendationUpdate, db: Session = Depends(get_db)):
    rec = db.query(models.Recommendation).filter(models.Recommendation.id == rec_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")
        
    rec.status = rec_update.status
    db.commit()
    db.refresh(rec)
    return rec

# ----------------- Simulation Endpoint -----------------
@router.post("/simulations", response_model=schemas.SimulationResponse)
def run_simulation(req: schemas.SimulationRequest, db: Session = Depends(get_db)):
    # Evaluate simulated additions on a cloned DB copy
    deadline_days = req.target_deadline_days_from_now or 7
    result = SimulationEngine.run_simulation(
        db=db,
        project_title=req.title,
        tasks_data=req.tasks,
        target_goal_id=req.target_goal_id,
        target_deadline_days=deadline_days
    )
    return result

# ----------------- AI Chat & Brief Endpoints -----------------
@router.post("/ai/chat", response_model=schemas.ChatResponse)
def ask_twin(req: schemas.ChatRequest, db: Session = Depends(get_db)):
    response_data = AIOrchestrator.ask_twin(
        db=db,
        message=req.message,
        energy_level=req.energy_level
    )
    return response_data

@router.get("/ai/brief", response_model=schemas.ChatResponse)
def get_life_brief(db: Session = Depends(get_db)):
    return AIOrchestrator.get_life_brief(db)

# ----------------- Feedback Endpoint -----------------
@router.post("/feedback", response_model=schemas.FeedbackResponse)
def submit_feedback(req: schemas.FeedbackCreate, db: Session = Depends(get_db)):
    db_feedback = models.Feedback(
        entity_type=req.entity_type,
        entity_id=req.entity_id,
        rating=req.rating,
        comments=req.comments
    )
    db.add(db_feedback)
    db.commit()
    db.refresh(db_feedback)
    return db_feedback
