"""
Streamlit UI for RAG Chatbot.

A simple web interface for interacting with the document Q&A system.
Supports model selection and streaming responses for faster interactions.
"""
import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

import streamlit as st
import requests
import json
import os
from typing import Dict, List, Generator

# Configuration - use environment variables directly for Docker compatibility
API_URL = os.getenv("API_URL", "http://localhost:8000")
ENABLE_STREAMING = os.getenv("ENABLE_STREAMING", "true").lower() == "true"

# Available models per provider - loaded from settings
try:
    from src.shared.config.settings import settings
    AVAILABLE_MODELS = settings.ui.available_models
except Exception:
    # Fallback if settings can't be loaded (shouldn't happen in normal operation)
    AVAILABLE_MODELS = {
        "anthropic": ["claude-3-5-sonnet-20241022", "claude-3-opus-20240229", "claude-3-haiku-20240307"],
        "openai": ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"],
        "ollama": ["llama3.2", "llama3.1", "phi3", "mistral", "qwen2.5"]
    }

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
    """Send query to API (non-streaming)"""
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


def query_api_stream(question: str, include_sources: bool = True, top_k: int = 5) -> Generator:
    """Send query to API with streaming response"""
    try:
        response = requests.post(
            f"{API_URL}/query/stream",
            json={
                "question": question,
                "include_sources": include_sources,
                "top_k": top_k
            },
            stream=True,
            timeout=60
        )

        if response.status_code == 200:
            for line in response.iter_lines():
                if line:
                    try:
                        data = json.loads(line.decode('utf-8'))
                        yield data
                    except json.JSONDecodeError:
                        continue
        else:
            yield {
                "type": "error",
                "data": f"API error: {response.status_code}"
            }
    except Exception as e:
        yield {"type": "error", "data": str(e)}


def get_cache_stats() -> Dict:
    """Get cache statistics"""
    try:
        response = requests.get(f"{API_URL}/cache/stats", timeout=5)
        if response.status_code == 200:
            return response.json()
        return None
    except Exception:
        return None


def get_indexed_files() -> List[str]:
    """Get list of indexed files from vector store"""
    try:
        response = requests.get(f"{API_URL}/status", timeout=5)
        if response.status_code == 200:
            # For now, we'll generate sample questions based on status
            # In future, can add endpoint to get actual file names
            return []
        return []
    except Exception:
        return []


def get_suggested_questions() -> List[str]:
    """Fetch dynamically generated questions from API"""
    try:
        response = requests.get(f"{API_URL}/suggested-questions", timeout=5)
        if response.status_code == 200:
            data = response.json()
            questions = data.get("questions", [])
            # Filter out empty or invalid questions
            return [q for q in questions if q and isinstance(q, str) and len(q) > 0]
        return []
    except Exception as e:
        # Log error for debugging
        import traceback
        print(f"Error fetching questions: {e}")
        traceback.print_exc()
        return []


def generate_sample_questions(num_docs: int) -> List[str]:
    """Generate sample questions based on indexed documents"""
    if num_docs == 0:
        return ["Please index documents first"]

    # Try to fetch dynamic questions from API
    dynamic_questions = get_suggested_questions()
    if dynamic_questions and len(dynamic_questions) > 0:
        print(f"✅ Fetched {len(dynamic_questions)} dynamic questions from API")
        return dynamic_questions

    print("⚠️ No dynamic questions available, using fallback")
    # Fallback to default questions if API call fails
    return [
        "What is the transformer architecture?",
        "How does attention mechanism work?",
        "What is BERT and how does it differ from GPT?",
        "Explain deep learning and neural networks",
        "What are Python best practices?"
    ]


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
            with st.expander("System Info", expanded=False):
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

        # Model selection
        st.subheader("🤖 Model Selection")

        # Get current provider from health check
        current_model = health.get('llm_model', 'ollama/llama3.2')
        if '/' in current_model:
            current_provider = current_model.split('/')[0]
        else:
            current_provider = "ollama"

        # Provider selection
        providers = list(AVAILABLE_MODELS.keys())
        provider_index = providers.index(current_provider) if current_provider in providers else 0

        selected_provider = st.selectbox(
            "Provider",
            providers,
            index=provider_index,
            help="Select the LLM provider. Note: Changing provider requires restarting the API with updated .env"
        )

        # Model selection for chosen provider
        available_models_for_provider = AVAILABLE_MODELS.get(selected_provider, [])
        selected_model = st.selectbox(
            "Model",
            available_models_for_provider,
            help=f"Select the {selected_provider} model. Note: Changing model requires restarting the API with updated .env"
        )

        # Display current active model
        st.info(f"**Active:** {current_model}")
        if f"{selected_provider}/{selected_model}" != current_model:
            st.warning("⚠️ Model selection different from active model. Update .env and restart API to apply.")

        st.divider()

        # Query settings
        st.subheader("🎛️ Query Settings")
        use_streaming = st.checkbox("Enable streaming", value=ENABLE_STREAMING, help="Stream responses for faster initial output")
        top_k = st.slider("Number of results", min_value=1, max_value=10, value=5)
        include_sources = st.checkbox("Include sources", value=True)

        # Cache stats
        cache_stats = get_cache_stats()
        if cache_stats and cache_stats.get("enabled"):
            with st.expander("💾 Cache Stats"):
                st.metric("Cached Entries", cache_stats.get("entries", 0))
                st.caption("Similar queries are cached for faster responses")

        # Sample questions (dynamic based on indexed docs)
        st.subheader("💡 Try These Questions")
        num_docs = health.get('vector_store_size', 0)
        sample_questions = generate_sample_questions(num_docs)

        for idx, q in enumerate(sample_questions):
            # Truncate long questions for button display
            button_text = f"❓ {q[:40]}..." if len(q) > 40 else f"❓ {q}"
            if st.button(button_text, key=f"sample_{idx}", use_container_width=True):
                # Store in session state to process after re-render
                st.session_state['pending_question'] = q
                st.rerun()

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

    # Check if there's a pending question from sample questions first
    prompt = None
    if "pending_question" in st.session_state:
        prompt = st.session_state.pop('pending_question')

    # Always show the input box (even when processing pending question)
    user_input = st.chat_input("Ask a question about your documents...")

    # Use user input if no pending question
    if not prompt and user_input:
        prompt = user_input

    # Process question
    if prompt:
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})

        with st.chat_message("user"):
            st.markdown(prompt)

        # Get response
        with st.chat_message("assistant"):
            if use_streaming:
                # Streaming response
                import time
                start_time = time.time()

                answer = ""
                sources = []
                confidence = "medium"
                cache_hit = False

                # Create placeholder for streaming text
                message_placeholder = st.empty()
                cache_indicator = st.empty()
                metrics_placeholder = st.empty()

                # Show initial "thinking" indicator
                message_placeholder.markdown("🤔 _Thinking..._")

                try:
                    for chunk in query_api_stream(prompt, include_sources, top_k):
                        chunk_type = chunk.get("type")

                        if chunk_type == "cache_hit":
                            cache_hit = chunk.get("data", False)
                            if cache_hit:
                                cache_indicator.success("⚡ Cache hit - faster response!")

                        elif chunk_type == "content":
                            answer += chunk.get("data", "")
                            message_placeholder.markdown(answer + "▌")

                        elif chunk_type == "sources":
                            sources = chunk.get("data", [])

                        elif chunk_type == "confidence":
                            confidence = chunk.get("data", "medium")

                        elif chunk_type == "error":
                            error_msg = f"❌ Error: {chunk.get('data', 'Unknown error')}"
                            message_placeholder.error(error_msg)
                            answer = error_msg
                            break

                        elif chunk_type == "done":
                            # Final update without cursor
                            message_placeholder.markdown(answer)
                            break

                    # Calculate response time
                    response_time = time.time() - start_time

                    # Clear cache indicator after a moment
                    if cache_hit:
                        cache_indicator.empty()

                    # Display metrics
                    if answer and not answer.startswith("❌"):
                        # Confidence and response time
                        col1, col2 = st.columns(2)
                        with col1:
                            confidence_class = f"confidence-{confidence}"
                            st.markdown(
                                f'<p class="{confidence_class}">Confidence: {confidence.upper()}</p>',
                                unsafe_allow_html=True
                            )
                        with col2:
                            cache_indicator_text = " (cached)" if cache_hit else ""
                            st.markdown(
                                f'<p style="color: #888;">⏱️ Response time: {response_time:.2f}s{cache_indicator_text}</p>',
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

                except Exception as e:
                    error_msg = f"❌ Streaming error: {str(e)}"
                    message_placeholder.error(error_msg)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_msg
                    })
            else:
                # Non-streaming response
                import time
                start_time = time.time()

                with st.spinner("Thinking..."):
                    result = query_api(prompt, include_sources, top_k)

                response_time = time.time() - start_time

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

                    # Display confidence and response time
                    col1, col2 = st.columns(2)
                    with col1:
                        confidence_class = f"confidence-{confidence}"
                        st.markdown(
                            f'<p class="{confidence_class}">Confidence: {confidence.upper()}</p>',
                            unsafe_allow_html=True
                        )
                    with col2:
                        st.markdown(
                            f'<p style="color: #888;">⏱️ Response time: {response_time:.2f}s</p>',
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
