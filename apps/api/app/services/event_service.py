from sqlalchemy.orm import Session
from datetime import datetime
from ..models import Event, Snapshot
from .context_engine import ContextEngine

class EventService:
    @staticmethod
    def publish_event(db: Session, event_type: str, source: str, payload: dict) -> Event:
        # Calculate context snapshot C(t) for this event
        context = ContextEngine.calculate_context(db, datetime.utcnow())
        
        event = Event(
            event_type=event_type,
            source=source,
            payload=payload,
            context=context,
            confidence=1.0
        )
        
        db.add(event)
        db.commit()
        db.refresh(event)
        
        # Trigger downstream actions depending on event type
        EventService.trigger_listeners(db, event)
        
        return event

    @staticmethod
    def trigger_listeners(db: Session, event: Event):
        # Prevent circular imports by importing engines locally
        from .prediction_engine import PredictionEngine
        from .memory_service import MemoryService
        
        # When tasks or projects change, recalculate relevant predictions
        if event.event_type in ["task.completed", "task.created", "task.updated", "project.created", "project.updated"]:
            # Recalculate deadline risks and rollover predictions
            PredictionEngine.recalculate_all_predictions(db)
            
            # Record an episodic memory of the event
            MemoryService.record_episodic_memory(db, event)
            
        elif event.event_type in ["goal.created", "goal.updated"]:
            PredictionEngine.recalculate_all_predictions(db)
            MemoryService.record_episodic_memory(db, event)

        elif event.event_type in ["activity.created"]:
            PredictionEngine.recalculate_all_predictions(db)
            MemoryService.record_episodic_memory(db, event)
            # Check if we should extract procedural patterns (e.g. rollover patterns)
            MemoryService.extract_procedural_patterns(db)
            
    @staticmethod
    def create_snapshot(db: Session, snapshot_type: str = "custom") -> Snapshot:
        # Aggregates current goals, projects, tasks, and analytics to save a twin state snapshot
        from .analytics_engine import AnalyticsEngine
        
        # Gather serialized current twin state
        from ..models import Goal, Project, Task, Activity
        goals = db.query(Goal).all()
        projects = db.query(Project).all()
        tasks = db.query(Task).all()
        
        workload = AnalyticsEngine.get_workload_analysis(db)
        goal_stats = AnalyticsEngine.get_goal_progress_analysis(db)
        
        state_payload = {
            "goals_count": len(goals),
            "projects_count": len(projects),
            "tasks_count": len(tasks),
            "active_tasks_count": sum(1 for t in tasks if t.status != "completed"),
            "completed_tasks_count": sum(1 for t in tasks if t.status == "completed"),
            "workload": workload,
            "goal_stats": goal_stats,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        snapshot = Snapshot(
            snapshot_type=snapshot_type,
            state_payload=state_payload
        )
        db.add(snapshot)
        db.commit()
        db.refresh(snapshot)
        return snapshot
