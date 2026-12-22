from zhangzui.modules.usage.models import Usage


def record_usage(
    sessions,
    snapshot: dict,
    purpose: str,
    run_id: str | None,
    elapsed_ms: float,
    status: str,
    usage=None,
    usage_id: str | None = None,
) -> str:
    input_tokens = getattr(usage, "prompt_tokens", None)
    output_tokens = getattr(usage, "completion_tokens", None)
    cost = None
    if all(
        value is not None
        for value in (
            input_tokens,
            output_tokens,
            snapshot.get("input_price"),
            snapshot.get("output_price"),
        )
    ):
        cost = (input_tokens * snapshot["input_price"] + output_tokens * snapshot["output_price"]) / 1_000_000
    with sessions.begin() as db:
        row = (
            db.get(Usage, usage_id)
            if usage_id
            else Usage(
                run_id=run_id,
                profile_id=snapshot["id"],
                model=snapshot["model"],
                purpose=purpose,
            )
        )
        row.duration_ms = elapsed_ms
        row.status = status
        row.input_tokens = input_tokens
        row.output_tokens = output_tokens
        row.estimated_cost = cost
        db.add(row)
        db.flush()
        return row.id


def public_usage(row: Usage) -> dict:
    return {
        key: getattr(row, key)
        for key in (
            "id",
            "run_id",
            "model",
            "purpose",
            "status",
            "input_tokens",
            "output_tokens",
            "estimated_cost",
            "currency",
            "duration_ms",
            "created_at",
        )
    }
