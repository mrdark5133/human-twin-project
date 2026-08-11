import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Load .env file from repository root or current folder
load_dotenv(dotenv_path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".env"))
load_dotenv()

from app.database import engine, Base, SessionLocal
from app.routes import core_routes, intelligence
from app import models
from app.services.prediction_engine import PredictionEngine
from app.services.analytics_engine import AnalyticsEngine
from datetime import datetime, timedelta

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI-Driven Human API",
    description="Digital Twin for Predictive Life Modeling with Context-Aware Analytics",
    version="1.0.0"
)

# Configure CORS for local React development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For local MVP development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Seed functional demo data if DB is empty
def seed_demo_data():
    db = SessionLocal()
    try:
        if db.query(models.User).count() == 0:
            print("Seeding database with authentic MVP data...")
            # 1. User
            user = models.User(
                name="Alex Carter",
                daily_capacity_hours=8.0,
                preferences={"theme": "dark", "focus_hours_target": 4.0}
            )
            db.add(user)
            db.commit()
            db.refresh(user)

            # 2. Goals
            goal1 = models.Goal(
                user_id=user.id,
                title="Launch Startup Beta",
                description="Successfully build and launch the first public MVP of our SaaS product.",
                importance="high",
                status="active",
                progress=0.15,
                deadline=datetime.utcnow() + timedelta(days=20),
                success_criteria="100 beta registrations and stable production build."
            )
            goal2 = models.Goal(
                user_id=user.id,
                title="Improve Cardiovascular Health",
                description="Consistently run and log fitness metrics.",
                importance="medium",
                status="active",
                progress=0.4,
                deadline=datetime.utcnow() + timedelta(days=45),
                success_criteria="Run a 10K under 50 minutes."
            )
            db.add_all([goal1, goal2])
            db.commit()

            # 3. Projects
            proj1 = models.Project(
                goal_id=goal1.id,
                title="SaaS Platform MVP",
                description="Core backend code, database structure, and React dashboard interface.",
                status="active",
                priority="high",
                deadline=datetime.utcnow() + timedelta(days=12)
            )
            db.add(proj1)
            db.commit()

            # 4. Tasks
            today = datetime.utcnow().date()
            task1 = models.Task(
                project_id=proj1.id,
                title="Design relational database schema",
                description="Create tables, indexes, and write initial migrations.",
                priority=3,
                status="completed",
                estimated_duration=3.0,
                actual_duration=3.5,
                completed_at=datetime.utcnow() - timedelta(hours=4),
                scheduled_date=today - timedelta(days=1),
                deadline=datetime.utcnow() - timedelta(days=1)
            )
            # This task will create a high workload load and high rollover probability!
            task2 = models.Task(
                project_id=proj1.id,
                title="Implement AI tool integration contracts",
                description="Expose twin state API endpoints to LLM orchestrator.",
                priority=3,
                status="todo",
                estimated_duration=5.0,
                scheduled_date=today,
                deadline=datetime.utcnow() + timedelta(days=2)
            )
            task3 = models.Task(
                project_id=proj1.id,
                title="Build frontend glassmorphism dashboard",
                description="Create the primary visual analytics grid with CSS.",
                priority=2,
                status="todo",
                estimated_duration=6.0,
                scheduled_date=today, # Scheduled for today as well -> Workload is 11 hours (5 + 6) + meetings = overflow!
                deadline=datetime.utcnow() + timedelta(days=3)
            )
            task4 = models.Task(
                project_id=proj1.id,
                title="Write unit & integration tests",
                description="Setup pytest framework and write API assertion tests.",
                priority=2,
                status="todo",
                estimated_duration=4.0,
                scheduled_date=today + timedelta(days=1),
                deadline=datetime.utcnow() + timedelta(days=5)
            )
            db.add_all([task1, task2, task3, task4])
            db.commit()

            # 5. Activities
            act1 = models.Activity(
                duration=1.5,
                category="meeting",
                source="calendar",
                context={"title": "Sprint Planning Meeting"},
                outcome="Aligned on MVP timeline and estimated tasks.",
                energy_level=3,
                timestamp=datetime.utcnow() - timedelta(hours=2)
            )
            act2 = models.Activity(
                duration=3.5,
                category="deep_work",
                source="user",
                context={"focus_rating": 5},
                outcome="Completed schema design task.",
                energy_level=4,
                timestamp=datetime.utcnow() - timedelta(hours=5)
            )
            db.add_all([act1, act2])
            db.commit()

            # Trigger predictions & recommendations on the newly seeded data
            PredictionEngine.recalculate_all_predictions(db)
            AnalyticsEngine.check_and_generate_prescriptions(db)
            print("Demo data seeded, predictions and recommendations computed successfully.")
            
    finally:
        db.close()

seed_demo_data()

# Register Routers
app.include_router(core_routes.router, prefix="/api", tags=["Core"])
app.include_router(intelligence.router, prefix="/api", tags=["Intelligence"])

@app.get("/")
def read_root():
    return {"message": "AI-Driven Human API is running. Query /api/twin/state to inspect the digital twin."}
