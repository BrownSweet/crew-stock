from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy import select

from zhangzui.core.errors import AppError
from zhangzui.modules.files.models import FileRecord
from zhangzui.modules.models.models import ModelBinding, ModelProfile
from zhangzui.modules.models.service import snapshot
from zhangzui.modules.runs.models import Run, RunEvent

TERMINAL = {"succeeded", "failed", "interrupted"}


class RunInput(BaseModel):
    workflow_id: str = "fast_signal_extract"
    title: str = Field(default="快速信号提取", min_length=1, max_length=120)
    text: str = Field(default="", max_length=500_000)
    file_ids: list[str] = Field(default_factory=list, max_length=20)
    params: dict[str, Any] = Field(default_factory=dict)


def add_event(db, run_id: str, kind: str, message: str) -> None:
    db.add(RunEvent(run_id=run_id, kind=kind, message=message[:500]))


def public_run(row: Run, detail: bool = True) -> dict:
    data = {
        key: getattr(row, key)
        for key in (
            "id",
            "queue",
            "title",
            "workflow_id",
            "workflow_version",
            "status",
            "retry_of",
            "created_by",
            "created_at",
            "started_at",
            "finished_at",
            "error",
            "model_snapshot",
        )
    }
    if detail:
        data.update(input_payload=row.input_payload, result=row.result, markdown=row.markdown)
    return data


def create_run(db, settings, registry, body: RunInput, created_by: str | None = None) -> dict:
    workflow = registry.require(body.workflow_id)
    if len(body.file_ids) > settings.max_files_per_run or len(body.file_ids) != len(set(body.file_ids)):
        raise AppError("invalid_files", f"最多选择 {settings.max_files_per_run} 个不同文件")

    files, image_files, parts = [], [], [body.text.strip()] if body.text.strip() else []
    for file_id in body.file_ids:
        row = db.get(FileRecord, file_id)
        if not row:
            raise AppError("not_found", "选中文件不存在", 404)
        if row.kind == "image":
            if not workflow.accepts_images:
                raise AppError("image_not_supported", "该工作流不支持直接输入图片")
            image_files.append({"id": row.id, "filename": row.filename, "stored_path": row.stored_path})
            files.append({"id": row.id, "filename": row.filename, "kind": row.kind})
        else:
            if not row.extracted_text and not workflow.accepts_images:
                raise AppError("empty_document", f"文件 {row.filename} 无可提取文字，请选择支持视觉解析的工作流")
            files.append({"id": row.id, "filename": row.filename, "kind": row.kind})
            if row.extracted_text:
                parts.append(f"文件：{row.filename}\n{row.extracted_text}")

    source = "\n\n".join(parts)
    if not source.strip() and not image_files and not body.params:
        raise AppError("empty_input", "请输入文字、选择文档或填写结构化参数")
    if len(source) > settings.max_input_chars:
        raise AppError("input_too_long", f"合并输入超过 {settings.max_input_chars} 字符，请拆分资料")

    binding = db.get(ModelBinding, workflow.purpose)
    profile = db.get(ModelProfile, binding.profile_id) if binding else None
    if not profile:
        raise AppError("model_not_configured", f"请先在「模型设置」中为能力槽位 {workflow.purpose} 绑定模型")

    row = Run(
        queue=workflow.queue,
        workflow_id=workflow.id,
        workflow_version=workflow.version,
        title=body.title.strip(),
        input_payload={
            "text": body.text,
            "files": files,
            "image_files": image_files,
            "params": body.params,
            "source_text": source,
        },
        model_snapshot=snapshot(profile),
        secret_id=profile.secret_id,
        created_by=created_by,
    )
    db.add(row)
    db.flush()
    add_event(db, row.id, "queued", f"已进入 {workflow.queue} 通道队列，等待 Worker 执行")
    db.commit()
    return public_run(row)


def retry_run(db, registry, row: Run, created_by: str | None = None) -> dict:
    if row.status not in TERMINAL:
        raise AppError("run_not_finished", "任务尚未结束，不能重试", 409)
    workflow = registry.require(row.workflow_id)
    if workflow.version != row.workflow_version:
        raise AppError("workflow_version_changed", "工作流版本已变化，请使用当前版本重新创建任务", 409)
    retry = Run(
        queue=workflow.queue,
        workflow_id=row.workflow_id,
        workflow_version=row.workflow_version,
        title=row.title,
        input_payload=row.input_payload,
        model_snapshot=row.model_snapshot,
        secret_id=row.secret_id,
        retry_of=row.id,
        created_by=created_by,
    )
    db.add(retry)
    db.flush()
    add_event(db, retry.id, "queued", "手动重试：保留原运行输入与模型快照")
    db.commit()
    return public_run(retry)


def event_rows(db, run_id: str, after: int = 0) -> list[dict]:
    return [
        {key: getattr(row, key) for key in ("id", "kind", "message", "created_at")}
        for row in db.scalars(
            select(RunEvent)
            .where(RunEvent.run_id == run_id, RunEvent.id > after)
            .order_by(RunEvent.id)
            .limit(100)
        )
    ]
