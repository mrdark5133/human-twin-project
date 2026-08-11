from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from ..models import Task, Activity, Goal, Project, Recommendation, User
from sqlalchemy import func
import pandas as pd
import numpy as np

class AnalyticsEngine:
    @staticmethod
    def get_workload_analysis(db: Session) -> dict:
        # Level 1 - Descriptive
        user = db.query(User).first()
        capacity = user.daily_capacity_hours if user else 8.0
        
        today = datetime.utcnow().date()
        tasks_today = db.query(Task).filter(Task.scheduled_date == today).all()
        
        scheduled_hours = sum(t.estimated_duration for t in tasks_today)
        completed_hours = sum(t.actual_duration for t in tasks_today if t.status == "completed")
        completed_count = sum(1 for t in tasks_today if t.status == "completed")
        total_count = len(tasks_today)
        
        # Meetings duration today
        meetings_today = db.query(Activity).filter(
            func.date(Activity.timestamp) == today,
            Activity.category == "meeting"
        ).all()
        meeting_hours = sum(m.duration for m in meetings_today)
        
        total_load = scheduled_hours + meeting_hours
        
        # Level 2 - Diagnostic
        issues = []
        if total_load > capacity:
            issues.append(f"Workload load is {(total_load/capacity)*100:.1f}% of daily capacity. Over-scheduled by {total_load - capacity:.1f} hours.")
        if meeting_hours > 3.0:
            issues.append(f"High meeting overhead today: {meeting_hours:.1f} hours. This compresses focused execution time.")
            
        # Task switching detection (multiple projects active today)
        projects_today = set(t.project_id for t in tasks_today if t.project_id)
        if len(projects_today) > 2:
            issues.append(f"High context switching risk: working across {len(projects_today)} different projects today.")
            
        return {
            "capacity_hours": capacity,
            "scheduled_task_hours": scheduled_hours,
            "completed_task_hours": completed_hours,
            "meeting_hours": meeting_hours,
            "total_load_hours": total_load,
            "completed_tasks": completed_count,
            "total_tasks": total_count,
            "load_ratio": total_load / capacity if capacity > 0 else 0,
            "diagnostic_issues": issues
        }

    @staticmethod
    def get_goal_progress_analysis(db: Session) -> list:
        # Level 1 - Descriptive goal tracking
        goals = db.query(Goal).all()
        goal_analysis = []
        
        for goal in goals:
            # Aggregate projects related to this goal
            projects = db.query(Project).filter(Project.goal_id == goal.id).all()
            project_data = []
            
            total_tasks_count = 0
            completed_tasks_count = 0
            
            for proj in projects:
                tasks = db.query(Task).filter(Task.project_id == proj.id).all()
                total_tasks_count += len(tasks)
                completed_tasks_count += sum(1 for t in tasks if t.status == "completed")
                
                project_data.append({
                    "project_id": proj.id,
                    "title": proj.title,
                    "status": proj.status,
                    "tasks_count": len(tasks),
                    "completed_tasks_count": sum(1 for t in tasks if t.status == "completed"),
                })
            
            # Recalculate progress dynamically if there are tasks
            calc_progress = goal.progress
            if total_tasks_count > 0:
                calc_progress = completed_tasks_count / total_tasks_count
                if calc_progress != goal.progress:
                    goal.progress = calc_progress
                    db.commit()
            
            goal_analysis.append({
                "goal_id": goal.id,
                "title": goal.title,
                "importance": goal.importance,
                "status": goal.status,
                "progress": calc_progress,
                "deadline": goal.deadline.isoformat() if goal.deadline else None,
                "projects_count": len(projects),
                "total_tasks": total_tasks_count,
                "completed_tasks": completed_tasks_count,
                "projects": project_data
            })
            
        return goal_analysis

    @staticmethod
    def check_and_generate_prescriptions(db: Session) -> list:
        # Level 4 - Prescriptive recommendations
        recommendations = []
        
        # Check workload overload
        workload = AnalyticsEngine.get_workload_analysis(db)
        if workload["load_ratio"] > 1.2:
            rec_text = "Workload exceeds daily capacity by 20%+. Defer one or more low-priority tasks to tomorrow."
            # Create a pending recommendation if it doesn't exist
            existing = db.query(Recommendation).filter(
                Recommendation.text == rec_text,
                Recommendation.status == "pending"
            ).first()
            if not existing:
                rec = Recommendation(
                    text=rec_text,
                    category="workload",
                    priority="high",
                    trigger_reason="Capacity overflow detected",
                    provenance={"load_ratio": workload["load_ratio"]},
                    confidence=0.9
                )
                db.add(rec)
                recommendations.append(rec)
                
        # Check meeting compression
        if workload["meeting_hours"] > 4.0:
            rec_text = "Meetings account for over 50% of your capacity. Decline non-essential invites or block out 2 hours of 'Focus Mode' deep work."
            existing = db.query(Recommendation).filter(
                Recommendation.text == rec_text,
                Recommendation.status == "pending"
            ).first()
            if not existing:
                rec = Recommendation(
                    text=rec_text,
                    category="capacity",
                    priority="medium",
                    trigger_reason="High meeting load",
                    provenance={"meeting_hours": workload["meeting_hours"]},
                    confidence=0.85
                )
                db.add(rec)
                recommendations.append(rec)
                
        # Check context switching
        if len(workload["diagnostic_issues"]) > 0:
            # Get tasks of low priority to reschedule
            low_priority_tasks = db.query(Task).filter(
                Task.status != "completed",
                Task.priority == 1,
                Task.scheduled_date == datetime.utcnow().date()
            ).all()
            if low_priority_tasks:
                task_titles = ", ".join([t.title for t in low_priority_tasks])
                rec_text = f"Reschedule lower-priority tasks to reduce switching penalty: {task_titles}."
                existing = db.query(Recommendation).filter(
                    Recommendation.text == rec_text,
                    Recommendation.status == "pending"
                ).first()
                if not existing:
                    rec = Recommendation(
                        text=rec_text,
                        category="habit",
                        priority="low",
                        trigger_reason="High context switching detected",
                        provenance={"tasks_rescheduled": [t.id for t in low_priority_tasks]},
                        confidence=0.8
                    )
                    db.add(rec)
                    recommendations.append(rec)
                    
        db.commit()
        return recommendations
