from fastapi import APIRouter, HTTPException
from app.db.database import SessionLocal
from app.db.models import ChatHistory, Conversation

router = APIRouter()


@router.get("/history")
def get_chat_history():
    db = SessionLocal()
    try:
        return db.query(ChatHistory).order_by(ChatHistory.created_at.desc()).all()
    finally:
        db.close()


@router.delete("/history/{chat_id}")
def delete_chat_item(chat_id: int):
    db = SessionLocal()
    try:
        item = db.query(ChatHistory).filter(ChatHistory.id == chat_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="Conversation not found")
        db.delete(item)
        db.commit()
        return {"id": chat_id, "status": "deleted"}
    finally:
        db.close()


@router.delete("/history")
def clear_all_history():
    db = SessionLocal()
    try:
        deleted_count = db.query(ChatHistory).delete()
        db.query(Conversation).delete()
        db.commit()
        return {"deleted_count": deleted_count, "status": "cleared"}
    finally:
        db.close()
