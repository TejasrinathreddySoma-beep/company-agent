"""Shared state returned by the company-agent workflow."""
from dataclasses import dataclass, field


@dataclass
class AgentState:
    question: str
    answer: str = ""
    route: str = "policy"
    status: str = "found"   # found | not_found | blocked | error
    citations: list[dict] = field(default_factory=list)
    tool_call: str = ""
    pending: dict | None = None   # a ticket waiting for the employee's confirmation
    sources: list[dict] = field(default_factory=list)

    @property
    def blocked(self) -> bool:
        return self.status == "blocked"
