from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, make_transient
from ..database import Base
from ..models import User, Goal, Project, Task, Activity, Prediction, Event, Memory
from .prediction_engine import PredictionEngine
from datetime import datetime, timedelta

class SimulationEngine:
    @staticmethod
    def run_simulation(db, project_title: str, tasks_data: list, target_goal_id: str = None, target_deadline_days: int = 7) -> dict:
        # 1. Create a temporary in-memory SQLite database
        temp_engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(bind=temp_engine)
        TempSession = sessionmaker(bind=temp_engine)
        temp_db = TempSession()
        
        try:
            # 2. Clone primary state to the temporary DB
            # Define models to copy (excluding predictions, outcomes which we will regenerate)
            models_to_copy = [User, Goal, Project, Task, Activity, Event, Memory]
            for model in models_to_copy:
                items = db.query(model).all()
                for item in items:
                    # Make a shallow copy of the object attributes
                    # Exclude the SQLAlchemy state key
                    attrs = {k: v for k, v in item.__dict__.items() if k != "_sa_instance_state"}
                    new_item = model(**attrs)
                    temp_db.add(new_item)
            
            temp_db.commit()
            
            # 3. Establish Scenario A Status-Quo metrics before insertion
            PredictionEngine.recalculate_all_predictions(temp_db)
            scenario_a_preds = temp_db.query(Prediction).all()
            scenario_a_metrics = {
                "deadline_risks": {},
                "task_rollovers": {},
                "goal_trajectories": {}
            }
            for p in scenario_a_preds:
                if p.prediction_type == "deadline_risk":
                    scenario_a_metrics["deadline_risks"][p.target_entity_id] = p.predicted_value.get("deadline_risk_score", 0.0)
                elif p.prediction_type == "task_rollover":
                    scenario_a_metrics["task_rollovers"][p.target_entity_id] = p.predicted_value.get("rollover_probability", 0.0)
                elif p.prediction_type == "goal_trajectory":
                    scenario_a_metrics["goal_trajectories"][p.target_entity_id] = p.predicted_value.get("trajectory", "on_track")

            # 4. Insert Simulated Project and Tasks into the temporary DB
            # Get user to link goal/project
            user = temp_db.query(User).first()
            user_id = user.id if user else None
            
            sim_goal_id = target_goal_id
            # If no target goal, we can link it to the first active goal
            if not sim_goal_id:
                first_goal = temp_db.query(Goal).filter(Goal.status == "active").first()
                if first_goal:
                    sim_goal_id = first_goal.id
            
            sim_project = Project(
                title=f"[SIMULATED] {project_title}",
                description="Simulated counterfactual project",
                goal_id=sim_goal_id,
                status="active",
                priority="medium",
                deadline=datetime.utcnow() + timedelta(days=target_deadline_days)
            )
            temp_db.add(sim_project)
            temp_db.commit()
            temp_db.refresh(sim_project)
            
            # Add tasks
            for index, t_data in enumerate(tasks_data):
                duration = t_data.get("estimated_duration", 2.0)
                deadline_days = t_data.get("deadline_days_from_now", target_deadline_days)
                
                sim_task = Task(
                    project_id=sim_project.id,
                    title=t_data.get("title", f"Simulated Task {index+1}"),
                    estimated_duration=duration,
                    priority=t_data.get("priority", 2),
                    status="todo",
                    scheduled_date=(datetime.utcnow() + timedelta(days=index % target_deadline_days)).date(),
                    deadline=datetime.utcnow() + timedelta(days=deadline_days)
                )
                temp_db.add(sim_task)
            
            temp_db.commit()
            
            # 5. Run Scenario B Predictions (projected state)
            PredictionEngine.recalculate_all_predictions(temp_db)
            scenario_b_preds = temp_db.query(Prediction).all()
            
            scenario_b_metrics = {
                "deadline_risks": {},
                "task_rollovers": {},
                "goal_trajectories": {}
            }
            for p in scenario_b_preds:
                if p.prediction_type == "deadline_risk":
                    scenario_b_metrics["deadline_risks"][p.target_entity_id] = p.predicted_value.get("deadline_risk_score", 0.0)
                elif p.prediction_type == "task_rollover":
                    scenario_b_metrics["task_rollovers"][p.target_entity_id] = p.predicted_value.get("rollover_probability", 0.0)
                elif p.prediction_type == "goal_trajectory":
                    scenario_b_metrics["goal_trajectories"][p.target_entity_id] = p.predicted_value.get("trajectory", "on_track")
            
            # 6. Compute Differences (Impact analysis)
            deadline_impacts = []
            for item_id, b_risk in scenario_b_metrics["deadline_risks"].items():
                if item_id == sim_project.id:
                    continue # Skip the simulated project itself
                a_risk = scenario_a_metrics["deadline_risks"].get(item_id, 0.0)
                if abs(b_risk - a_risk) > 0.01:
                    proj = temp_db.query(Project).filter(Project.id == item_id).first()
                    title = proj.title if proj else "Unknown Project"
                    deadline_impacts.append({
                        "project_id": item_id,
                        "title": title,
                        "before_risk": a_risk,
                        "after_risk": b_risk,
                        "change": b_risk - a_risk
                    })
                    
            trajectory_impacts = []
            for goal_id, b_traj in scenario_b_metrics["goal_trajectories"].items():
                a_traj = scenario_a_metrics["goal_trajectories"].get(goal_id, "on_track")
                if b_traj != a_traj:
                    gl = temp_db.query(Goal).filter(Goal.id == goal_id).first()
                    title = gl.title if gl else "Unknown Goal"
                    trajectory_impacts.append({
                        "goal_id": goal_id,
                        "title": title,
                        "before_trajectory": a_traj,
                        "after_trajectory": b_traj
                    })

            # Get capacity load change
            user = temp_db.query(User).first()
            capacity = user.daily_capacity_hours if user else 8.0
            
            # Sum scheduled task hours
            scheduled_a = sum(t.estimated_duration for t in db.query(Task).filter(Task.status != "completed").all())
            total_sim_hours = sum(t.get("estimated_duration", 0.0) for t in tasks_data)
            scheduled_b = scheduled_a + total_sim_hours
            
            # Prescriptive simulation analysis
            impact_diff = {
                "deadline_impacts": deadline_impacts,
                "trajectory_impacts": trajectory_impacts,
                "total_hours_added": total_sim_hours,
                "workload_load_increase": total_sim_hours / (capacity * target_deadline_days) if capacity > 0 else 0
            }
            
            # Recommendation text
            rec_text = "Accepting this project is estimated to have a low impact on existing timelines."
            if len(deadline_impacts) > 0:
                affected_titles = ", ".join([imp["title"] for imp in deadline_impacts if imp["change"] > 0.1])
                if affected_titles:
                    rec_text = f"WARNING: Accepting this project is likely to increase deadline risks for: {affected_titles}. Consider rescheduling existing tasks or extending the simulated project deadline."
            
            return {
                "scenario_a_status_quo": {
                    "scheduled_hours": scheduled_a,
                    "deadline_risks": scenario_a_metrics["deadline_risks"],
                    "goal_trajectories": scenario_a_metrics["goal_trajectories"]
                },
                "scenario_b_projected": {
                    "scheduled_hours": scheduled_b,
                    "deadline_risks": scenario_b_metrics["deadline_risks"],
                    "goal_trajectories": scenario_b_metrics["goal_trajectories"],
                    "simulated_project_id": sim_project.id
                },
                "impact_diff": impact_diff,
                "recommendation": rec_text
            }
            
        finally:
            temp_db.close()
            temp_engine.dispose()
