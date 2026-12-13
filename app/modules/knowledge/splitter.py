"""Turn a legal PDF into small, labelled chunks (LangChain Documents).

Step 1: read the PDF text page by page (pypdf).
Step 2: cut the text at every "Article N" / "ANNEX N" heading, so each piece
        knows where it comes from (this is what lets the agent cite "Article 14").
Step 3: long articles are cut again into chunks of about 1500 characters with
        200 characters overlap (RecursiveCharacterTextSplitter).
"""
import re
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

# A heading line is only "Article 14" or "ANNEX I" on its own line.
HEADING = re.compile(r"^(Article \d+|ANNEX [IVXLC]+)\s*$", re.MULTILINE)

splitter = RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=200)


def read_pdf_text(path: Path) -> str:
    reader = PdfReader(path)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def split_into_sections(text: str) -> list[tuple[str, str, str]]:
    """Return (section, title, body) for every Article/Annex.

    Everything before "Article 1" is the preamble (the recitals).
    """
    matches = list(HEADING.finditer(text))
    if not matches:
        return [("Full text", "", text)]

    sections = [("Recitals", "Preamble", text[: matches[0].start()])]
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[match.end():end].strip()
        # The line right after the heading is the title, e.g. "Reporting obligations of manufacturers"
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
                    # The header is part of the text, so the embedding "knows" the article too
                    page_content=f"{header}\n{chunk}",
                    metadata={"source": source_name, "section": section, "title": title},
                )
            )
    return documents
