import logging
from src.local_chat.conversation import Conversation

from src.local_chat.generation import GenerationSettings
from src.local_chat.memory import MemoryManager

logger = logging.getLogger(__name__)


class Session:
    """Manages the active model, conversation history, generation settings, and memory limits for the current session.
    
    This class encapsulates the runtime session variables, separating the state of the active model,
    history, options, and memory constraints from stateless components (like the Ollama client).
    """

    def __init__(self, model: str, conversation: Conversation, generation_settings: GenerationSettings, memory_manager: MemoryManager) -> None:
        self._current_model = model
        self._conversation = conversation
        self._generation_settings = generation_settings
        self._memory_manager = memory_manager
        logger.debug("Initialized session with model '%s', custom generation settings, and memory manager.", model)

    @property
    def current_model(self) -> str:
        """Returns the currently active model name."""
        return self._current_model

    @property
    def conversation(self) -> Conversation:
        """Returns the conversation manager instance."""
        return self._conversation

    @property
    def generation_settings(self) -> GenerationSettings:
        """Returns the active generation settings."""
        return self._generation_settings

    @property
    def memory_manager(self) -> MemoryManager:
        """Returns the active memory manager instance."""
        return self._memory_manager

    def switch_model(self, model_name: str) -> None:
        """Switch the active model for this session.
        
        Args:
            model_name (str): The name of the new model to activate.
        """
        logger.info("Session model switched: %s -> %s", self._current_model, model_name)
        self._current_model = model_name

    def reset_generation_settings(self) -> None:
        """Resets the generation parameters back to their defaults."""
        self._generation_settings = GenerationSettings()
        logger.info("Session generation parameters reset to defaults.")
