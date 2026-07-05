import copy
import os
import shutil

import streamlit as st
from dotenv import load_dotenv
from langchain_core.runnables import RunnableLambda

from helpers.chain import build_chain
from helpers.loader import load_pdf, load_youtube_transcript
from helpers.retriever import HybridRetriever

load_dotenv()

# ============================
# Page config
# ============================
st.set_page_config(
    page_title="Lumi - Your Study Assistant",
    layout="wide",
    page_icon="",
)


# ============================
# Utilities
# ============================
def safe_delete_folder(path: str, ignore_errors: bool = True) -> None:
    if not os.path.exists(path):
        return

    try:
        shutil.rmtree(path)
    except Exception as exc:
        if not ignore_errors:
            raise
        print(f"Warning: Could not delete {path}: {exc}")


# ============================
# Session state
# ============================
DEFAULT_STATE = {
    "collections": {},
    "active_collection": None,
    "messages": [],
    "last_preview": None,
    "sidebar_top_k": 4,
    "sidebar_use_reranker": True,
}

for key, default_value in DEFAULT_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = copy.deepcopy(default_value)


# ============================
# Header
# ============================
st.title("Lumi - Your Study Assistant")
st.caption("Upload study materials and get AI-powered insights")


# ============================
# Upload Section
# ============================
with st.expander("Upload Sources", expanded=True):
    collection_name = st.text_input(
        "Collection Name",
        placeholder="Week 1: Lecture Notes",
    )

    col1, col2 = st.columns(2)

    with col1:
        uploaded_files = st.file_uploader(
            "PDF Documents",
            type="pdf",
            accept_multiple_files=True,
        )

    with col2:
        youtube_url = st.text_input(
            "YouTube Video URL",
            placeholder="https://youtube.com/watch?v=...",
        )

process_btn = st.button("Process Materials")

if process_btn:
    normalized_name = collection_name.strip()

    if not normalized_name:
        st.error("Provide a collection name.")
    elif normalized_name in st.session_state.collections:
        st.error("Collection already exists.")
    elif not (uploaded_files or youtube_url.strip()):
        st.error("Upload a PDF or provide a YouTube URL.")
    else:
        safe_delete_folder("./data")
        os.makedirs("./data", exist_ok=True)

        retriever = HybridRetriever()
        all_docs = []

        try:
            if uploaded_files:
                for uploaded_file in uploaded_files:
                    file_path = os.path.join("./data", uploaded_file.name)

                    with open(file_path, "wb") as output_file:
                        output_file.write(uploaded_file.getbuffer())

                    try:
                        all_docs.extend(load_pdf(file_path))
                    finally:
                        if os.path.exists(file_path):
                            os.remove(file_path)

            if youtube_url.strip():
                all_docs.extend(load_youtube_transcript(youtube_url.strip()))

            if not all_docs:
                st.error("No valid content was processed.")
            else:
                retriever.ingest_documents(all_docs)
                st.session_state.collections[normalized_name] = retriever
                st.session_state.active_collection = normalized_name
                st.session_state.messages = []
                st.success(
                    f"Processed {len(retriever.get_all_documents())} chunks. "
                    "The collection is ready for questions."
                )

        except Exception as exc:
            st.error(f"Processing failed: {exc}")


# ============================
# Chat Section
# ============================
if st.session_state.active_collection:
    st.divider()
    st.subheader("Chat with Lumi")

    retriever_obj = st.session_state.collections[
        st.session_state.active_collection
    ]

    active_retriever = retriever_obj.get_retriever(
        k=int(st.session_state.sidebar_top_k),
        rerank=bool(st.session_state.sidebar_use_reranker),
    )

    all_docs = retriever_obj.get_all_documents()

    with st.expander("Select Specific Chunks (optional)", expanded=False):
        selected_chunk_indices = st.multiselect(
            "Chunks to focus on:",
            options=list(range(len(all_docs))),
            format_func=lambda index: (
                f"Chunk {index + 1}: "
                f"{all_docs[index].page_content[:100]}..."
            ),
        )

    selected_chunks = (
        [all_docs[index] for index in selected_chunk_indices]
        if selected_chunk_indices
        else None
    )

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input("Ask Lumi...")

    if question:
        st.session_state.messages.append(
            {"role": "user", "content": question}
        )

        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            placeholder = st.empty()

            try:
                # RunnableLambda implements .invoke(), just like a LangChain retriever.
                # When chunks are manually selected, retrieval is restricted to them.
                question_retriever = (
                    RunnableLambda(lambda _query: selected_chunks)
                    if selected_chunks
                    else active_retriever
                )

                qa_chain = build_chain(retriever=question_retriever)
                chat_history = st.session_state.messages[:-1]

                result = qa_chain.invoke(
                    {
                        "query": question,
                        "chat_history": chat_history,
                    }
                )

                if result.get("identity_response"):
                    response = result.get(
                        "answer",
                        "I'm Lumi, your study assistant.",
                    )
                else:
                    response = f"""\
**From Your Materials:**  
{result.get("context_answer", "No information found.")}

**Lumi's Analysis:**  
{result.get("analysis_answer", "No analysis generated.")}
"""

                placeholder.markdown(response)

                source_documents = result.get("source_documents", [])
                if source_documents:
                    with st.expander(
                        "View Source References",
                        expanded=False,
                    ):
                        for index, doc in enumerate(source_documents):
                            source_type = (
                                "🎬"
                                if "youtube"
                                in doc.metadata.get("type", "").lower()
                                else "📄"
                            )
                            title = doc.metadata.get(
                                "title",
                                doc.metadata.get("source", "Unknown"),
                            )

                            st.caption(
                                f"{source_type} Source {index + 1}: {title}"
                            )
                            preview = doc.page_content[:300]
                            if len(doc.page_content) > 300:
                                preview += "..."
                            st.text(preview)
                            st.divider()

                st.session_state.messages.append(
                    {"role": "assistant", "content": response}
                )

            except Exception as exc:
                placeholder.error(f"Error: {exc}")


# ============================
# Reset
# ============================
if st.button("Start New Session"):
    safe_delete_folder("./data")

    for key, default_value in DEFAULT_STATE.items():
        st.session_state[key] = copy.deepcopy(default_value)

    st.rerun()


# ============================
# Sidebar Controls
# ============================
with st.sidebar:
    st.markdown("## Lumi Controls")
    st.markdown("---")
    st.markdown("### Document Collections")

    if not st.session_state.collections:
        st.info("No collections created yet. Upload materials to start.")
    else:

        def on_collection_change() -> None:
            st.session_state.messages = []

        st.selectbox(
            "Active Collection",
            options=list(st.session_state.collections.keys()),
            key="active_collection",
            on_change=on_collection_change,
            help="Switch between your processed document sets.",
        )

        st.markdown("---")

        if st.button("Delete Current Collection"):
            collection_to_delete = st.session_state.active_collection

            if collection_to_delete:
                retriever_to_delete = st.session_state.collections.pop(
                    collection_to_delete
                )
                retriever_to_delete.clear()

                st.session_state.active_collection = next(
                    iter(st.session_state.collections),
                    None,
                )
                st.session_state.messages = []

                st.toast(
                    f"Collection '{collection_to_delete}' deleted.",
                    icon="✅",
                )
                st.rerun()

    st.markdown("---")
    st.markdown("### Retrieval Settings")

    st.number_input(
        "Top-K results (after rerank)",
        min_value=1,
        max_value=20,
        value=int(st.session_state.sidebar_top_k),
        step=1,
        key="sidebar_top_k",
        help=(
            "How many chunks to pass to the QA chain after hybrid "
            "retrieval and optional reranking."
        ),
    )

    st.checkbox(
        "Use reranker (Cross-Encoder)",
        value=bool(st.session_state.sidebar_use_reranker),
        key="sidebar_use_reranker",
        help="Improves relevance but takes more processing time.",
    )

    st.markdown("---")
    st.markdown("### How to use Lumi")
    st.markdown(
        """
1. Name a new collection  
2. Upload PDFs or paste a YouTube link  
3. Click **Process Materials**  
4. Select the collection and type your question
        """
    )

    st.markdown("---")
    st.markdown("**Tips for best results:**")
    st.markdown(
        """
- Use clear, specific questions  
- Combine multiple sources  
- Videos with English captions work best  
- Turn the reranker on for better relevance
        """
    )
