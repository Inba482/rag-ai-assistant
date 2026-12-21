import textwrap
from typing import List
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import func, or_
from app.db.database import SessionLocal
from app.db.models import ChatHistory, Conversation
from app.models.schema import (
    ConversationDetail,
    ConversationMessageItem,
    ConversationSummary,
    RenameConversationRequest,
)

router = APIRouter()


def _build_pdf_bytes(lines: List[str]) -> bytes:
    """Build a clean multi-page PDF in pure Python with full line wrapping (no truncation)."""
    wrapped_lines: List[str] = []
    for raw in lines:
        for sub in raw.splitlines() or [""]:
            cleaned = sub.encode("latin-1", "replace").decode("latin-1")
            cleaned = cleaned.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            if not cleaned.strip():
                wrapped_lines.append("")
            else:
                wrapped_lines.extend(textwrap.wrap(cleaned, width=85, break_long_words=True) or [""])

    pages_lines = [wrapped_lines[i : i + 45] for i in range(0, max(1, len(wrapped_lines)), 45)]
    objects = []
    page_obj_nums = []
    font_obj_num = 3 + len(pages_lines) * 2

    objects.append("1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n")
    kids_placeholder = "2 0 obj << /Type /Pages /Kids [{kids}] /Count {count} >> endobj\n"
    objects.append(kids_placeholder)

    next_obj = 3
    for p_lines in pages_lines:
        page_num = next_obj
        content_num = next_obj + 1
        next_obj += 2
        page_obj_nums.append(page_num)

        stream_cmds = ["BT", "/F1 10 Tf", "50 750 Td", "14 TL"]
        for ln in p_lines:
            stream_cmds.append(f"({ln}) Tj T*")
        stream_cmds.append("ET")
        stream_str = "\n".join(stream_cmds)

        objects.append(
            f"{page_num} 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Contents {content_num} 0 R /Resources << /Font << /F1 {font_obj_num} 0 R >> >> >> endobj\n"
        )
        objects.append(
            f"{content_num} 0 obj << /Length {len(stream_str)} >> stream\n{stream_str}\nendstream endobj\n"
        )

    objects.append(f"{font_obj_num} 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n")
    objects[1] = kids_placeholder.format(
        kids=" ".join(f"{n} 0 R" for n in page_obj_nums),
        count=len(page_obj_nums),
    )

    pdf = "%PDF-1.4\n"
    offsets = []
    for obj in objects:
        offsets.append(len(pdf))
        pdf += obj
    xref_pos = len(pdf)
    pdf += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    for off in offsets:
        pdf += f"{off:010d} 00000 n \n"
    pdf += f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n"
    return pdf.encode("latin-1")


@router.get("/conversations", response_model=List[ConversationSummary])
def list_conversations():
    db = SessionLocal()
    try:
        convs = db.query(Conversation).order_by(Conversation.updated_at.desc()).all()
        results = []
        for c in convs:
            last_msg = (
                db.query(ChatHistory)
                .filter(ChatHistory.conversation_id == c.conversation_id)
                .order_by(ChatHistory.id.desc())
                .first()
            )
            results.append(
                ConversationSummary(
                    conversation_id=c.conversation_id,
                    title=c.title,
                    is_title_customized=c.is_title_customized,
                    created_at=c.created_at,
                    updated_at=c.updated_at,
                    latest_message=last_msg.question[:80] if last_msg else None,
                )
            )
        return results
    finally:
        db.close()


@router.get("/conversations/search", response_model=List[ConversationSummary])
def search_conversations(q: str = Query("", min_length=0)):
    term = q.strip().lower()
    if not term:
        return list_conversations()

    db = SessionLocal()
    try:
        pattern = f"%{term}%"
        matched_ids = {
            row[0]
            for row in db.query(ChatHistory.conversation_id)
            .filter(
                ChatHistory.conversation_id.isnot(None),
                or_(
                    func.lower(ChatHistory.question).like(pattern),
                    func.lower(ChatHistory.answer).like(pattern),
                ),
            )
            .distinct()
            .all()
        }
        convs = (
            db.query(Conversation)
            .filter(
                or_(
                    func.lower(Conversation.title).like(pattern),
                    Conversation.conversation_id.in_(matched_ids),
                )
            )
            .order_by(Conversation.updated_at.desc())
            .all()
        )
        return [
            ConversationSummary(
                conversation_id=c.conversation_id,
                title=c.title,
                is_title_customized=c.is_title_customized,
                created_at=c.created_at,
                updated_at=c.updated_at,
                latest_message=None,
            )
            for c in convs
        ]
    finally:
        db.close()


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
def get_conversation(conversation_id: str):
    db = SessionLocal()
    try:
        conv = db.query(Conversation).filter(Conversation.conversation_id == conversation_id).first()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
        msgs = (
            db.query(ChatHistory)
            .filter(ChatHistory.conversation_id == conversation_id)
            .order_by(ChatHistory.id.asc())
            .all()
        )
        return ConversationDetail(
            conversation_id=conv.conversation_id,
            title=conv.title,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            messages=[ConversationMessageItem.model_validate(m) for m in msgs],
        )
    finally:
        db.close()


@router.patch("/conversations/{conversation_id}", response_model=ConversationSummary)
def rename_conversation(conversation_id: str, payload: RenameConversationRequest):
    new_title = " ".join(payload.title.split()).strip()
    if not new_title:
        raise HTTPException(status_code=400, detail="Title cannot be empty")
    if len(new_title) > 100:
        raise HTTPException(status_code=400, detail="Title cannot exceed 100 characters")

    db = SessionLocal()
    try:
        conv = db.query(Conversation).filter(Conversation.conversation_id == conversation_id).first()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
        conv.title = new_title
        conv.is_title_customized = True
        db.commit()
        db.refresh(conv)
        return ConversationSummary.model_validate(conv)
    finally:
        db.close()


@router.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: str):
    db = SessionLocal()
    try:
        conv = db.query(Conversation).filter(Conversation.conversation_id == conversation_id).first()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
        db.query(ChatHistory).filter(ChatHistory.conversation_id == conversation_id).delete()
        db.delete(conv)
        db.commit()
        return {"conversation_id": conversation_id, "status": "deleted"}
    finally:
        db.close()


@router.get("/conversations/{conversation_id}/export")
def export_conversation(conversation_id: str, format: str = Query("txt")):
    fmt = format.lower().strip()
    if fmt not in ("txt", "pdf"):
        raise HTTPException(status_code=400, detail="Unsupported export format. Use 'txt' or 'pdf'.")

    db = SessionLocal()
    try:
        conv = db.query(Conversation).filter(Conversation.conversation_id == conversation_id).first()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
        msgs = (
            db.query(ChatHistory)
            .filter(ChatHistory.conversation_id == conversation_id)
            .order_by(ChatHistory.id.asc())
            .all()
        )
    finally:
        db.close()

    lines = [
        f"Conversation: {conv.title}",
        f"Created: {conv.created_at.isoformat()} UTC",
        "=" * 60,
        "",
    ]
    for m in msgs:
        lines.append(f"[{m.created_at.isoformat()} UTC]")
        lines.append(f"User: {m.question}")
        lines.append(f"Assistant: {m.answer}")
        if m.source:
            lines.append(f"Sources: {m.source}")
        lines.append("")

    if fmt == "txt":
        content = "\n".join(lines).encode("utf-8")
        return Response(
            content=content,
            media_type="text/plain; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="conversation_{conversation_id[:8]}.txt"'},
        )

    pdf_bytes = _build_pdf_bytes(lines)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="conversation_{conversation_id[:8]}.pdf"'},
    )
