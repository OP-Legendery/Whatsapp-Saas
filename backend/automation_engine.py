"""
Automation Engine for sequence-based messaging workflows.
Handles step execution, waits, and stateful sequence processing.
"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from models import get_database, get_collections

logger = logging.getLogger(__name__)


async def trigger_sequence(
    org_id: str,
    contact_id: str,
    sequence_id: str,
    trigger_type: str = "manual",
    trigger_value: Optional[str] = None,
) -> str:
    """
    Trigger an automation sequence for a contact.
    Returns the run_id of the created automation run.
    """
    import uuid

    db = get_database()
    sequences_col = db.automation_sequences
    runs_col = db.automation_runs

    sequence = await sequences_col.find_one({"org_id": org_id, "sequence_id": sequence_id})
    if not sequence:
        raise ValueError(f"Sequence {sequence_id} not found")

    if not sequence.get("is_active", True):
        raise ValueError(f"Sequence {sequence_id} is not active")

    run_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)

    run_doc = {
        "org_id": org_id,
        "run_id": run_id,
        "sequence_id": sequence_id,
        "contact_id": contact_id,
        "status": "pending",
        "current_step": 0,
        "step_data": {"trigger_type": trigger_type, "trigger_value": trigger_value},
        "scheduled_resume": None,
        "started_at": now,
        "completed_at": None,
        "error_message": None,
    }

    await runs_col.insert_one(run_doc)
    logger.info(f"Triggered sequence {sequence_id} for contact {contact_id}, run_id: {run_id}")

    asyncio.create_task(_execute_sequence(run_id, org_id))

    return run_id


async def _execute_sequence(run_id: str, org_id: str):
    """
    Execute a sequence asynchronously.
    This function runs as a background task and handles step progression.
    """
    try:
        await _run_step(run_id, org_id)
    except Exception as e:
        logger.error(f"Sequence execution error for run {run_id}: {e}")
        await _update_run_status(run_id, org_id, status="failed", error_message=str(e))


async def _run_step(run_id: str, org_id: str):
    """
    Execute the current step of a sequence run.
    Handles send, wait, condition, and update_contact steps.
    """
    db = get_database()
    sequences_col = db.automation_sequences
    runs_col = db.automation_runs

    run = await runs_col.find_one({"org_id": org_id, "run_id": run_id})
    if not run:
        logger.error(f"Run {run_id} not found")
        return

    if run["status"] not in ("pending", "waiting"):
        return

    sequence = await sequences_col.find_one({"org_id": org_id, "sequence_id": run["sequence_id"]})
    if not sequence:
        await _update_run_status(run_id, org_id, status="failed", error_message="Sequence not found")
        return

    steps = sequence.get("steps", [])
    current_step = run.get("current_step", 0)

    if current_step >= len(steps):
        await _update_run_status(run_id, org_id, status="completed")
        logger.info(f"Sequence {run['sequence_id']} completed for contact {run['contact_id']}")
        return

    step = steps[current_step]
    step_type = step.get("type", "send")

    if step_type == "send":
        from whatsapp_client import send_whatsapp_message
        message = step.get("message", "")
        contact_id = run["contact_id"]
        logger.info(f"Sending message to {contact_id}: {message[:50]}...")
        await send_whatsapp_message(org_id, contact_id, message)

        await runs_col.update_one(
            {"org_id": org_id, "run_id": run_id},
            {"$set": {"current_step": current_step + 1}},
        )

        if current_step + 1 < len(steps):
            await _run_step(run_id, org_id)
        else:
            await _update_run_status(run_id, org_id, status="completed")

    elif step_type == "wait":
        hours = step.get("hours", 1)
        resume_at = datetime.now(timezone.utc) + timedelta(hours=hours)

        await runs_col.update_one(
            {"org_id": org_id, "run_id": run_id},
            {
                "$set": {
                    "status": "waiting",
                    "scheduled_resume": resume_at,
                }
            },
        )

        from utils import schedule_resume
        schedule_resume(run_id, resume_at, org_id)
        logger.info(f"Scheduled wait for {hours}h, resuming at {resume_at}")

    elif step_type == "condition":
        condition_expr = step.get("condition", "")
        if_true = step.get("if_true", [])
        if_false = step.get("if_false", [])

        contact = await db.contacts.find_one(
            {"org_id": org_id, "contact_id": run["contact_id"]}
        )
        should_branch = _evaluate_condition(condition_expr, contact)

        branch_steps = if_true if should_branch else if_false
        if branch_steps:
            full_steps = steps[:current_step] + branch_steps + steps[current_step + 1:]
            await sequences_col.update_one(
                {"org_id": org_id, "sequence_id": sequence["sequence_id"]},
                {"$set": {"steps": full_steps}},
            )

        await runs_col.update_one(
            {"org_id": org_id, "run_id": run_id},
            {"$set": {"current_step": current_step + 1}},
        )

        await _run_step(run_id, org_id)

    elif step_type == "update_contact":
        from utils import update_contact_score, update_contact_tag

        score_delta = step.get("score_delta", 0)
        tag = step.get("tag")
        tag_action = step.get("tag_action", "add")

        if score_delta:
            await update_contact_score(org_id, run["contact_id"], score_delta)

        if tag:
            await update_contact_tag(org_id, run["contact_id"], tag, action=tag_action)

        await runs_col.update_one(
            {"org_id": org_id, "run_id": run_id},
            {"$set": {"current_step": current_step + 1}},
        )

        await _run_step(run_id, org_id)


def _evaluate_condition(condition_expr: str, contact: Optional[dict]) -> bool:
    """Evaluate a simple condition expression against contact data."""
    if not contact:
        return False

    if condition_expr.startswith("score>"):
        threshold = int(condition_expr[6:])
        return contact.get("score", 0) > threshold
    elif condition_expr.startswith("score<"):
        threshold = int(condition_expr[6:])
        return contact.get("score", 0) < threshold
    elif condition_expr.startswith("tag:"):
        tag = condition_expr[4:]
        return tag in contact.get("tags", [])
    elif condition_expr == "opted_in":
        return contact.get("opted_in", False)

    return False


async def resume_sequence(run_id: str, org_id: str):
    """
    Resume a paused sequence run after a wait step.
    Called by the scheduler when the wait period elapses.
    """
    db = get_database()
    runs_col = db.automation_runs

    run = await runs_col.find_one({"org_id": org_id, "run_id": run_id})
    if not run:
        logger.warning(f"Resume called for unknown run {run_id}")
        return

    if run["status"] != "waiting":
        logger.info(f"Run {run_id} is not waiting (status: {run['status']})")
        return

    await runs_col.update_one(
        {"org_id": org_id, "run_id": run_id},
        {"$set": {"status": "pending", "scheduled_resume": None}},
    )

    logger.info(f"Resuming sequence run {run_id}")
    await _run_step(run_id, org_id)


async def _update_run_status(
    run_id: str,
    org_id: str,
    status: str,
    error_message: Optional[str] = None,
):
    """Update the status of an automation run."""
    db = get_database()
    runs_col = db.automation_runs

    update = {
        "$set": {
            "status": status,
            "completed_at": datetime.now(timezone.utc) if status in ("completed", "failed") else None,
        }
    }
    if error_message:
        update["$set"]["error_message"] = error_message

    await runs_col.update_one({"org_id": org_id, "run_id": run_id}, update)


async def get_active_runs(org_id: str, contact_id: Optional[str] = None) -> list[dict]:
    """Get active automation runs for an org, optionally filtered by contact."""
    db = get_database()
    runs_col = db.automation_runs

    query = {"org_id": org_id, "status": {"$in": ["pending", "waiting"]}}
    if contact_id:
        query["contact_id"] = contact_id

    cursor = runs_col.find(query)
    return await cursor.to_list(length=100)
