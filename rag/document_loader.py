"""Load HR/IT policy documents (PDF, DOCX, TXT, MD), split by section heading."""
import re
from pathlib import Path

SUPPORTED = {".pdf", ".docx", ".txt", ".md"}
_NUMBERED = re.compile(r"^(?:\d+(?:\.\d+)*[.)]\s+|#{1,6}\s+)([A-Za-z].{1,90})$")


def _lines(path: Path):
    """Yield (page, line, is_heading_by_style)."""
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        from pypdf import PdfReader
        for number, page in enumerate(PdfReader(str(path)).pages, start=1):
            for line in (page.extract_text() or "").splitlines():
                yield str(number), line, False
    elif suffix == ".docx":
        from docx import Document
        doc = Document(str(path))
        for p in doc.paragraphs:
            style = p.style.name if p.style is not None else ""
            yield "", p.text, style.startswith("Heading")
        for table in doc.tables:
            for row in table.rows:
                yield "", " | ".join(c.text.strip() for c in row.cells), False
    else:
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            yield "", line, False


def load_file(path: Path) -> list[dict]:
    records, section, page, buffer = [], "General", "", []

    def flush():
        text = " ".join(buffer).strip()
        if text:
            records.append({"source": path.name, "page": page, "section": section, "text": text})
        buffer.clear()

    for line_page, raw, styled in _lines(path):
        line = raw.strip()
        if not line:
            continue
        match = _NUMBERED.match(line)
        if styled or (match and not line.endswith(".")):
            flush()
            section, page = (match.group(1) if match else line), line_page
        else:
            if not buffer:
                page = line_page
            buffer.append(line)
    flush()
    return records


def policy_files(directory: str | Path) -> list[Path]:
    return sorted(p for p in Path(directory).glob("*")
                  if p.suffix.lower() in SUPPORTED and p.name.lower() != "readme.md"
                  and not p.name.startswith("~$"))


def load_documents(directory: str | Path) -> list[dict]:
    records = []
    for path in policy_files(directory):
        try:
            records += load_file(path)
        except Exception as error:
            print(f"[rag] skipped {path.name}: {error}")
    return records
