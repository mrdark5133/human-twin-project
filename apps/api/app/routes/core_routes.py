from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from ..database import get_db
from .. import models, schemas
from ..services.event_service import EventService

router = APIRouter()

# ----------------- User Routes -----------------
@router.post("/user", response_model=schemas.UserResponse)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    # Check if a user already exists (only 1 user for MVP digital twin)
    existing = db.query(models.User).first()
    if existing:
        existing.name = user.name
        existing.daily_capacity_hours = user.daily_capacity_hours
        existing.preferences = user.preferences
        db.commit()
        db.refresh(existing)
        return existing
        
    db_user = models.User(
        name=user.name,
        daily_capacity_hours=user.daily_capacity_hours,
        preferences=user.preferences
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@router.get("/user", response_model=schemas.UserResponse)
def get_user(db: Session = Depends(get_db)):
    db_user = db.query(models.User).first()
    if not db_user:
        # Create a default user if none exists
        db_user = models.User(name="Digital Twin User", daily_capacity_hours=8.0, preferences={})
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
    return db_user

# ----------------- Goal Routes -----------------
@router.post("/goals", response_model=schemas.GoalResponse)
def create_goal(goal: schemas.GoalCreate, db: Session = Depends(get_db)):
    user = db.query(models.User).first()
    if not user:
        raise HTTPException(status_code=400, detail="User must be created first.")
        
    db_goal = models.Goal(**goal.model_dump(), user_id=user.id)
    db.add(db_goal)
    db.commit()
    db.refresh(db_goal)
    
    # Event
    EventService.publish_event(
        db=db,
        event_type="goal.created",
        source="api",
        payload={"id": db_goal.id, "title": db_goal.title}
    )
    return db_goal

@router.get("/goals", response_model=List[schemas.GoalResponse])
def list_goals(db: Session = Depends(get_db)):
    return db.query(models.Goal).all()

@router.get("/goals/{goal_id}", response_model=schemas.GoalResponse)
def get_goal(goal_id: str, db: Session = Depends(get_db)):
    goal = db.query(models.Goal).filter(models.Goal.id == goal_id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    return goal

@router.patch("/goals/{goal_id}", response_model=schemas.GoalResponse)
def update_goal(goal_id: str, goal_update: schemas.GoalUpdate, db: Session = Depends(get_db)):
    goal = db.query(models.Goal).filter(models.Goal.id == goal_id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
        
    update_data = goal_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(goal, key, value)
        
    db.commit()
    db.refresh(goal)
    
    EventService.publish_event(
        db=db,
        event_type="goal.updated",
        source="api",
        payload={"id": goal.id, "title": goal.title, "updates": update_data}
    )
    return goal

@router.delete("/goals/{goal_id}")
def delete_goal(goal_id: str, db: Session = Depends(get_db)):
    goal = db.query(models.Goal).filter(models.Goal.id == goal_id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    db.delete(goal)
    db.commit()
    return {"detail": "Goal deleted successfully"}

# ----------------- Project Routes -----------------
@router.post("/projects", response_model=schemas.ProjectResponse)
def create_project(project: schemas.ProjectCreate, goal_id: str, db: Session = Depends(get_db)):
    goal = db.query(models.Goal).filter(models.Goal.id == goal_id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Associated Goal not found")
        
    db_project = models.Project(**project.model_dump(), goal_id=goal_id)
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    
    EventService.publish_event(
        db=db,
        event_type="project.created",
        source="api",
        payload={"id": db_project.id, "title": db_project.title, "goal_id": goal_id}
    )
    return db_project

@router.get("/projects", response_model=List[schemas.ProjectResponse])
def list_projects(db: Session = Depends(get_db)):
    return db.query(models.Project).all()

@router.patch("/projects/{project_id}", response_model=schemas.ProjectResponse)
def update_project(project_id: str, project_update: schemas.ProjectUpdate, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    update_data = project_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(project, key, value)
        
    db.commit()
    db.refresh(project)
    
    EventService.publish_event(
        db=db,
        event_type="project.updated",
        source="api",
        payload={"id": project.id, "title": project.title, "updates": update_data}
    )
    return project

@router.delete("/projects/{project_id}")
def delete_project(project_id: str, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    db.delete(project)
    db.commit()
    return {"detail": "Project deleted successfully"}

# ----------------- Task Routes -----------------
@router.post("/tasks", response_model=schemas.TaskResponse)
def create_task(task: schemas.TaskCreate, project_id: str, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Associated Project not found")
        
    db_task = models.Task(**task.model_dump(), project_id=project_id)
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    
    EventService.publish_event(
        db=db,
        event_type="task.created",
        source="api",
        payload={"id": db_task.id, "title": db_task.title, "project_id": project_id}
    )
    return db_task

@router.get("/tasks", response_model=List[schemas.TaskResponse])
def list_tasks(db: Session = Depends(get_db)):
    return db.query(models.Task).all()

@router.patch("/tasks/{task_id}", response_model=schemas.TaskResponse)
def update_task(task_id: str, task_update: schemas.TaskUpdate, db: Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
        
    update_data = task_update.model_dump(exclude_unset=True)
    
    status_changed = "status" in update_data and update_data["status"] != task.status
    
    for key, value in update_data.items():
        setattr(task, key, value)
        
    if status_changed and task.status == "completed":
        task.completed_at = datetime.utcnow()
    elif status_changed and task.status != "completed":
        task.completed_at = None
        
    db.commit()
    db.refresh(task)
    
    # Trigger appropriate event
    event_type = "task.completed" if (status_changed and task.status == "completed") else "task.updated"
    EventService.publish_event(
        db=db,
        event_type=event_type,
        source="api",
        payload={"id": task.id, "title": task.title, "status": task.status, "updates": update_data}
    )
    
    # Evaluate outcomes since task is completed
    if event_type == "task.completed":
        from ..services.prediction_engine import PredictionEngine
        PredictionEngine.evaluate_outcomes(db)
        
    return task

@router.delete("/tasks/{task_id}")
def delete_task(task_id: str, db: Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    db.delete(task)
    db.commit()
    return {"detail": "Task deleted successfully"}

# ----------------- Activity Routes -----------------
@router.post("/activities", response_model=schemas.ActivityResponse)
def create_activity(activity: schemas.ActivityCreate, db: Session = Depends(get_db)):
    db_activity = models.Activity(
        duration=activity.duration,
        category=activity.category,
        source=activity.source,
        context=activity.context,
        participants=activity.participants,
        outcome=activity.outcome,
        energy_level=activity.energy_level,
        confidence=activity.confidence,
        timestamp=activity.timestamp or datetime.utcnow()
    )
    db.add(db_activity)
    db.commit()
    db.refresh(db_activity)
    
    EventService.publish_event(
        db=db,
        event_type="activity.created",
        source="api",
        payload={"id": db_activity.id, "category": db_activity.category, "duration": db_activity.duration}
    )
    return db_activity

@router.get("/activities", response_model=List[schemas.ActivityResponse])
def list_activities(db: Session = Depends(get_db)):
    return db.query(models.Activity).order_by(models.Activity.timestamp.desc()).all()
