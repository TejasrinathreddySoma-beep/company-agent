"""Temporary bridge to the original flat implementation."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

_spec = spec_from_file_location("_legacy_company_agent", Path(__file__).parent.parent / "agent.py")
if _spec is None or _spec.loader is None:  # pragma: no cover
    raise ImportError("Cannot load legacy company agent")
_legacy = module_from_spec(_spec)
_spec.loader.exec_module(_legacy)

for _name in dir(_legacy):
    if not _name.startswith("__"):
        globals()[_name] = getattr(_legacy, _name)
