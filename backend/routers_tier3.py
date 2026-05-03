"""
Tier 3 Router: Automation sequences, triggers, and workflow management.
"""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status

from auth import UserContext, get_current_user, require_role
from models import get_database

router = APIRouter(prefix="/api/v1/automations", tags=["Tier 3 - Automations"])


@router.get("/sequences")
async def list_sequences(user: UserContext = Depends(get_current_user)) -> list[dict]:
    """List all automation sequences."""
    db = get_database()
    cursor = db.automation_sequences.find({"org_id": user.org_id})
    sequences = await cursor.to_list(length=100)
    for seq in sequences:
        seq.pop("_id", None)
    return sequences


@router.get("/sequences/{sequence_id}")
async def get_sequence(
    sequence_id: str,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Get a specific automation sequence."""
    db = get_database()
    sequence = await db.automation_sequences.find_one(
        {"org_id": user.org_id, "sequence_id": sequence_id}
    )
    if not sequence:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sequence not found")
    sequence.pop("_id", None)
    return sequence


@router.post("/sequences")
async def create_sequence(
    name: str,
    trigger_type: str,
    steps: list[dict],
    trigger_value: Optional[str] = None,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Create a new automation sequence."""
    import uuid
    db = get_database()

    sequence_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)

    doc = {
        "org_id": user.org_id,
        "sequence_id": sequence_id,
        "name": name,
        "trigger_type": trigger_type,
        "trigger_value": trigger_value,
        "steps": steps,
        "is_active": True,
        "created_at": now,
    }

    await db.automation_sequences.insert_one(doc)
    return {"sequence_id": sequence_id, "created_at": now.isoformat()}


@router.patch("/sequences/{sequence_id}")
async def update_sequence(
    sequence_id: str,
    updates: dict,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Update an automation sequence."""
    db = get_database()
    sequence = await db.automation_sequences.find_one(
        {"org_id": user.org_id, "sequence_id": sequence_id}
    )
    if not sequence:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sequence not found")

    allowed_fields = {"name", "trigger_type", "trigger_value", "steps", "is_active"}
    safe_updates = {k: v for k, v in updates.items() if k in allowed_fields}
    safe_updates["updated_at"] = datetime.now(timezone.utc)

    await db.automation_sequences.update_one(
        {"org_id": user.org_id, "sequence_id": sequence_id},
        {"$set": safe_updates},
    )

    return {"sequence_id": sequence_id, "updated": True}


@router.delete("/sequences/{sequence_id}")
async def delete_sequence(
    sequence_id: str,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Delete an automation sequence."""
    db = get_database()
    result = await db.automation_sequences.delete_one(
        {"org_id": user.org_id, "sequence_id": sequence_id}
    )
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sequence not found")
    return {"deleted": True}


@router.post("/sequences/{sequence_id}/trigger")
async def trigger_sequence(
    sequence_id: str,
    contact_id: str,
    trigger_type: str = "manual",
    trigger_value: Optional[str] = None,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Trigger an automation sequence for a contact."""
    from automation_engine import trigger_sequence as engine_trigger

    try:
        run_id = await engine_trigger(
            org_id=user.org_id,
            contact_id=contact_id,
            sequence_id=sequence_id,
            trigger_type=trigger_type,
            trigger_value=trigger_value,
        )
        return {"run_id": run_id, "status": "triggered"}
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/runs")
async def list_runs(
    status: Optional[str] = None,
    contact_id: Optional[str] = None,
    limit: int = 50,
    user: UserContext = Depends(get_current_user),
) -> list[dict]:
    """List automation runs with optional filtering."""
    db = get_database()
    query = {"org_id": user.org_id}

    if status:
        query["status"] = status
    if contact_id:
        query["contact_id"] = contact_id

    cursor = db.automation_runs.find(query).sort("started_at", -1).limit(limit)
    runs = await cursor.to_list(length=limit)
    for run in runs:
        run.pop("_id", None)
    return runs


@router.get("/runs/{run_id}")
async def get_run(
    run_id: str,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Get details of a specific automation run."""
    db = get_database()
    run = await db.automation_runs.find_one(
        {"org_id": user.org_id, "run_id": run_id}
    )
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
    run.pop("_id", None)
    return run


@router.post("/runs/{run_id}/cancel")
async def cancel_run(
    run_id: str,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Cancel an active automation run."""
    db = get_database()
    run = await db.automation_runs.find_one(
        {"org_id": user.org_id, "run_id": run_id}
    )
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")

    if run["status"] not in ("pending", "waiting"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel run with status: {run['status']}",
        )

    await db.automation_runs.update_one(
        {"org_id": user.org_id, "run_id": run_id},
        {
            "$set": {
                "status": "cancelled",
                "completed_at": datetime.now(timezone.utc),
            }
        },
    )

    return {"cancelled": True}


@router.post("/runs/{run_id}/resume")
async def resume_run(
    run_id: str,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Manually resume a paused automation run."""
    from automation_engine import resume_sequence

    await resume_sequence(run_id, user.org_id)
    return {"resumed": True}
