from sqlalchemy.orm import Session
from datetime import datetime, date, timedelta
from .ai_provider import get_ai_provider
from ..models import Goal, Project, Task, Activity, Prediction, Recommendation, Memory, User, Event
from .analytics_engine import AnalyticsEngine
from .prediction_engine import PredictionEngine
from .simulation_engine import SimulationEngine
import json
import logging

logger = logging.getLogger(__name__)

class AIOrchestrator:
    @staticmethod
    def get_structured_context_data(db: Session) -> dict:
        # Retrieve all authoritative structured state
        user = db.query(User).first()
        user_name = user.name if user else "User"
        daily_capacity = user.daily_capacity_hours if user else 8.0
        
        goals = db.query(Goal).all()
        projects = db.query(Project).all()
        tasks = db.query(Task).all()
        
        workload = AnalyticsEngine.get_workload_analysis(db)
        goal_stats = AnalyticsEngine.get_goal_progress_analysis(db)
        
        # Predictions
        PredictionEngine.recalculate_all_predictions(db)
        predictions = db.query(Prediction).all()
        
        # Recommendations
        recommendations = db.query(Recommendation).filter(Recommendation.status == "pending").all()
        
        # Recent activities (last 3 days)
        three_days_ago = datetime.utcnow() - timedelta(days=3)
        recent_activities = db.query(Activity).filter(Activity.timestamp >= three_days_ago).all()
        
        # Recent events (last 5)
        recent_events = db.query(Event).order_by(Event.timestamp.desc()).limit(5).all()
        
        # Data quality
        dq = PredictionEngine.calculate_data_quality(db)
        
        serialized_state = {
            "user": {
                "name": user_name,
                "daily_capacity_hours": daily_capacity
            },
            "data_quality": dq,
            "goals": [
                {
                    "id": g.id,
                    "title": g.title,
                    "progress": g.progress,
                    "status": g.status,
                    "importance": g.importance,
                    "deadline": g.deadline.date().isoformat() if g.deadline else None
                } for g in goals
            ],
            "projects": [
                {
                    "id": p.id,
                    "title": p.title,
                    "status": p.status,
                    "deadline": p.deadline.date().isoformat() if p.deadline else None
                } for p in projects
            ],
            "tasks": [
                {
                    "id": t.id,
                    "title": t.title,
                    "status": t.status,
                    "priority": t.priority,
                    "estimated_duration": t.estimated_duration,
                    "actual_duration": t.actual_duration,
                    "scheduled_date": t.scheduled_date.isoformat() if t.scheduled_date else None,
                    "deadline": t.deadline.date().isoformat() if t.deadline else None
                } for t in tasks if t.status != "completed"
            ],
            "recent_activities": [
                {
                    "category": a.category,
                    "duration": a.duration,
                    "timestamp": a.timestamp.isoformat(),
                    "outcome": a.outcome
                } for a in recent_activities
            ],
            "predictions": [
                {
                    "prediction_type": p.prediction_type,
                    "target_id": p.target_entity_id,
                    "predicted_value": p.predicted_value,
                    "confidence": p.confidence,
                    "evidence": p.evidence
                } for p in predictions
            ],
            "pending_recommendations": [
                {
                    "text": r.text,
                    "category": r.category,
                    "priority": r.priority
                } for r in recommendations
            ],
            "workload_analysis": workload,
            "goal_stats": goal_stats
        }
        
        return serialized_state

    @staticmethod
    def get_system_instruction() -> str:
        return (
            "You are the analytical reasoning engine of the user's personal Digital Twin, called 'AI-Driven Human'. "
            "You help the user understand their goals, project timelines, workload, risk factors, and choices.\n\n"
            "You MUST separate your output strictly into five logical categories based on data analysis:\n"
            "1. FACT: Verifiable, objective numbers/data from the twin state (e.g. completed tasks, capacity hours).\n"
            "2. INFERENCE: Causal explanations or deductions based on the context (e.g. why tasks were missed, correlations).\n"
            "3. PREDICTION: Estimated risk scores or trajectory flags from models (e.g. task rollover probability, project risk ratio).\n"
            "4. RECOMMENDATION: Actionable, specific steps the user should consider (e.g. scheduling deep work block, rescheduling).\n"
            "5. SIMULATION: If the user is evaluating a change, report the simulated impact on deadlines. Otherwise, state 'N/A'.\n\n"
            "You MUST respond in a raw JSON block containing exactly the following keys:\n"
            '{\n  "fact": "...",\n  "inference": "...",\n  "prediction": "...",\n  "recommendation": "...",\n  "simulation": "...",\n  "response": "..."\n}\n\n'
            "Where 'response' is your consolidated conversational answer that ties all components together. "
            "Keep the language calm, analytical, and objective. Never state predictions as guarantees. Ground all claims directly in the provided state."
        )

    @staticmethod
    def ask_twin(db: Session, message: str, energy_level: int = None) -> dict:
        # Fetch current structured context data
        state_data = AIOrchestrator.get_structured_context_data(db)
        if energy_level is not None:
            state_data["user_energy_level_reported"] = energy_level
            
        provider = get_ai_provider()
        
        prompt = (
            f"Twin State Context JSON:\n{json.dumps(state_data, indent=2)}\n\n"
            f"User's Message: {message}\n\n"
            "Remember: Ground everything in the context data. Deliver the response in the requested JSON structure."
        )
        
        system_instruction = AIOrchestrator.get_system_instruction()
        raw_response = provider.generate(prompt, system_instruction)
        
        return AIOrchestrator.parse_orchestrator_response(raw_response)

    @staticmethod
    def get_life_brief(db: Session) -> dict:
        # Synthesizes a structured weekly/daily briefing on current state
        state_data = AIOrchestrator.get_structured_context_data(db)
        
        provider = get_ai_provider()
        
        prompt = (
            f"Twin State Context JSON:\n{json.dumps(state_data, indent=2)}\n\n"
            "Please generate a comprehensive 'Life Brief' summarizing the current situation, main priorities, prediction risks, and focus recommendation."
        )
        
        system_instruction = AIOrchestrator.get_system_instruction()
        raw_response = provider.generate(prompt, system_instruction)
        
        return AIOrchestrator.parse_orchestrator_response(raw_response)

    @staticmethod
    def parse_orchestrator_response(raw_response: str) -> dict:
        # Fallback dictionary structure
        fallback = {
            "fact": "No state data analyzed.",
            "inference": "No inference made.",
            "prediction": "No risk scores found.",
            "recommendation": "No recommendations generated.",
            "simulation": "N/A",
            "response": raw_response
        }
        
        # If API key is missing, return error formatted correctly
        if "[ERROR" in raw_response:
            fallback["fact"] = "Gemini API key missing."
            fallback["response"] = raw_response
            return fallback
            
        try:
            # Clean JSON indicators if AI wrapped it in markdown code block
            cleaned = raw_response.strip()
            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            cleaned = cleaned.strip()
            
            data = json.loads(cleaned)
            # Ensure all required keys exist
            for key in ["fact", "inference", "prediction", "recommendation", "simulation", "response"]:
                if key not in data:
                    data[key] = fallback[key]
            return data
        except Exception:
            # If JSON parsing fails, attempt to split sections heuristically or return as response
            logger.warning(f"Failed to parse JSON response from LLM: {raw_response}")
            return fallback
