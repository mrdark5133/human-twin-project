from sqlalchemy.orm import Session
from datetime import datetime
from ..models import Task, Activity, Goal, User
from sqlalchemy import func

class ContextEngine:
    @staticmethod
    def calculate_context(db: Session, ref_time: datetime, user_energy: int = None) -> dict:
        # 1. Temporal Context
        weekday = ref_time.weekday() # 0 = Monday, 6 = Sunday
        hour = ref_time.hour
        is_weekend = weekday >= 5
        temporal_ctx = {
            "timestamp": ref_time.isoformat(),
            "weekday": weekday,
            "hour": hour,
            "is_weekend": is_weekend,
            "period": "weekend" if is_weekend else ("evening" if hour >= 18 else ("morning" if hour < 12 else "afternoon"))
        }
        
        # Get active user profile
        user = db.query(User).first()
        capacity = user.daily_capacity_hours if user else 8.0
        
        # 2. Workload Context
        # Sum estimated duration of active tasks scheduled for today (or ref_time date)
        ref_date = ref_time.date()
        today_tasks = db.query(Task).filter(
            Task.status != "completed",
            Task.scheduled_date == ref_date
        ).all()
        
        scheduled_task_hours = sum(t.estimated_duration for t in today_tasks)
        active_tasks_count = len(today_tasks)
        
        # Sum meeting hours on this day (from activities)
        today_meetings = db.query(Activity).filter(
            func.date(Activity.timestamp) == ref_date,
            Activity.category == "meeting"
        ).all()
        meeting_hours = sum(a.duration for a in today_meetings)
        
        total_load_hours = scheduled_task_hours + meeting_hours
        workload_load = total_load_hours / capacity if capacity > 0 else 0
        
        workload_ctx = {
            "capacity_hours": capacity,
            "scheduled_task_hours": scheduled_task_hours,
            "meeting_hours": meeting_hours,
            "total_load_hours": total_load_hours,
            "workload_load": workload_load,
            "active_tasks_count": active_tasks_count,
            "capacity_exceeded": total_load_hours > capacity
        }
        
        # 3. Goal Context
        active_goals = db.query(Goal).filter(Goal.status == "active").all()
        avg_progress = 0.0
        if active_goals:
            avg_progress = sum(g.progress for g in active_goals) / len(active_goals)
            
        goal_ctx = {
            "active_goals_count": len(active_goals),
            "average_goal_progress": avg_progress
        }
        
        # 4. Historical Context (last 14 days velocity and rollovers)
        # For simplicity, calculate tasks completed and tasks rolled over
        # Rollover check can see tasks with scheduled_date < today and status != completed
        rolled_over_tasks_count = db.query(Task).filter(
            Task.status != "completed",
            Task.scheduled_date < ref_date
        ).count()
        
        completed_last_14_days = db.query(Task).filter(
            Task.status == "completed",
            Task.completed_at >= ref_time.replace(hour=0, minute=0, second=0)
        ).count() # simplifed count of recent completed
        
        historical_ctx = {
            "overdue_tasks_count": rolled_over_tasks_count,
            "completed_recent_count": completed_last_14_days
        }
        
        # 5. Environmental/User Context
        environmental_ctx = {
            "user_energy_level": user_energy if user_energy is not None else 3 # neutral mid-point (1-5)
        }
        
        return {
            "temporal": temporal_ctx,
            "workload": workload_ctx,
            "goal": goal_ctx,
            "historical": historical_ctx,
            "environmental": environmental_ctx
        }
