from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_ollama import OllamaEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

EMBEDDING_MODEL = "embeddinggemma-2:270m"
DOCS_FOLDER = Path("handbook")
CHUNK_SIZE = 400
CHUNK_OVERLAP = 120


def load_pages(path: Path) -> list[Document]:
    """Reads a PDF file as one Document per page, with its file name and page number."""
    reader = PdfReader(path)
    pages = []
    for number, page in enumerate(reader.pages, start=1):
        metadata = {"source": path.name, "page": number}
        pages.append(Document(page_content=page.extract_text(), metadata=metadata))
    return pages


def split_pages(pages: list[Document]) -> tuple[list[Document], list[str]]:
    """Splits pages into chunks, each with an ID made from its file, page and chunk number."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    )
    chunks = []
    ids = []
    for page in pages:
        for number, chunk in enumerate(splitter.split_documents([page]), start=1):
            chunks.append(chunk)
            ids.append(f"{chunk.metadata['source']}-{chunk.metadata['page']}-{number}")
    return chunks, ids


def open_store() -> Chroma:
    """Opens the documents collection in the local Chroma database."""
    embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)
    return Chroma(
        collection_name="documents",
        embedding_function=embeddings,
        persist_directory="chroma_db",
        collection_configuration={"hnsw": {"space": "cosine"}},
    )


def index_file(store: Chroma, path: Path) -> int:
    """Adds the chunks of one PDF file to the store, and returns how many there are."""
    chunks, ids = split_pages(load_pages(path))
    store.add_documents(chunks, ids=ids)
    return len(chunks)


if __name__ == "__main__":
    store = open_store()
    for path in sorted(DOCS_FOLDER.glob("*.pdf")):
        count = index_file(store, path)
        print(f"{path.name}: {count} chunks")
    print(f"The store holds {len(store.get()['ids'])} chunks.")
