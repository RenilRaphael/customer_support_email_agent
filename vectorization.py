from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from dotenv import load_dotenv
import os
import time


def stream_faq_chunks(file_path: str, chunk_size: int = 600, chunk_overlap: int = 80):
    """Generator that yields Document chunks lazily from a text file."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    buffer = []

    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            buffer.append(line)
            if not line.strip() and sum(len(x) for x in buffer) >= chunk_size * 2:
                raw_text = "".join(buffer)
                buffer.clear()
                for chunk in splitter.split_text(raw_text):
                    yield Document(page_content=chunk, metadata={"source": file_path})
        if buffer:
            raw_text = "".join(buffer)
            for chunk in splitter.split_text(raw_text):
                yield Document(page_content=chunk, metadata={"source": file_path})


def batch_items(iterable, batch_size: int = 10):
    """Generator that groups items from any iterable into fixed-size batches."""
    batch = []
    for item in iterable:
        batch.append(item)
        if len(batch) == batch_size:
            yield batch
            batch = []
    if batch:
        yield batch


def _add_batch_with_retry(vectorstore: Chroma, batch: list[Document], batch_num: int):
    while True:
        try:
            vectorstore.add_documents(batch)
            print(f"Embedded batch {batch_num} ({len(batch)} chunks)")
            time.sleep(0.2)
            return
        except Exception as e:
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                print(f"Rate limit hit on batch {batch_num}. Waiting 30 seconds...")
                time.sleep(30)
            else:
                raise


def load_vector(file_path: str = "dumE_FAQ.txt", persist_directory: str = "./chroma_db"):
    load_dotenv()
    emb_model = GoogleGenerativeAIEmbeddings(model="gemini-embedding-001")

    if os.path.exists(persist_directory) and os.listdir(persist_directory):
        print("Loading existing vector store...")
        vectorstore = Chroma(
            collection_name="dumE",
            persist_directory=persist_directory,
            embedding_function=emb_model,
        )
    else:
        print("Creating new vector store (this may take time)...")
        vectorstore = Chroma(
            collection_name="dumE",
            embedding_function=emb_model,
            persist_directory=persist_directory,
        )

        chunks = stream_faq_chunks(file_path, chunk_size=600, chunk_overlap=80)
        for batch_num, batch in enumerate(batch_items(chunks, batch_size=10), start=1):
            _add_batch_with_retry(vectorstore, batch, batch_num)

    return vectorstore.as_retriever(search_kwargs={"k": 3})

