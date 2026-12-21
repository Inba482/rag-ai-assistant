from datetime import datetime
from typing import List
from fastapi import APIRouter, HTTPException
from app.db.database import SessionLocal
from app.db.models import EvaluationQuestion, EvaluationResult, EvaluationRun
from app.models.schema import (
    EvaluationDashboardResponse,
    EvaluationQuestionCreate,
    EvaluationQuestionItem,
    EvaluationResultItem,
    EvaluationRunItem,
)
from app.rag.evaluator import evaluate_single_question
from app.utils.logger import logger

router = APIRouter()


@router.get("/evaluation/questions", response_model=List[EvaluationQuestionItem])
def list_evaluation_questions():
    db = SessionLocal()
    try:
        return db.query(EvaluationQuestion).order_by(EvaluationQuestion.id.desc()).all()
    finally:
        db.close()


@router.post("/evaluation/questions", response_model=EvaluationQuestionItem)
def create_evaluation_question(payload: EvaluationQuestionCreate):
    q_text = payload.question.strip()
    exp_text = payload.expected_answer.strip()
    ref_text = payload.reference_text.strip()
    fname = payload.filename.strip()
    if not q_text or not exp_text or not ref_text or not fname:
        raise HTTPException(status_code=400, detail="Question, expected answer, filename, and reference text are required")

    db = SessionLocal()
    try:
        item = EvaluationQuestion(
            question=q_text,
            expected_answer=exp_text,
            doc_id=payload.doc_id,
            filename=fname,
            page=payload.page,
            reference_text=ref_text,
        )
        db.add(item)
        db.commit()
        db.refresh(item)
        return item
    finally:
        db.close()


@router.put("/evaluation/questions/{question_id}", response_model=EvaluationQuestionItem)
def update_evaluation_question(question_id: int, payload: EvaluationQuestionCreate):
    q_text = payload.question.strip()
    exp_text = payload.expected_answer.strip()
    ref_text = payload.reference_text.strip()
    fname = payload.filename.strip()
    if not q_text or not exp_text or not ref_text or not fname:
        raise HTTPException(status_code=400, detail="Question, expected answer, filename, and reference text are required")

    db = SessionLocal()
    try:
        item = db.query(EvaluationQuestion).filter(EvaluationQuestion.id == question_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="Evaluation question not found")
        item.question = q_text
        item.expected_answer = exp_text
        item.doc_id = payload.doc_id
        item.filename = fname
        item.page = payload.page
        item.reference_text = ref_text
        item.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(item)
        return item
    finally:
        db.close()


@router.delete("/evaluation/questions/{question_id}")
def delete_evaluation_question(question_id: int):
    db = SessionLocal()
    try:
        item = db.query(EvaluationQuestion).filter(EvaluationQuestion.id == question_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="Evaluation question not found")
        db.delete(item)
        db.commit()
        return {"id": question_id, "status": "deleted"}
    finally:
        db.close()


@router.post("/evaluation/run", response_model=EvaluationRunItem)
def run_evaluation():
    db = SessionLocal()
    try:
        questions = db.query(EvaluationQuestion).order_by(EvaluationQuestion.id.asc()).all()
        if not questions:
            raise HTTPException(status_code=400, detail="No evaluation questions found. Add questions before running evaluation.")

        run = EvaluationRun(status="running", total_questions=len(questions))
        db.add(run)
        db.commit()
        db.refresh(run)

        ok_results = []
        has_errors = False
        for q in questions:
            try:
                res_dict = evaluate_single_question(q)
                res_row = EvaluationResult(run_id=run.id, **res_dict)
                db.add(res_row)
                ok_results.append(res_dict)
            except Exception as e:
                has_errors = True
                logger.error(f"Evaluation failed for question_id={q.id}: {e}")
                db.add(EvaluationResult(
                    run_id=run.id,
                    question_id=q.id,
                    question=q.question,
                    expected_answer=q.expected_answer,
                    generated_answer="",
                    relevant_filename=q.filename,
                    status="error",
                    error_message=str(e),
                ))

        if ok_results:
            n = len(ok_results)
            run.avg_precision = round(sum(r["precision_at_k"] for r in ok_results) / n, 4)
            run.avg_recall = round(sum(r["recall_at_k"] for r in ok_results) / n, 4)
            run.mrr = round(sum(r["reciprocal_rank"] for r in ok_results) / n, 4)
            run.avg_answer_quality = round(sum(r["answer_quality_score"] for r in ok_results) / n, 4)
            run.avg_grounding_score = round(sum(r["grounding_score"] for r in ok_results) / n, 4)
            run.avg_response_time_ms = round(sum(r["total_time_ms"] for r in ok_results) / n, 2)
            run.status = "partial" if has_errors else "completed"
        else:
            run.status = "failed"

        db.commit()
        db.refresh(run)
        return run
    finally:
        db.close()


@router.get("/evaluation/runs", response_model=List[EvaluationRunItem])
def list_evaluation_runs():
    db = SessionLocal()
    try:
        return db.query(EvaluationRun).order_by(EvaluationRun.id.desc()).all()
    finally:
        db.close()


@router.get("/evaluation/runs/{run_id}", response_model=List[EvaluationResultItem])
def get_evaluation_run_results(run_id: int):
    db = SessionLocal()
    try:
        return db.query(EvaluationResult).filter(EvaluationResult.run_id == run_id).order_by(EvaluationResult.id.asc()).all()
    finally:
        db.close()


@router.get("/evaluation/dashboard", response_model=EvaluationDashboardResponse)
def get_evaluation_dashboard():
    db = SessionLocal()
    try:
        total_q = db.query(EvaluationQuestion).count()
        latest_run = db.query(EvaluationRun).order_by(EvaluationRun.id.desc()).first()
        latest_results = []
        if latest_run:
            latest_results = (
                db.query(EvaluationResult)
                .filter(EvaluationResult.run_id == latest_run.id)
                .order_by(EvaluationResult.id.asc())
                .all()
            )
        return EvaluationDashboardResponse(
            total_questions=total_q,
            latest_run=latest_run,
            latest_results=latest_results,
        )
    finally:
        db.close()
