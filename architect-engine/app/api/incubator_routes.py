from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.god_mode import AdminContext, require_admin4
from app.brain.incubator import Incubator, TaskStatus

router = APIRouter(prefix="/v1/incubator", tags=["incubator"])


class TaskApprovalRequest(BaseModel):
    task_id: str
    approved: bool
    notes: str = ""


@router.get("/tasks")
def list_tasks(ctx: AdminContext = Depends(require_admin4)) -> Dict[str, Any]:
    """
    List all CEO-level autonomous tasks in the Incubator queue.
    """
    incubator = Incubator()
    tasks = incubator.get_all_tasks()

    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "tasks": [
            {
                "task_id": t.task_id,
                "title": t.title,
                "category": t.category.value,
                "description": t.description,
                "status": t.status.value,
                "priority": t.priority,
                "estimated_value_usd": t.estimated_value_usd,
                "risk_level": t.risk_level,
                "created_at": t.created_at,
                "updated_at": t.updated_at,
                "approval_request": t.approval_request,
            }
            for t in tasks
        ],
    }


@router.get("/tasks/{task_id}")
def get_task(
    task_id: str, ctx: AdminContext = Depends(require_admin4)
) -> Dict[str, Any]:
    """
    Get detailed information about a specific task.
    """
    incubator = Incubator()
    task = incubator.get_task(task_id)

    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "task": {
            "task_id": task.task_id,
            "title": task.title,
            "category": task.category.value,
            "description": task.description,
            "status": task.status.value,
            "priority": task.priority,
            "estimated_value_usd": task.estimated_value_usd,
            "risk_level": task.risk_level,
            "created_at": task.created_at,
            "updated_at": task.updated_at,
            "analysis": task.analysis,
            "approval_request": task.approval_request,
            "execution_log": task.execution_log,
        },
    }


@router.post("/tasks/{task_id}/approve")
def approve_task(
    task_id: str,
    payload: TaskApprovalRequest,
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Approve or reject a task that is awaiting approval.
    """
    incubator = Incubator()
    task = incubator.get_task(task_id)

    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    if task.status != TaskStatus.AWAITING_APPROVAL:
        raise HTTPException(
            status_code=400, detail=f"Task is not awaiting approval (status: {task.status.value})"
        )

    new_status = TaskStatus.APPROVED if payload.approved else TaskStatus.REJECTED
    incubator.update_task_status(task_id=task_id, status=new_status)

    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "task_id": task_id,
        "approved": payload.approved,
        "new_status": new_status.value,
        "notes": payload.notes,
    }


@router.post("/initialize")
def initialize_queue(ctx: AdminContext = Depends(require_admin4)) -> Dict[str, Any]:
    """
    Initialize the Incubator queue with the 15 default CEO-level tasks.
    """
    incubator = Incubator()
    incubator.initialize_default_tasks()

    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "message": "Incubator queue initialized with 15 CEO-level tasks",
        "task_count": len(incubator.get_all_tasks()),
    }


@router.get("/next")
def get_next_task(ctx: AdminContext = Depends(require_admin4)) -> Dict[str, Any]:
    """
    Get the next highest-priority pending task for the Architect to work on.
    """
    incubator = Incubator()
    task = incubator.get_next_task()

    if task is None:
        return {
            "ok": True,
            "admin_id": ctx.admin_id,
            "message": "No pending tasks in the queue",
            "task": None,
        }

    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "task": {
            "task_id": task.task_id,
            "title": task.title,
            "category": task.category.value,
            "description": task.description,
            "priority": task.priority,
            "estimated_value_usd": task.estimated_value_usd,
            "risk_level": task.risk_level,
        },
    }
