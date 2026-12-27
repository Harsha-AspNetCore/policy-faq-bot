import csv
import os
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain.messages import HumanMessage, SystemMessage
from langchain_chroma import Chroma
from langchain_core.documents import Document
from pydantic import BaseModel, Field

TOP_K = 4
LOG_FILE = Path("unanswered.csv")
REFUSAL = "I can only answer questions about Riverbend's policies. I've passed your question on to HR."
SYSTEM_PROMPT = """You answer employees' questions about the policies of Riverbend Software.
Use only the numbered sources from the employee handbook in the user's message.
Cite the number of every source that you used.
Answer in one to three plain sentences, without the source numbers.
If the question isn't about a policy in the sources, reply "I don't know." and cite no sources."""


class Answer(BaseModel):
    text: str = Field(description="The answer, written only from the sources")
    sources: list[int] = Field(
        description="The numbers of the sources that the answer used"
    )


def make_reader():
    """Builds the chat model from the MODEL setting, with replies shaped as an Answer."""
    load_dotenv()
    model = init_chat_model(os.getenv("MODEL"), temperature=0)
    return model.with_structured_output(Answer)


def build_prompt(question: str, chunks: list[Document]) -> str:
    """Numbers the chunks as sources, and adds the question after them."""
    sources = []
    for number, chunk in enumerate(chunks, start=1):
        sources.append(f"[{number}] {chunk.page_content}")
    joined = "\n\n".join(sources)
    return f"Sources:\n\n{joined}\n\nQuestion: {question}"


def ask(question: str, store: Chroma, reader) -> tuple[Answer, list[str]]:
    """Answers a question from the closest chunks, with the file and page of each cited source."""
    chunks = store.similarity_search(question, k=TOP_K)
    messages = [
        SystemMessage(SYSTEM_PROMPT),
        HumanMessage(build_prompt(question, chunks)),
    ]
    answer = reader.invoke(messages)
    citations = []
    for number in answer.sources:
        if 1 <= number <= len(chunks):
            chunk = chunks[number - 1]
            label = f"{chunk.metadata['source']}, page {chunk.metadata['page']}"
            if label not in citations:
                citations.append(label)
    return answer, citations


def log_unanswered(question: str) -> None:
    """Adds a question that the handbook couldn't answer to the CSV log for HR."""
    is_new = not LOG_FILE.exists()
    with LOG_FILE.open("a", newline="", encoding="utf-8") as log_file:
        writer = csv.DictWriter(log_file, fieldnames=["time", "question"])
        if is_new:
            writer.writeheader()
        writer.writerow(
            {"time": datetime.now().isoformat(timespec="seconds"), "question": question}
        )


def reply_to(question: str, store: Chroma, reader) -> tuple[str, list[str]]:
    """Answers from the handbook with its sources, or refuses and logs the question for HR."""
    answer, citations = ask(question, store, reader)
    if not citations:
        log_unanswered(question)
        return REFUSAL, []
    return answer.text, citations
