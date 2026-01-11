"""
LLM client for generating responses using Claude, OpenAI, or Ollama via LangChain.

Design Decisions:
- Uses LangChain for unified LLM interface
  * Easy switching between providers
  * Consistent API across all models
  * Built-in prompt management
  * Access to LangChain ecosystem

- Supported Providers:
  * Anthropic (Claude): Best quality, instruction following
  * OpenAI (GPT): Good quality, widely supported
  * Ollama: Free, local, open-source models

Benefits of LangChain:
- Simplified provider management
- Consistent interface for all LLMs
- Easy to add new providers
- Built-in retry logic and error handling
- Prompt templates and chains
"""
from typing import Optional, List, Dict
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.language_models import BaseChatModel
from src.utils.logger import get_logger
from src.config.settings import settings

logger = get_logger(__name__)


class LLMClient:
    """Client for interacting with LLM APIs using LangChain"""

    def __init__(
        self,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ):
        """
        Initialize LLM client using LangChain.

        Args:
            provider: LLM provider ('anthropic', 'openai', or 'ollama')
            model: Model identifier
            api_key: API key for the provider (not needed for ollama)
            base_url: Base URL for the API (for ollama, default: http://localhost:11434)
            temperature: Sampling temperature (default from settings)
            max_tokens: Maximum tokens to generate (default from settings)
        """
        self.provider = provider or settings.llm.provider
        self.model = model or settings.llm.model
        self.temperature = temperature or settings.llm.temperature
        self.max_tokens = max_tokens or settings.llm.max_tokens
        self.base_url = base_url

        # Initialize LangChain LLM based on provider
        self.llm: BaseChatModel = self._initialize_llm(api_key)

        logger.info(f"Initialized LLM client with LangChain: {self.provider} ({self.model})")

    def _initialize_llm(self, api_key: Optional[str] = None) -> BaseChatModel:
        """
        Initialize the appropriate LangChain LLM based on provider.

        Returns:
            BaseChatModel: Initialized LangChain chat model
        """
        if self.provider == "anthropic":
            from langchain_anthropic import ChatAnthropic

            api_key = api_key or settings.anthropic_api_key
            if not api_key:
                raise ValueError("ANTHROPIC_API_KEY is required for Anthropic")

            return ChatAnthropic(
                model=self.model,
                anthropic_api_key=api_key,
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )

        elif self.provider == "openai":
            from langchain_openai import ChatOpenAI

            api_key = api_key or settings.openai_api_key
            if not api_key:
                raise ValueError("OPENAI_API_KEY is required for OpenAI")

            return ChatOpenAI(
                model=self.model,
                openai_api_key=api_key,
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )

        elif self.provider == "ollama":
            from langchain_community.chat_models import ChatOllama

            # Ollama doesn't need API key
            base_url = self.base_url or settings.llm.base_url or "http://localhost:11434"
            logger.info(f"Using Ollama at {base_url}")

            return ChatOllama(
                model=self.model,
                base_url=base_url,
                temperature=self.temperature,
                num_predict=self.max_tokens  # Ollama uses num_predict instead of max_tokens
            )

        else:
            raise ValueError(
                f"Unsupported provider: {self.provider}. "
                f"Supported: 'anthropic', 'openai', 'ollama'"
            )

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> str:
        """
        Generate a response from the LLM using LangChain.

        Args:
            prompt: User prompt
            system_prompt: System prompt for context
            temperature: Sampling temperature (overrides default)
            max_tokens: Maximum tokens to generate (overrides default)

        Returns:
            Generated text response
        """
        try:
            # Build messages using LangChain message types
            messages = []

            if system_prompt:
                messages.append(SystemMessage(content=system_prompt))

            messages.append(HumanMessage(content=prompt))

            # Create a temporary LLM with custom params if provided
            if temperature is not None or max_tokens is not None:
                llm = self._create_llm_with_params(temperature, max_tokens)
            else:
                llm = self.llm

            # Invoke the LLM with messages
            response = llm.invoke(messages)

            # Extract text content from response
            response_text = response.content

            logger.info(f"Generated response (length: {len(response_text)})")
            return response_text

        except Exception as e:
            logger.error(f"Error generating response: {e}")
            if self.provider == "ollama":
                logger.info("Make sure Ollama is running: ollama serve")
                logger.info(f"And the model '{self.model}' is pulled: ollama pull {self.model}")
            raise

    def _create_llm_with_params(
        self,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> BaseChatModel:
        """
        Create a new LLM instance with custom parameters.

        Args:
            temperature: Custom temperature
            max_tokens: Custom max tokens

        Returns:
            BaseChatModel: New LLM instance with custom params
        """
        temp = temperature if temperature is not None else self.temperature
        tokens = max_tokens if max_tokens is not None else self.max_tokens

        if self.provider == "anthropic":
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(
                model=self.model,
                anthropic_api_key=settings.anthropic_api_key,
                temperature=temp,
                max_tokens=tokens
            )
        elif self.provider == "openai":
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(
                model=self.model,
                openai_api_key=settings.openai_api_key,
                temperature=temp,
                max_tokens=tokens
            )
        elif self.provider == "ollama":
            from langchain_community.chat_models import ChatOllama
            return ChatOllama(
                model=self.model,
                base_url=self.base_url or settings.llm.base_url or "http://localhost:11434",
                temperature=temp,
                num_predict=tokens
            )
        else:
            return self.llm
