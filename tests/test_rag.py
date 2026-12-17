"""Loader, citation and refusal tests. Ollama is stubbed out, so these run offline."""
import json
import sys
import types
from pathlib import Path

import pytest
from guardrails.output_guard import sources_support
from rag.answerer import NOT_FOUND, answer_with_ollama
from rag.chunking import chunk_text
from rag.document_loader import load_documents

DOCS = Path(__file__).resolve().parent.parent / "documents"
SOURCE = {"source": "Leave_Policy.pdf", "page": "1", "section": "Casual Leave Entitlement",
          "text": "Employees are entitled to 12 casual leaves per calendar year.", "score": 0.7}


def fake_llm(monkeypatch, **reply):
    def chat(**_):
        return {"message": {"content": json.dumps(reply)}}
    monkeypatch.setitem(sys.modules, "ollama", types.SimpleNamespace(chat=chat))


def test_chunking_preserves_content():
    chunks = chunk_text("a" * 1000, size=400, overlap=100)
    assert len(chunks) == 4


def test_pdf_sections():
    records = load_documents(DOCS)
    assert len({r["source"] for r in records}) >= 6
    assert any(r["source"] == "Laptop_Policy.pdf" and r["section"] == "Damaged Laptops" for r in records)


def test_docx_sections(tmp_path):
    from docx import Document
    doc = Document()
    doc.add_heading("Notice Period", level=1)
    doc.add_paragraph("The notice period is 60 days.")
    doc.save(tmp_path / "exit.docx")
    [record] = load_documents(tmp_path)
    assert record["section"] == "Notice Period" and "60 days" in record["text"]


def test_found_answer_gets_citation_from_metadata(monkeypatch):
    fake_llm(monkeypatch, found=True, answer="According to the Leave Policy, 12.", source_id=1)
    result = answer_with_ollama("casual leaves?", [SOURCE])
    assert result["citations"] == [{"document": "Leave_Policy.pdf", "section": "Casual Leave Entitlement", "page": "1"}]


@pytest.mark.parametrize("reply", [
    {"found": False, "answer": "", "source_id": 0},
    {"found": True, "answer": "Something", "source_id": 99},
    {"found": True, "answer": "", "source_id": 1},
    {"garbage": True},
])
def test_refuses_on_bad_or_negative_model_output(monkeypatch, reply):
    fake_llm(monkeypatch, **reply)
    assert answer_with_ollama("q", [SOURCE])["answer"] == NOT_FOUND


def test_weak_retrieval_never_calls_the_model(monkeypatch):
    def chat(**_):
        raise AssertionError("model should not be called")
    monkeypatch.setitem(sys.modules, "ollama", types.SimpleNamespace(chat=chat))
    assert answer_with_ollama("q", [{**SOURCE, "score": 0.05}])["status"] == "not_found"


def test_invented_numbers_are_caught():
    assert sources_support("You get 12 casual leaves.", [SOURCE])
    assert not sources_support("You get 20 casual leaves.", [SOURCE])


def test_abbreviations_are_expanded_for_search():
    from rag.retriever import expand_abbreviations
    assert expand_abbreviations("What is the WFH policy?") == "What is the work from home policy?"
    assert expand_abbreviations("pfizer") == "pfizer"
