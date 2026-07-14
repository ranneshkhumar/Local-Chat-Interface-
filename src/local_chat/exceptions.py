class OllamaError(Exception):
    """Base exception class for all errors originating from the Ollama client."""
    pass


class OllamaConnectionError(OllamaError):
    """Raised when the Ollama API is unreachable (e.g., service is stopped)."""
    pass


class OllamaAPIError(OllamaError):
    """Raised when Ollama returns an unsuccessful HTTP response (non-2xx)."""
    
    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"Ollama API error {status_code}: {detail}")
