from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from ..models import Task, Project, Goal, Prediction, PredictionOutcome, Activity, Event, User
from sqlalchemy import func
import math

class PredictionEngine:
    @staticmethod
    def calculate_data_quality(db: Session) -> dict:
        # Evaluate 4 pillars of data quality
        # 1. Completeness: active tasks with estimated duration
        active_tasks = db.query(Task).filter(Task.status != "completed").all()
        if not active_tasks:
            completeness = 1.0
        else:
            tasks_with_est = sum(1 for t in active_tasks if t.estimated_duration > 0)
            completeness = tasks_with_est / len(active_tasks)
            
        # 2. Freshness: hours since last event or activity
        last_event = db.query(Event).order_by(Event.timestamp.desc()).first()
        if not last_event:
            freshness = 0.5
        else:
            hours_since = (datetime.utcnow() - last_event.timestamp).total_seconds() / 3600.0
            if hours_since <= 24:
                freshness = 1.0
            elif hours_since <= 72:
                freshness = 0.7
            else:
                freshness = 0.4
                
        # 3. Consistency: tasks with scheduled date
        total_tasks = db.query(Task).count()
        if total_tasks == 0:
            consistency = 1.0
        else:
            tasks_with_date = db.query(Task).filter(Task.scheduled_date != None).count()
            consistency = tasks_with_date / total_tasks
            
        # 4. Coverage: days with logged activities in the last 7 days
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        active_days = db.query(func.date(Activity.timestamp)).filter(
            Activity.timestamp >= seven_days_ago
        ).distinct().count()
        coverage = min(active_days / 5.0, 1.0) # Target is logging on at least 5 of 7 days
        
        overall = (completeness + freshness + consistency + coverage) / 4.0
        
        return {
            "completeness": completeness,
            "freshness": freshness,
            "consistency": consistency,
            "coverage": coverage,
            "overall_quality_score": overall
        }

    @staticmethod
    def get_historical_rollover_rate(db: Session) -> float:
        # Calculate rollover rate in the last 14 days
        # A rollover occurs when a task's scheduled date is in the past, but it remains incomplete.
        # Or a task that is completed but completed_at is past its scheduled_date.
        two_weeks_ago = datetime.utcnow().date() - timedelta(days=14)
        
        total_scheduled = db.query(Task).filter(
            Task.scheduled_date != None,
            Task.scheduled_date >= two_weeks_ago
        ).count()
        
        if total_scheduled == 0:
            return 0.2  # baseline default
            
        # Rolled over tasks (either incomplete and overdue, or completed late)
        rolled_over = db.query(Task).filter(
            Task.scheduled_date != None,
            Task.scheduled_date >= two_weeks_ago,
            ((Task.status != "completed") & (Task.scheduled_date < datetime.utcnow().date())) |
            ((Task.status == "completed") & (Task.completed_at > func.datetime(Task.scheduled_date)))
        ).count()
        
        return rolled_over / total_scheduled

    @staticmethod
    def get_recent_daily_velocity(db: Session) -> float:
        # Calculate average completed task hours per day in the last 14 days
        two_weeks_ago = datetime.utcnow() - timedelta(days=14)
        completed_tasks = db.query(Task).filter(
            Task.status == "completed",
            Task.completed_at >= two_weeks_ago
        ).all()
        
        total_hours = sum(t.actual_duration if t.actual_duration > 0 else t.estimated_duration for t in completed_tasks)
        # Unique days with work completed
        unique_days = len(set(t.completed_at.date() for t in completed_tasks if t.completed_at))
        
        if unique_days == 0:
            return 2.0  # Default fallback: 2 hours completed work per day
        return total_hours / unique_days

    @staticmethod
    def recalculate_all_predictions(db: Session):
        dq = PredictionEngine.calculate_data_quality(db)
        quality_score = dq["overall_quality_score"]
        
        # 1. Task Rollover predictions for active tasks
        active_tasks = db.query(Task).filter(Task.status != "completed").all()
        hist_rollover = PredictionEngine.get_historical_rollover_rate(db)
        
        user = db.query(User).first()
        capacity = user.daily_capacity_hours if user else 8.0
        
        # Group active tasks by scheduled date to assess daily workloads
        workloads_by_date = {}
        for t in active_tasks:
            if t.scheduled_date:
                workloads_by_date[t.scheduled_date] = workloads_by_date.get(t.scheduled_date, 0.0) + t.estimated_duration
                
        for task in active_tasks:
            if not task.scheduled_date:
                continue
            
            # Calculate workload_load for that scheduled date
            date_workload = workloads_by_date.get(task.scheduled_date, 0.0)
            workload_load = date_workload / capacity if capacity > 0 else 0
            
            # Formulate task rollover score (heuristic logit)
            duration_score = task.estimated_duration / 4.0  # reference 4 hours
            priority_score = {1: 0.5, 2: 0.0, 3: -1.0}.get(task.priority, 0.0)
            
            z = 1.5 * workload_load + 0.5 * duration_score + priority_score + 2.0 * hist_rollover - 1.5
            rollover_risk = 1.0 / (1.0 + math.exp(-z))
            
            evidence = {
                "workload_load_on_date": workload_load,
                "task_estimated_duration": task.estimated_duration,
                "task_priority": task.priority,
                "historical_rollover_rate": hist_rollover,
                "z_score": z
            }
            
            # Save or update Prediction
            existing_pred = db.query(Prediction).filter(
                Prediction.prediction_type == "task_rollover",
                Prediction.target_entity_id == task.id
            ).first()
            
            confidence = quality_score * 0.9 # Cap task prediction confidence at 90%
            
            if existing_pred:
                existing_pred.predicted_value = {"rollover_probability": rollover_risk}
                existing_pred.confidence = confidence
                existing_pred.evidence = evidence
                existing_pred.created_at = datetime.utcnow()
            else:
                pred = Prediction(
                    prediction_type="task_rollover",
                    target_entity_id=task.id,
                    predicted_value={"rollover_probability": rollover_risk},
                    confidence=confidence,
                    evidence=evidence,
                    provenance={"data_quality_snapshot": dq}
                )
                db.add(pred)
                
        # 2. Project Deadline Risk predictions
        active_projects = db.query(Project).filter(Project.status == "active").all()
        velocity = PredictionEngine.get_recent_daily_velocity(db)
        
        for project in active_projects:
            if not project.deadline:
                continue
                
            # Sum remaining effort
            uncompleted_tasks = db.query(Task).filter(
                Task.project_id == project.id,
                Task.status != "completed"
            ).all()
            
            remaining_effort = sum(t.estimated_duration for t in uncompleted_tasks)
            today = datetime.utcnow()
            days_remaining = (project.deadline - today).days + 1
            
            if days_remaining <= 0:
                risk_score = 1.0 if remaining_effort > 0 else 0.0
                risk_ratio = 999.0 if remaining_effort > 0 else 0.0
            else:
                expected_days_needed = remaining_effort / velocity
                risk_ratio = expected_days_needed / days_remaining
                
                # Heuristic mapping for deadline risk score
                if risk_ratio <= 0.5:
                    risk_score = risk_ratio * 0.2 # 0.0 to 0.1
                elif risk_ratio <= 1.0:
                    risk_score = 0.1 + (risk_ratio - 0.5) * 1.4 # 0.1 to 0.8
                else:
                    risk_score = 0.8 + 0.2 * (1.0 - math.exp(-(risk_ratio - 1.0))) # 0.8 to 1.0
            
            evidence = {
                "remaining_effort_hours": remaining_effort,
                "days_remaining": days_remaining,
                "estimated_daily_velocity": velocity,
                "risk_ratio": risk_ratio
            }
            
            existing_pred = db.query(Prediction).filter(
                Prediction.prediction_type == "deadline_risk",
                Prediction.target_entity_id == project.id
            ).first()
            
            confidence = quality_score * 0.85 # Cap deadline prediction confidence at 85%
            
            if existing_pred:
                existing_pred.predicted_value = {"deadline_risk_score": risk_score}
                existing_pred.confidence = confidence
                existing_pred.evidence = evidence
                existing_pred.created_at = datetime.utcnow()
            else:
                pred = Prediction(
                    prediction_type="deadline_risk",
                    target_entity_id=project.id,
                    predicted_value={"deadline_risk_score": risk_score},
                    confidence=confidence,
                    evidence=evidence,
                    provenance={"data_quality_snapshot": dq}
                )
                db.add(pred)

        # 3. Goal Trajectory
        active_goals = db.query(Goal).filter(Goal.status == "active").all()
        for goal in active_goals:
            # Gather associated projects and their max risk
            goal_projects = db.query(Project).filter(Project.goal_id == goal.id).all()
            max_proj_risk = 0.0
            for proj in goal_projects:
                proj_pred = db.query(Prediction).filter(
                    Prediction.prediction_type == "deadline_risk",
                    Prediction.target_entity_id == proj.id
                ).first()
                if proj_pred:
                    max_proj_risk = max(max_proj_risk, proj_pred.predicted_value.get("deadline_risk_score", 0.0))
            
            # Goal timing
            if goal.deadline:
                total_duration = (goal.deadline - goal.created_at).days
                elapsed = (datetime.utcnow() - goal.created_at).days
                time_fraction = elapsed / total_duration if total_duration > 0 else 0.5
            else:
                time_fraction = 0.5
                
            progress_lag = time_fraction - goal.progress
            
            # Determine trajectory classification
            if progress_lag <= -0.1 and max_proj_risk < 0.4:
                trajectory = "ahead"
            elif -0.1 < progress_lag <= 0.1 and max_proj_risk < 0.6:
                trajectory = "on_track"
            elif 0.1 < progress_lag <= 0.3 or 0.6 <= max_proj_risk < 0.8:
                trajectory = "at_risk"
            else:
                trajectory = "severely_at_risk"
                
            evidence = {
                "progress_lag": progress_lag,
                "time_fraction_elapsed": time_fraction,
                "current_progress": goal.progress,
                "max_associated_project_risk": max_proj_risk
            }
            
            existing_pred = db.query(Prediction).filter(
                Prediction.prediction_type == "goal_trajectory",
                Prediction.target_entity_id == goal.id
            ).first()
            
            confidence = quality_score * 0.9
            
            if existing_pred:
                existing_pred.predicted_value = {"trajectory": trajectory}
                existing_pred.confidence = confidence
                existing_pred.evidence = evidence
                existing_pred.created_at = datetime.utcnow()
            else:
                pred = Prediction(
                    prediction_type="goal_trajectory",
                    target_entity_id=goal.id,
                    predicted_value={"trajectory": trajectory},
                    confidence=confidence,
                    evidence=evidence,
                    provenance={"data_quality_snapshot": dq}
                )
                db.add(pred)
                
        db.commit()

    @staticmethod
    def evaluate_outcomes(db: Session):
        # Scan completed tasks or projects to compare predictions with actual outcomes
        # 1. Tasks
        completed_tasks = db.query(Task).filter(Task.status == "completed").all()
        for task in completed_tasks:
            # Find rollover prediction for this task
            pred = db.query(Prediction).filter(
                Prediction.prediction_type == "task_rollover",
                Prediction.target_entity_id == task.id
            ).first()
            
            if pred:
                # Check if outcome already evaluated
                outcome_exists = db.query(PredictionOutcome).filter(
                    PredictionOutcome.prediction_id == pred.id
                ).first()
                
                if not outcome_exists:
                    # Evaluated outcome: did it actually roll over?
                    # If completed_at date > scheduled_date, it rolled over
                    rolled_over = False
                    if task.scheduled_date and task.completed_at:
                        rolled_over = task.completed_at.date() > task.scheduled_date
                        
                    predicted_prob = pred.predicted_value.get("rollover_probability", 0.0)
                    error = abs((1.0 if rolled_over else 0.0) - predicted_prob)
                    is_accurate = (rolled_over and predicted_prob >= 0.5) or (not rolled_over and predicted_prob < 0.5)
                    
                    outcome = PredictionOutcome(
                        prediction_id=pred.id,
                        actual_value={"rolled_over": rolled_over},
                        error_metric=error,
                        is_accurate=is_accurate,
                        feedback=f"Task completed on {task.completed_at}. Scheduled date was {task.scheduled_date}."
                    )
                    db.add(outcome)
                    
        # 2. Projects
        completed_projects = db.query(Project).filter(Project.status == "completed").all()
        for proj in completed_projects:
            pred = db.query(Prediction).filter(
                Prediction.prediction_type == "deadline_risk",
                Prediction.target_entity_id == proj.id
            ).first()
            
            if pred:
                outcome_exists = db.query(PredictionOutcome).filter(
                    PredictionOutcome.prediction_id == pred.id
                ).first()
                
                if not outcome_exists:
                    # Did it miss the deadline?
                    missed_deadline = False
                    if proj.deadline:
                        # Let's check completed task timelines or project update timestamps
                        missed_deadline = proj.updated_at > proj.deadline
                        
                    predicted_risk = pred.predicted_value.get("deadline_risk_score", 0.0)
                    error = abs((1.0 if missed_deadline else 0.0) - predicted_risk)
                    is_accurate = (missed_deadline and predicted_risk >= 0.5) or (not missed_deadline and predicted_risk < 0.5)
                    
                    outcome = PredictionOutcome(
                        prediction_id=pred.id,
                        actual_value={"missed_deadline": missed_deadline},
                        error_metric=error,
                        is_accurate=is_accurate,
                        feedback=f"Project finished. Deadline was {proj.deadline}."
                    )
                    db.add(outcome)
                    
        db.commit()
