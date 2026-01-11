"""
Streamlit UI for RAG Chatbot.

A simple web interface for interacting with the document Q&A system.
"""
import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

import streamlit as st
import requests
from typing import Dict, List
from src.config.settings import settings

# Configuration
API_URL = settings.ui.api_url

# Page config
st.set_page_config(
    page_title="Document Q&A Chatbot",
    page_icon="🤖",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
.main-header {
    font-size: 2.5rem;
    font-weight: bold;
    margin-bottom: 1rem;
}
.source-box {
    background-color: #f0f2f6;
    padding: 1rem;
    border-radius: 0.5rem;
    margin: 0.5rem 0;
}
.confidence-high {
    color: #28a745;
}
.confidence-medium {
    color: #ffc107;
}
.confidence-low {
    color: #dc3545;
}
</style>
""", unsafe_allow_html=True)


def check_api_health() -> Dict:
    """Check if API is available"""
    try:
        response = requests.get(f"{API_URL}/health", timeout=5)
        if response.status_code == 200:
            return response.json()
        return None
    except Exception as e:
        return None


def query_api(question: str, include_sources: bool = True, top_k: int = 5) -> Dict:
    """Send query to API"""
    try:
        response = requests.post(
            f"{API_URL}/query",
            json={
                "question": question,
                "include_sources": include_sources,
                "top_k": top_k
            },
            timeout=30
        )

        if response.status_code == 200:
            return response.json()
        else:
            return {
                "error": f"API error: {response.status_code}",
                "detail": response.json().get("detail", "Unknown error")
            }
    except Exception as e:
        return {"error": str(e)}


def index_documents() -> Dict:
    """Trigger document indexing"""
    try:
        response = requests.post(f"{API_URL}/index", timeout=300)
        if response.status_code == 200:
            return response.json()
        else:
            return {
                "error": f"API error: {response.status_code}",
                "detail": response.json().get("detail", "Unknown error")
            }
    except Exception as e:
        return {"error": str(e)}


def get_status() -> Dict:
    """Get index status"""
    try:
        response = requests.get(f"{API_URL}/status", timeout=5)
        if response.status_code == 200:
            return response.json()
        return None
    except Exception:
        return None


# Main app
def main():
    # Header
    st.markdown('<div class="main-header">🤖 Document Q&A Chatbot</div>', unsafe_allow_html=True)
    st.markdown("Ask questions about your documents and get AI-powered answers!")

    # Sidebar
    with st.sidebar:
        st.header("⚙️ Settings")

        # Health check
        health = check_api_health()
        if health:
            st.success("✅ API Connected")
            with st.expander("System Info", expanded=True):
                st.info(f"**Provider:** {health.get('llm_model', 'Unknown').split('/')[0]}")
                st.info(f"**Model:** {health.get('llm_model', 'Unknown')}")
                st.info(f"**Embedding:** {health.get('embedding_model', 'Unknown')}")
                st.info(f"**Documents:** {health.get('vector_store_size', 0)} chunks")
        else:
            st.error("❌ API Not Available")
            st.warning(f"Make sure the API server is running on {API_URL}")
            st.code("uvicorn src.api.main:app --reload", language="bash")
            return

        st.divider()

        # Query settings
        st.subheader("🎛️ Query Settings")
        top_k = st.slider("Number of results", min_value=1, max_value=10, value=5)
        include_sources = st.checkbox("Include sources", value=True)

        # Sample questions
        st.subheader("💡 Try These Questions")
        sample_questions = [
            "What is the Transformer architecture?",
            "Explain attention mechanism",
            "What is BERT and how does it work?",
            "How does self-attention differ from traditional attention?"
        ]
        for q in sample_questions:
            if st.button(f"❓ {q[:30]}...", key=q, use_container_width=True):
                st.session_state.sample_question = q

        st.divider()

        # Document management
        st.subheader("📚 Document Management")

        status = get_status()
        if status:
            st.metric("Indexed Chunks", status.get("num_chunks", 0))
            st.metric("Embedding Dimension", status.get("embedding_dimension", 0))

        if st.button("🔄 Re-index Documents", type="primary"):
            with st.spinner("Indexing documents... This may take a few minutes."):
                result = index_documents()
                if "error" in result:
                    st.error(f"Error: {result['error']}")
                else:
                    st.success(f"✅ Indexed {result.get('num_chunks', 0)} chunks from {result.get('num_documents', 0)} documents")
                    st.rerun()

    # Main content
    if health.get("vector_store_size", 0) == 0:
        st.warning("⚠️ No documents indexed yet. Please index documents using the sidebar.")
        return

    # Chat interface
    st.subheader("💬 Ask a Question")

    # Initialize chat history
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Display chat history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

            if message["role"] == "assistant" and "sources" in message:
                if message["sources"]:
                    with st.expander("📄 View Sources"):
                        for idx, source in enumerate(message["sources"], 1):
                            st.markdown(
                                f"**Source {idx}:** {source['filename']} "
                                f"(Chunk {source['chunk_id']}, "
                                f"Score: {source['similarity_score']:.2f})"
                            )

    # Check for sample question
    if "sample_question" in st.session_state:
        prompt = st.session_state.sample_question
        del st.session_state.sample_question
    else:
        prompt = st.chat_input("Ask a question about your documents...")

    # Process question
    if prompt:
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})

        with st.chat_message("user"):
            st.markdown(prompt)

        # Get response
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                result = query_api(prompt, include_sources, top_k)

                if "error" in result:
                    error_msg = f"❌ Error: {result['error']}"
                    st.error(error_msg)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_msg
                    })
                else:
                    answer = result.get("answer", "No answer generated")
                    confidence = result.get("confidence", "unknown")
                    sources = result.get("sources", [])

                    # Display answer
                    st.markdown(answer)

                    # Display confidence
                    confidence_class = f"confidence-{confidence}"
                    st.markdown(
                        f'<p class="{confidence_class}">Confidence: {confidence.upper()}</p>',
                        unsafe_allow_html=True
                    )

                    # Display sources
                    if sources:
                        with st.expander("📄 View Sources"):
                            for idx, source in enumerate(sources, 1):
                                st.markdown(
                                    f"**Source {idx}:** {source['filename']} "
                                    f"(Chunk {source['chunk_id']}, "
                                    f"Score: {source['similarity_score']:.2f})"
                                )

                    # Save to history
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "confidence": confidence,
                        "sources": sources
                    })

    # Chat management buttons
    if st.session_state.messages:
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🗑️ Clear Chat", use_container_width=True):
                st.session_state.messages = []
                st.rerun()
        with col2:
            if st.button("💾 Export Chat", use_container_width=True):
                chat_text = "\n\n".join([
                    f"**{msg['role'].upper()}:** {msg['content']}"
                    for msg in st.session_state.messages
                ])
                st.download_button(
                    "Download as Text",
                    chat_text,
                    file_name="chat_history.txt",
                    mime="text/plain",
                    use_container_width=True
                )


if __name__ == "__main__":
    main()
