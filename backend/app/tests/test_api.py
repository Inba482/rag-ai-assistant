from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def make_pdf_bytes(text: str) -> bytes:
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET"
    objects = [
        "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
        f"4 0 obj << /Length {len(stream)} >> stream\n{stream}\nendstream endobj\n",
        "5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    ]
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


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_upload_rejects_non_pdf():
    res = client.post("/api/upload", files=[("files", ("notes.txt", b"hello", "text/plain"))])
    assert res.status_code == 200
    data = res.json()
    assert len(data["uploaded"]) == 0
    assert len(data["failed"]) == 1


def test_upload_list_and_delete_document():
    up = client.post(
        "/api/upload",
        files=[("files", ("unit_doc1.pdf", make_pdf_bytes("Alpha protocol uses port 8080."), "application/pdf"))],
    )
    assert up.status_code == 200
    doc_id = up.json()["uploaded"][0]["doc_id"]

    listed = client.get("/api/documents")
    assert listed.status_code == 200
    assert any(d["doc_id"] == doc_id for d in listed.json())

    deleted = client.delete(f"/api/documents/{doc_id}")
    assert deleted.status_code == 200
    assert deleted.json()["status"] == "deleted"

    listed_after = client.get("/api/documents").json()
    assert not any(d["doc_id"] == doc_id for d in listed_after)


def test_chat_and_history_lifecycle(monkeypatch):
    monkeypatch.setattr("app.rag.qa_chain._generate_with_ollama", lambda prompt: "Mocked answer: port 9090.")
    client.post(
        "/api/upload",
        files=[("files", ("unit_chat.pdf", make_pdf_bytes("Beta service runs on port 9090."), "application/pdf"))],
    )

    chat_res = client.post("/api/chat", json={"question": "What port does Beta service run on?"})
    assert chat_res.status_code == 200
    assert "Mocked answer" in chat_res.json()["answer"]
    assert "unit_chat.pdf" in chat_res.json()["sources"]

    hist = client.get("/api/history").json()
    assert len(hist) >= 1
    first_id = hist[0]["id"]

    del_one = client.delete(f"/api/history/{first_id}")
    assert del_one.status_code == 200

    clear_all = client.delete("/api/history")
    assert clear_all.status_code == 200
    assert client.get("/api/history").json() == []


def test_multi_doc_filtering_and_comparison(monkeypatch):
    captured_prompts = []

    def fake_ollama(prompt: str) -> str:
        captured_prompts.append(prompt)
        return "1. Overview\nComparison result."

    monkeypatch.setattr("app.rag.qa_chain._generate_with_ollama", fake_ollama)

    up = client.post(
        "/api/upload",
        files=[
            ("files", ("unit_sys_a.pdf", make_pdf_bytes("System A uses PostgreSQL."), "application/pdf")),
            ("files", ("unit_sys_b.pdf", make_pdf_bytes("System B uses MongoDB."), "application/pdf")),
        ],
    )
    ids = {item["filename"]: item["doc_id"] for item in up.json()["uploaded"]}

    # Filter to only unit_sys_a.pdf
    res_single = client.post(
        "/api/chat",
        json={"question": "What database does System A use?", "doc_ids": [ids["unit_sys_a.pdf"]]},
    ).json()
    assert res_single["sources"] == ["unit_sys_a.pdf"]
    assert "unit_sys_b.pdf" not in res_single["sources"]

    # Comparison prompt structure
    res_cmp = client.post(
        "/api/chat",
        json={"question": "Compare System A and System B.", "doc_ids": list(ids.values())},
    ).json()
    assert "Overview" in captured_prompts[-1]
    assert "Similarities" in captured_prompts[-1]
    assert len(res_cmp["sources"]) >= 1


def test_missing_information_returns_idk(monkeypatch):
    monkeypatch.setattr("app.rag.qa_chain._generate_with_ollama", lambda prompt: "I couldn't find sufficient information about this in the selected documents.")
    res = client.post("/api/chat", json={"question": "Explain quantum chromodynamics quark confinement."})
    assert res.status_code == 200
    assert "sufficient information" in res.json()["answer"] or "I don't know" in res.json()["answer"]
    assert res.json()["sources"] == []
    assert res.json()["source_details"] == []


def test_source_details_and_deleted_doc_exclusion(monkeypatch):
    monkeypatch.setattr("app.rag.qa_chain._generate_with_ollama", lambda prompt: "Grounded answer: port 7070.")
    up = client.post(
        "/api/upload",
        files=[("files", ("unit_src.pdf", make_pdf_bytes("Gamma gateway listens on port 7070."), "application/pdf"))],
    )
    doc_id = up.json()["uploaded"][0]["doc_id"]

    res = client.post("/api/chat", json={"question": "What port does Gamma gateway listen on?", "doc_ids": [doc_id]}).json()
    assert len(res["source_details"]) >= 1
    detail = res["source_details"][0]
    assert detail["filename"] == "unit_src.pdf"
    assert detail["doc_id"] == doc_id
    assert detail["page"] == 1
    assert "7070" in detail["supporting_passage"]

    client.delete(f"/api/documents/{doc_id}")
    res_after = client.post("/api/chat", json={"question": "What port does Gamma gateway listen on?", "doc_ids": [doc_id]}).json()
    assert res_after["sources"] == []
    assert res_after["source_details"] == []


def test_summarization_types_and_errors(monkeypatch):
    monkeypatch.setattr("app.rag.summarizer._call_ollama", lambda prompt, num_predict=None: ("Grounded summary output.", "stop"))

    up = client.post(
        "/api/upload",
        files=[("files", ("sum_doc.pdf", make_pdf_bytes("Section 1: Overview. The device measures RPM using Arduino Uno."), "application/pdf"))],
    )
    doc_id = up.json()["uploaded"][0]["doc_id"]

    for stype in ("quick", "detailed", "section"):
        res = client.post("/api/summarize", json={"doc_id": doc_id, "summary_type": stype})
        assert res.status_code == 200, res.text
        data = res.json()
        assert data["filename"] == "sum_doc.pdf"
        assert data["summary_type"] == stype
        assert data["sources"][0]["page"] == 1

    # Invalid doc_id
    r404 = client.post("/api/summarize", json={"doc_id": "non-existent-id", "summary_type": "quick"})
    assert r404.status_code == 404

    client.delete(f"/api/documents/{doc_id}")


def test_oversized_page_splitting_and_streaming(monkeypatch):
    import json
    import pytest
    from app.rag.summarizer import _batch_pages, _call_ollama

    # Oversized page (> 2200 chars) + empty page
    long_text = " ".join(f"Sentence {i} describes system architecture." for i in range(120))
    batches = _batch_pages([{"page": 1, "text": ""}, {"page": 3, "text": long_text}])
    assert len(batches) >= 2
    assert all(item["page"] == 3 for b in batches for item in b)

    class FakeResponse:
        def __init__(self, lines):
            self._lines = lines
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass
        def raise_for_status(self):
            pass
        def iter_lines(self, decode_unicode=True):
            return iter(self._lines)

    # Complete stream
    good_lines = [
        json.dumps({"response": "Hello ", "done": False}),
        json.dumps({"response": "world.", "done": True, "done_reason": "stop"}),
    ]
    monkeypatch.setattr("app.rag.summarizer.requests.post", lambda *a, **kw: FakeResponse(good_lines))
    txt, reason = _call_ollama("test", num_predict=50)
    assert txt == "Hello world."
    assert reason == "stop"

    # Incomplete stream (no done=true)
    bad_lines = [json.dumps({"response": "Partial", "done": False})]
    monkeypatch.setattr("app.rag.summarizer.requests.post", lambda *a, **kw: FakeResponse(bad_lines))
    with pytest.raises(RuntimeError, match="Incomplete stream"):
        _call_ollama("test", num_predict=50)


def test_hierarchical_reduction_grouping(monkeypatch):
    from app.rag.summarizer import _hierarchical_reduce

    calls = []

    def fake_ollama(prompt: str, num_predict=None):
        calls.append((num_predict, prompt[:60]))
        if "Group Summary:" in prompt:
            return "Merged group notes [Page 1].", "stop"
        return "Final hierarchical summary [Page 1].", "stop"

    monkeypatch.setattr("app.rag.summarizer._call_ollama", fake_ollama)

    notes = [f"Note {i} with technical spec {i*10}ms [Page {i}]." for i in range(1, 12)]
    final = _hierarchical_reduce(notes, "test.pdf", "Summarize concisely.", group_size=3)
    assert "Final hierarchical summary" in final
    # 11 notes -> 4 groups (3,3,3,2) -> level 2: 2 groups (3,1) -> final reduce
    assert len(calls) == 7


def test_follow_up_questions_parsing_and_refusal(monkeypatch):
    monkeypatch.setattr(
        "app.rag.qa_chain._generate_with_ollama",
        lambda prompt: (
            "The system uses Redis on port 6379.\n\n"
            "FOLLOW_UP_QUESTIONS:\n"
            "- What port does Redis use?\n"
            "- How is Redis configured for caching?\n"
            "- What are the Redis failover settings?\n"
            "- Extra fourth question should be capped."
        ),
    )
    up = client.post(
        "/api/upload",
        files=[("files", ("fu_doc.pdf", make_pdf_bytes("The system uses Redis on port 6379 for caching."), "application/pdf"))],
    )
    doc_id = up.json()["uploaded"][0]["doc_id"]

    res = client.post("/api/chat", json={"question": "What port does Redis use?", "doc_ids": [doc_id]}).json()
    assert "Redis on port 6379" in res["answer"]
    assert "FOLLOW_UP_QUESTIONS:" not in res["answer"]
    assert len(res["follow_up_questions"]) == 3
    assert "What port does Redis use?" not in res["follow_up_questions"]

    # Refusal -> no follow-up questions
    monkeypatch.setattr(
        "app.rag.qa_chain._generate_with_ollama",
        lambda prompt: "I couldn't find sufficient information about this in the selected documents.\n\nFOLLOW_UP_QUESTIONS:\n- Should be ignored?",
    )
    res_refusal = client.post("/api/chat", json={"question": "What is the Redis password?", "doc_ids": [doc_id]}).json()
    assert res_refusal["follow_up_questions"] == []

    client.delete(f"/api/documents/{doc_id}")


def test_conversation_memory_and_isolation(monkeypatch):
    seen_prompts = []

    def fake_ollama(prompt: str) -> str:
        seen_prompts.append(prompt)
        return "The project uses React, Node.js, and Express."

    monkeypatch.setattr("app.rag.qa_chain._generate_with_ollama", fake_ollama)

    up = client.post(
        "/api/upload",
        files=[("files", ("mem_doc.pdf", make_pdf_bytes("The project uses React, Node.js, and Express for the backend."), "application/pdf"))],
    )
    doc_id = up.json()["uploaded"][0]["doc_id"]

    r1 = client.post("/api/chat", json={"question": "What technologies are used?", "doc_ids": [doc_id]}).json()
    cid = r1["conversation_id"]
    assert cid is not None

    # Turn 2 in same conversation -> history included
    client.post("/api/chat", json={"question": "Explain the second technology.", "doc_ids": [doc_id], "conversation_id": cid})
    assert "Conversation History" in seen_prompts[-1]
    assert "React, Node.js, and Express" in seen_prompts[-1]

    # New conversation -> no history from previous conversation
    r_new = client.post("/api/chat", json={"question": "What technologies are used?", "doc_ids": [doc_id]}).json()
    assert r_new["conversation_id"] != cid
    assert "Conversation History" not in seen_prompts[-1]

    client.delete(f"/api/documents/{doc_id}")


def test_advanced_conversation_management(monkeypatch):
    monkeypatch.setattr("app.rag.qa_chain._generate_with_ollama", lambda prompt: "The system uses FastAPI and SQLite.")
    up = client.post(
        "/api/upload",
        files=[("files", ("conv_mgmt.pdf", make_pdf_bytes("The system uses FastAPI and SQLite."), "application/pdf"))],
    )
    doc_id = up.json()["uploaded"][0]["doc_id"]

    r1 = client.post("/api/chat", json={"question": "What backend framework is used in this project?", "doc_ids": [doc_id]}).json()
    cid = r1["conversation_id"]

    # Auto-title + list
    convs = client.get("/api/conversations").json()
    match = [c for c in convs if c["conversation_id"] == cid]
    assert len(match) == 1
    assert "What backend framework" in match[0]["title"]

    # Rename + customized title not overwritten
    ren = client.patch(f"/api/conversations/{cid}", json={"title": "Backend Stack Discussion"})
    assert ren.status_code == 200
    assert ren.json()["title"] == "Backend Stack Discussion"
    client.post("/api/chat", json={"question": "Tell me more.", "doc_ids": [doc_id], "conversation_id": cid})
    detail = client.get(f"/api/conversations/{cid}").json()
    assert detail["title"] == "Backend Stack Discussion"
    assert len(detail["messages"]) == 2

    # Search by title & message
    assert any(c["conversation_id"] == cid for c in client.get("/api/conversations/search?q=stack").json())
    assert any(c["conversation_id"] == cid for c in client.get("/api/conversations/search?q=sqlite").json())

    # Export TXT & PDF + invalid format
    txt_res = client.get(f"/api/conversations/{cid}/export?format=txt")
    assert txt_res.status_code == 200
    assert b"Backend Stack Discussion" in txt_res.content

    pdf_res = client.get(f"/api/conversations/{cid}/export?format=pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-1.4")

    assert client.get(f"/api/conversations/{cid}/export?format=xml").status_code == 400
    assert client.get("/api/conversations/missing-id").status_code == 404

    # Delete conversation -> document still exists
    assert client.delete(f"/api/conversations/{cid}").status_code == 200
    assert client.get(f"/api/conversations/{cid}").status_code == 404
    assert any(d["doc_id"] == doc_id for d in client.get("/api/documents").json())

    client.delete(f"/api/documents/{doc_id}")


def test_long_multipage_pdf_export_not_truncated(monkeypatch):
    import io
    from pypdf import PdfReader

    long_answer = (
        "## Overview\n"
        + " ".join(f"Paragraph sentence {i} explains the architecture in detail." for i in range(45))
        + "\n\n- Bullet one: FastAPI\n- Bullet two: FAISS\n\nFINAL_END_MARKER_999"
    )
    monkeypatch.setattr("app.rag.qa_chain._generate_with_ollama", lambda prompt: long_answer)
    up = client.post(
        "/api/upload",
        files=[("files", ("exp_long.pdf", make_pdf_bytes("Architecture details for export test."), "application/pdf"))],
    )
    doc_id = up.json()["uploaded"][0]["doc_id"]

    r = client.post("/api/chat", json={"question": "Explain the architecture.", "doc_ids": [doc_id]}).json()
    cid = r["conversation_id"]

    pdf_res = client.get(f"/api/conversations/{cid}/export?format=pdf")
    assert pdf_res.status_code == 200
    reader = PdfReader(io.BytesIO(pdf_res.content))
    assert len(reader.pages) >= 2
    full_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    assert "FINAL_END_MARKER_999" in full_text

    client.delete(f"/api/conversations/{cid}")
    client.delete(f"/api/documents/{doc_id}")


def test_rag_evaluation_pipeline(monkeypatch):
    monkeypatch.setattr("app.rag.qa_chain._generate_with_ollama", lambda prompt: "The service runs on port 4000 using Express.")

    up = client.post(
        "/api/upload",
        files=[("files", ("eval_doc.pdf", make_pdf_bytes("The service runs on port 4000 using Express."), "application/pdf"))],
    )
    doc_id = up.json()["uploaded"][0]["doc_id"]

    # Create evaluation question
    q_res = client.post("/api/evaluation/questions", json={
        "question": "What port does the service run on?",
        "expected_answer": "The service runs on port 4000 using Express.",
        "doc_id": doc_id,
        "filename": "eval_doc.pdf",
        "page": 1,
        "reference_text": "port 4000 Express",
    })
    assert q_res.status_code == 200
    qid = q_res.json()["id"]

    # Run evaluation
    run_res = client.post("/api/evaluation/run")
    assert run_res.status_code == 200, run_res.text
    run_data = run_res.json()
    assert run_data["status"] == "completed"
    assert run_data["avg_precision"] > 0
    assert run_data["mrr"] > 0
    assert run_data["avg_grounding_score"] >= 0.65

    dash = client.get("/api/evaluation/dashboard").json()
    assert dash["total_questions"] >= 1
    assert len(dash["latest_results"]) >= 1

    client.delete(f"/api/evaluation/questions/{qid}")
    client.delete(f"/api/documents/{doc_id}")
