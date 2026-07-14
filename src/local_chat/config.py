import logging
from pydantic import Field, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """Application settings, loaded from environment variables or .env file."""
    
    ollama_base_url: HttpUrl = Field(default="http://localhost:11434")
    ollama_default_model: str = Field(default="gemma4:latest")
    ollama_timeout_seconds: float = Field(default=30.0, gt=0.0)
    log_level: str = Field(default="INFO")
    ollama_system_prompt: str = Field(default="You are a helpful assistant.")
    conversation_max_turns: int = Field(default=10, gt=0, description="Max history context turns")

    # Read configuration parameters from a local .env file if it exists
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    def setup_logging(self) -> None:
        """Initialize standard logging: INFO and above to a file, WARNING and above to console."""
        numeric_level = getattr(logging, self.log_level.upper(), None)
        if not isinstance(numeric_level, int):
            numeric_level = logging.INFO

        # Create file handler for detailed logs
        file_handler = logging.FileHandler("local_chat.log", encoding="utf-8")
        file_handler.setLevel(numeric_level)
        file_formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        file_handler.setFormatter(file_formatter)

        # Create console handler for warning and error output only
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)
        console_formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        console_handler.setFormatter(console_formatter)

        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(min(numeric_level, logging.WARNING))
        
        # Reset current handlers to prevent duplication
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
            
        root_logger.addHandler(file_handler)
        root_logger.addHandler(console_handler)

        # Set httpx logger level to WARNING to prevent network logging noise
        logging.getLogger("httpx").setLevel(logging.WARNING)
