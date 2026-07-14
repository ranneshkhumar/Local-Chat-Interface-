import logging
import json
from typing import List, Any, Iterator, Optional
import httpx

from src.local_chat.config import Settings
from src.local_chat.exceptions import OllamaError, OllamaAPIError, OllamaConnectionError
from src.local_chat.models import ChatMessage, ChatRequest, ChatResponse
from src.local_chat.generation import GenerationSettings

logger = logging.getLogger(__name__)


class OllamaClient:
    """Synchronous HTTP client for interacting directly with the local Ollama service."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.base_url = str(settings.ollama_base_url).rstrip("/")
        self.timeout = settings.ollama_timeout_seconds
        
        # Initialize the HTTPX client with connection pooling
        self._client = httpx.Client(
            base_url=self.base_url,
            timeout=self.timeout,
            headers={"Content-Type": "application/json"}
        )
        logger.debug("OllamaClient initialized with base_url: %s", self.base_url)

    def __enter__(self) -> "OllamaClient":
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()

    def close(self) -> None:
        """Close the underlying HTTPX client connection pool."""
        self._client.close()
        logger.debug("OllamaClient connection pool closed.")

    def list_models(self) -> List[str]:
        """
        Retrieve the list of installed model names from the local Ollama service.

        Returns:
            List[str]: A list of installed model names.

        Raises:
            OllamaConnectionError: If the server cannot be reached.
            OllamaAPIError: If the server returns a non-2xx status code.
        """
        logger.debug("Fetching installed models from Ollama API...")
        try:
            response = self._client.get("/api/tags")
        except httpx.RequestError as exc:
            logger.error("HTTP request failed: %s", exc)
            raise OllamaConnectionError(f"Could not connect to Ollama at {self.base_url}") from exc

        if response.status_code != 200:
            logger.error("Ollama list tags failed: %d - %s", response.status_code, response.text)
            raise OllamaAPIError(status_code=response.status_code, detail=response.text)

        try:
            data = response.json()
            models = data.get("models", [])
            return [m.get("name") for m in models if "name" in m]
        except Exception as exc:
            logger.error("Failed to parse list models response: %s", exc)
            raise OllamaAPIError(
                status_code=response.status_code,
                detail=f"Response serialization failed: {response.text}"
            ) from exc

    def health_check(self) -> bool:
        """
        Verify if the Ollama service is reachable and the configured default model is installed.

        Returns:
            bool: True if healthy, False otherwise.
        """
        target_model = self.settings.ollama_default_model
        logger.info("Performing health check against Ollama service...")
        
        try:
            installed_model_names = self.list_models()
            
            # Ollama models might be referred to with or without tags (e.g. 'gemma4' vs 'gemma4:latest')
            if target_model in installed_model_names:
                logger.info("Health check passed: Ollama is online and model '%s' is ready.", target_model)
                return True

            # Fallback check (some systems might strip :latest or tags differently)
            normalized_target = target_model.split(":")[0]
            normalized_installed = [name.split(":")[0] for name in installed_model_names]
            if normalized_target in normalized_installed:
                logger.warning(
                    "Health check warning: Exact model name '%s' was not found, but a variation matches. Proceeding.",
                    target_model
                )
                return True

            logger.error(
                "Health check failed: Model '%s' is not installed. Installed models: %s",
                target_model,
                installed_model_names
            )
            return False

        except OllamaError as e:
            logger.error("Health check failed due to communication error: %s", e)
            return False

    def chat(self, model: str, messages: List[ChatMessage], generation_settings: GenerationSettings) -> ChatResponse:
        """
        Send a list of conversation messages to Ollama's chat API.

        Args:
            model (str): The active model to run the chat against.
            messages (List[ChatMessage]): The conversation history (including the new user message).
            generation_settings (GenerationSettings): The active generation parameters.

        Returns:
            ChatResponse: The structured API response from the model.

        Raises:
            OllamaConnectionError: If the server cannot be reached.
            OllamaAPIError: If the server returns a non-2xx status code.
        """
        request_payload = ChatRequest(
            model=model,
            messages=messages,
            stream=False,
            options=generation_settings.model_dump()
        )
        
        # Serialize using Pydantic's serialization mechanisms
        payload_dict = request_payload.model_dump()
        
        logger.debug("Sending chat request to /api/chat: %s", payload_dict)
        
        try:
            response = self._client.post("/api/chat", json=payload_dict)
        except httpx.RequestError as exc:
            logger.error("HTTP request failed: %s", exc)
            raise OllamaConnectionError(f"Could not connect to Ollama at {self.base_url}") from exc

        if response.status_code != 200:
            logger.error("Ollama API call failed: %d - %s", response.status_code, response.text)
            raise OllamaAPIError(status_code=response.status_code, detail=response.text)
        
        try:
            response_json = response.json()
            return ChatResponse.model_validate(response_json)
        except Exception as exc:
            logger.error("Failed to parse API response: %s", exc)
            raise OllamaAPIError(
                status_code=response.status_code,
                detail=f"Response serialization failed: {response.text}"
            ) from exc

    def stream_chat(self, model: str, messages: List[ChatMessage], generation_settings: GenerationSettings, metrics: Optional[dict] = None) -> Iterator[str]:
        """
        Send a list of conversation messages to Ollama's chat API and stream back response content.

        Args:
            model (str): The active model to run the chat against.
            messages (List[ChatMessage]): The conversation history.
            generation_settings (GenerationSettings): The active generation parameters.
            metrics (Optional[dict]): A dictionary to populate with performance metrics upon completion.

        Yields:
            str: Newly generated assistant text chunks.

        Raises:
            OllamaConnectionError: If the server cannot be reached or a network error occurs.
            OllamaAPIError: If the server returns a non-2xx status code.
        """
        request_payload = ChatRequest(
            model=model,
            messages=messages,
            stream=True,
            options=generation_settings.model_dump()
        )
        
        payload_dict = request_payload.model_dump()
        logger.debug("Starting chat stream request to /api/chat: %s", payload_dict)
        
        try:
            with self._client.stream("POST", "/api/chat", json=payload_dict) as response:
                if response.status_code != 200:
                    try:
                        response.read()
                        detail = response.text
                    except Exception:
                        detail = "Failed to read error response"
                    logger.error("Ollama API stream call failed: %d - %s", response.status_code, detail)
                    raise OllamaAPIError(status_code=response.status_code, detail=detail)
                
                logger.info("Chat stream started.")
                
                done = False
                for line in response.iter_lines():
                    if not line.strip():
                        continue
                    
                    try:
                        chunk_json = json.loads(line)
                    except json.JSONDecodeError as exc:
                        logger.error("Invalid JSON chunk received: %s - Error: %s", line, exc)
                        continue
                    
                    try:
                        chunk_response = ChatResponse.model_validate(chunk_json)
                    except Exception as exc:
                        logger.error("Invalid schema in JSON chunk: %s - Error: %s", chunk_json, exc)
                        continue
                    
                    if chunk_response.done:
                        done = True
                        if metrics is not None:
                            metrics["total_duration"] = chunk_response.total_duration
                            metrics["load_duration"] = chunk_response.load_duration
                            metrics["prompt_eval_count"] = chunk_response.prompt_eval_count
                            metrics["prompt_eval_duration"] = chunk_response.prompt_eval_duration
                            metrics["eval_count"] = chunk_response.eval_count
                            metrics["eval_duration"] = chunk_response.eval_duration
                    
                    if chunk_response.message and chunk_response.message.content:
                        yield chunk_response.message.content
                
                if not done:
                    logger.warning("Unexpected stream termination: stream closed without 'done=True'.")
                else:
                    logger.info("Chat stream completed successfully.")
                    
        except httpx.HTTPError as exc:
            logger.error("HTTP error during streaming: %s", exc)
            raise OllamaConnectionError(f"Could not connect to Ollama at {self.base_url}") from exc
