"""
LLM client for generating responses using LangChain's unified interface.

This is a thin wrapper around LangChain that uses a factory pattern to create
the appropriate LLM based on provider configuration. LangChain handles all the
complexity of different providers.

Supported Providers (via LangChain):
- Anthropic (Claude): ChatAnthropic
- OpenAI (GPT): ChatOpenAI
- Ollama (local): ChatOllama

Benefits of this approach:
- ~60 lines instead of ~215 (simplified by 72%)
- LangChain's BaseChatModel provides unified interface
- No need for provider-specific logic in generate()
- Easy to add new providers - just add to factory
"""
from typing import Optional
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.language_models import BaseChatModel
from src.shared.logging.logger import get_logger
from src.shared.config.settings import settings

logger = get_logger(__name__)


def create_llm(
    provider: Optional[str] = None,
    model: Optional[str] = None,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
    **kwargs
) -> BaseChatModel:
    """
    Factory function to create a LangChain LLM instance.

    This is the only place that knows about provider-specific implementations.
    Everything else just uses the unified BaseChatModel interface.

    Args:
        provider: LLM provider ('anthropic', 'openai', 'ollama')
        model: Model name
        temperature: Sampling temperature
        max_tokens: Maximum tokens to generate
        **kwargs: Additional provider-specific arguments

    Returns:
        BaseChatModel: Initialized LangChain chat model
    """
    provider = provider or settings.llm.provider
    model = model or settings.llm.model
    temperature = temperature or settings.llm.temperature
    max_tokens = max_tokens or settings.llm.max_tokens

    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=model,
            anthropic_api_key=kwargs.get('api_key') or settings.anthropic_api_key,
            temperature=temperature,
            max_tokens=max_tokens
        )

    elif provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=model,
            openai_api_key=kwargs.get('api_key') or settings.openai_api_key,
            temperature=temperature,
            max_tokens=max_tokens
        )

    elif provider == "ollama":
        from langchain_ollama import ChatOllama
        base_url = kwargs.get('base_url') or settings.llm.base_url or "http://localhost:11434"
        return ChatOllama(
            model=model,
            base_url=base_url,
            temperature=temperature,
            num_predict=max_tokens
        )

    else:
        raise ValueError(
            f"Unsupported provider: {provider}. "
            f"Supported: 'anthropic', 'openai', 'ollama'"
        )


class LLMClient:
    """
    Simplified LLM client using LangChain's unified interface.

    This class is now just a thin wrapper around LangChain's BaseChatModel.
    The factory pattern handles provider-specific initialization.
    """

    def __init__(self, llm: Optional[BaseChatModel] = None, **kwargs):
        """
        Initialize LLM client.

        Args:
            llm: Pre-initialized LangChain LLM (optional)
            **kwargs: Arguments passed to create_llm() if llm not provided
        """
        self.llm = llm or create_llm(**kwargs)
        logger.info(f"Initialized LLM client: {type(self.llm).__name__}")

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        Generate a response using LangChain's unified interface.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            **kwargs: Additional arguments (passed to LangChain)

        Returns:
            Generated text response
        """
        # Build messages using LangChain's message types
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))

        # LangChain's invoke() handles everything!
        response = self.llm.invoke(messages, **kwargs)

        logger.info(f"Generated response (length: {len(response.content)})")
        return response.content

    def generate_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ):
        """
        Generate a streaming response using LangChain's streaming interface.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            **kwargs: Additional arguments (passed to LangChain)

        Yields:
            Chunks of generated text
        """
        # Build messages
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))

        # Use LangChain's stream() method
        logger.info("Starting streaming response generation")
        for chunk in self.llm.stream(messages, **kwargs):
            if hasattr(chunk, 'content') and chunk.content:
                yield chunk.content
