from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func, select

from zhangzui.api.deps import get_db, require_admin
from zhangzui.modules.usage.models import Usage
from zhangzui.modules.usage.service import public_usage

router = APIRouter(prefix="/usage", tags=["用量"], dependencies=[Depends(require_admin)])


@router.get("")
def listing(
    offset: int = Query(default=0, ge=0),
    run_id: str | None = None,
    purpose: str | None = None,
    db=Depends(get_db),
):
    conditions = []
    if run_id:
        conditions.append(Usage.run_id == run_id)
    if purpose:
        conditions.append(Usage.purpose == purpose)

    stmt = select(Usage)
    for cond in conditions:
        stmt = stmt.where(cond)
    rows = db.scalars(stmt.order_by(Usage.created_at.desc()).offset(offset).limit(50))

    agg = select(
        func.count(Usage.id),
        func.sum(Usage.estimated_cost),
        func.sum(case((Usage.estimated_cost.is_(None), 1), else_=0)),
    )
    for cond in conditions:
        agg = agg.where(cond)
    total, cost, missing = db.execute(agg).one()

    return {
        "items": [public_usage(row) for row in rows],
        "total_calls": total,
        "known_cost": cost,
        "unknown_cost_calls": missing or 0,
        "currency": "USD",
    }
