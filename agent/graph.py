"""The guarded HR/IT workflow. Text and voice both enter through CompanyAgent.answer().

A. input guardrails -> C. domain restriction -> B. PII redaction -> agent (RAG or MCP)
-> output guardrails (source validation, PII redaction)
"""
import re
from pathlib import Path
from .router import route_request
from .state import AgentState
from guardrails.domain_check import OUT_OF_SCOPE, is_company_request
from guardrails.input_guard import normalize, validate_input
from guardrails.output_guard import sanitize_output, sources_support
from guardrails.pii_redactor import redact_pii
from rag.answerer import NOT_FOUND, answer_with_ollama
from rag.retriever import PolicyRetriever

_YES = re.compile(r"(yes|yeah|yep|yes please|confirm|confirmed|go ahead|yes go ahead|sure|ok|okay)")
_NO = re.compile(r"(no|nope|no thanks|cancel|stop|don'?t)")


def _reply_is(pattern: re.Pattern, text: str) -> bool:
    """Whole-message match, ignoring case and the punctuation Whisper adds."""
    words = " ".join(re.sub(r"[^\w\s']", " ", text or "").lower().split())
    return pattern.fullmatch(words) is not None


class CompanyAgent:
    def __init__(self, documents_dir: str | Path | None = None):
        self.retriever = PolicyRetriever(documents_dir) if documents_dir else PolicyRetriever()

    def answer(self, question: str, pending: dict | None = None) -> AgentState:
        if pending:
            if _reply_is(_YES, question):
                from .mcp_client import employee_answer
                answer, status, call, _ = employee_answer("", confirmed=pending)
                return AgentState(question, sanitize_output(answer, employee_ids=False),
                                  route="employee", status=status, tool_call=call)
            if _reply_is(_NO, question):
                return AgentState(question, "Okay, I didn't create the ticket.", route="employee")
            # Anything else drops the pending ticket and is handled as a new question.

        valid, message = validate_input(question)
        if not valid:
            return AgentState(question, message, status="blocked")
        question = normalize(question)
        if not is_company_request(question):
            return AgentState(question, OUT_OF_SCOPE, status="blocked")

        state = AgentState(question, route=route_request(question))
        if state.route == "employee":
            from .mcp_client import employee_answer
            # IDs are needed for the access check; all other PII is removed before the model sees it.
            answer, state.status, state.tool_call, state.pending = employee_answer(redact_pii(question, employee_ids=False))
            # The caller's own ID is relevant here, and their email only if they asked for it.
            asked_for_email = "email" in question.lower()
            state.answer = sanitize_output(answer, emails=not asked_for_email, employee_ids=False)
            return state

        question = redact_pii(question)
        state.sources = self.retriever.retrieve(question)
        result = answer_with_ollama(question, state.sources)
        state.answer, state.status, state.citations = result["answer"], result["status"], result["citations"]
        if state.status == "found" and not sources_support(state.answer, result["evidence"]):
            state.answer, state.status, state.citations = NOT_FOUND, "not_found", []
        state.answer = sanitize_output(state.answer)
        return state
