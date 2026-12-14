"""Split a legal PDF into chunks labelled with their Article or Annex, so answers can cite them."""

import re
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

# Matches "Article 14" or "ANNEX I" when it stands alone on a line
HEADING = re.compile(r"^(Article \d+|ANNEX [IVXLC]+)\s*$", re.MULTILINE)

splitter = RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=200)


def read_pdf_text(path: Path) -> str:
    reader = PdfReader(path)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def split_into_sections(text: str) -> list[tuple[str, str, str]]:
    """Return (section, title, body) per Article or Annex; text before Article 1 is the recitals."""
    matches = list(HEADING.finditer(text))
    if not matches:
        return [("Full text", "", text)]

    sections = [("Recitals", "Preamble", text[: matches[0].start()])]
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[match.end() : end].strip()
        # The line after the heading is the title
        title, _, rest = body.partition("\n")
        sections.append((match.group(1), title.strip(), rest.strip()))
    return sections


def load_and_split(path: Path, source_name: str) -> list[Document]:
    text = read_pdf_text(path)
    documents = []
    for section, title, body in split_into_sections(text):
        if not body:
            continue
        for chunk in splitter.split_text(body):
            header = f"{source_name}, {section}" + (f": {title}" if title else "")
            documents.append(
                Document(
                    # The header is embedded too, so retrieval can match on the article
                    page_content=f"{header}\n{chunk}",
                    metadata={"source": source_name, "section": section, "title": title},
                )
            )
    return documents
