"""Module 5: speech in and out. The engines are stubbed, so these run offline."""
import ast
import types
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from agent.mcp_client import _format
from voice import speech_to_text as stt
from voice import text_to_speech as tts


def model_that_hears(*phrases):
    model = MagicMock()
    model.transcribe.return_value = ([types.SimpleNamespace(text=p) for p in phrases], None)
    return model


def test_transcribe_joins_segments(monkeypatch):
    monkeypatch.setattr(stt, "get_model", lambda: model_that_hears(" How many leave days", " do I have?"))
    assert stt.transcribe(b"audio") == "How many leave days do I have?"


def test_silence_is_reported(monkeypatch):
    monkeypatch.setattr(stt, "get_model", lambda: model_that_hears())
    with pytest.raises(stt.TranscriptionError, match="didn't hear"):
        stt.transcribe(b"audio")


def test_empty_recording():
    with pytest.raises(stt.TranscriptionError):
        stt.transcribe(b"")


@pytest.mark.parametrize("answer,spoken", [
    ("Created IT ticket **#7**. Status: open.", "Created IT ticket number 7. Status: open."),
    ("Email: [EMAIL]", "Email: an email address"),
    ("**Asha** (E101)\n\n- Department: HR\n- Role: Lead", "Asha (E101). Department: HR. Role: Lead"),
    ("Up to INR 25,000 per month.", "Up to rupees 25,000 per month."),
])
def test_speakable(answer, spoken):
    assert tts.speakable(answer) == spoken


def test_edge_tts_is_used_first(monkeypatch):
    async def edge(text):
        return b"mp3"
    monkeypatch.setattr(tts, "_edge", edge)
    assert tts.synthesize("hello") == (b"mp3", "audio/mpeg")


def test_falls_back_to_offline_voice(monkeypatch):
    async def edge(text):
        raise ConnectionError
    monkeypatch.setattr(tts, "_edge", edge)
    monkeypatch.setattr(tts, "_offline", lambda text: b"wav")
    assert tts.synthesize("hello") == (b"wav", "audio/wav")


def test_leave_answer_addresses_the_employee():
    data = {"employee_id": "E102", "casual_leave": 5, "sick_leave": 4, "earned_leave": 10, "total": 19}
    assert _format("get_leave_balance", data, "How many leave days do I have remaining?") == \
        "You have 19 leave days remaining, including 5 casual leaves, 4 sick leaves and 10 earned leaves."


def test_voice_has_no_agent_logic_of_its_own():
    """Voice modules may only convert audio and text. No LLM, retrieval or tools."""
    for path in (Path(__file__).parent.parent / "voice").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                    [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            assert not any(n.split(".")[0] in {"agent", "rag", "ollama", "mcp", "database"} for n in names), path


def test_text_and_voice_share_one_agent_call():
    source = (Path(__file__).parent.parent / "hr_app.py").read_text(encoding="utf-8")
    assert source.count("get_agent().answer(") == 1
