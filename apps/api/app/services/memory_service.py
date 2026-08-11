from sqlalchemy.orm import Session
from datetime import datetime
from ..models import Memory, Event, Task, Activity

class MemoryService:
    @staticmethod
    def record_episodic_memory(db: Session, event: Event) -> Memory:
        """Create an episodic memory linked to the triggering event."""
        content = f"Event '{event.event_type}' triggered from source '{event.source}'."
        if "title" in event.payload:
            content += f" Subject: {event.payload.get('title')}."

        memory = Memory(
            memory_type="episodic",
            content=content,
            source=event.source,
            source_event_id=event.id,
            valid_from=event.timestamp,
            confidence=event.confidence,
            status="active",
            version=1,
            extra_metadata={
                "event_type": event.event_type,
                "payload_snapshot": event.payload
            }
        )
        db.add(memory)
        db.commit()
        db.refresh(memory)
        return memory

    @staticmethod
    def save_versioned_semantic_fact(
        db: Session, key: str, content: str,
        confidence: float = 1.0, source: str = "system"
    ) -> Memory:
        """
        Save a semantic fact with versioning.
        Uses Python-side filtering on extra_metadata for SQLite compatibility
        (PostgreSQL JSON path operators are not supported in SQLite).
        """
        # Fetch all active semantic memories and filter in Python
        candidates = db.query(Memory).filter(
            Memory.memory_type == "semantic",
            Memory.status == "active"
        ).all()

        existing_mem = None
        for mem in candidates:
            if isinstance(mem.extra_metadata, dict) and mem.extra_metadata.get("fact_key") == key:
                existing_mem = mem
                break

        now = datetime.utcnow()
        version = 1

        if existing_mem:
            # Supersede existing memory — mark old version as superseded
            existing_mem.status = "superseded"
            existing_mem.valid_until = now
            version = existing_mem.version + 1

        new_memory = Memory(
            memory_type="semantic",
            content=content,
            source=source,
            valid_from=now,
            confidence=confidence,
            status="active",
            version=version,
            extra_metadata={"fact_key": key}
        )
        db.add(new_memory)
        db.commit()
        db.refresh(new_memory)
        return new_memory

    @staticmethod
    def extract_procedural_patterns(db: Session):
        """Scan tasks and activities to detect and record behavioral patterns."""
        total_tasks = db.query(Task).count()
        if total_tasks < 5:
            return  # Not enough data yet

        overdue_count = db.query(Task).filter(
            Task.status != "completed",
            Task.scheduled_date < datetime.utcnow().date()
        ).count()

        if overdue_count >= 3:
            MemoryService.save_versioned_semantic_fact(
                db=db,
                key="workload_rollover_pattern",
                content="High daily workloads (>100% capacity) consistently correlate with task rollover events.",
                confidence=0.85,
                source="system_pattern_detector"
            )

        meetings_count = db.query(Activity).filter(Activity.category == "meeting").count()
        if meetings_count >= 5:
            MemoryService.save_versioned_semantic_fact(
                db=db,
                key="meeting_overhead_pattern",
                content="Days with greater than 3 hours of meetings lead to direct compression of deep work time.",
                confidence=0.9,
                source="system_pattern_detector"
            )
