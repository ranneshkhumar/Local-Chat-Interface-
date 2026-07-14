import logging
from typing import List
from src.local_chat.models import ChatMessage, MessageRole
from src.local_chat.memory import MemoryManager

logger = logging.getLogger(__name__)


class Conversation:
    """Manages the memory of the conversation session.
    
    This class is responsible for storing, appending, and clearing
    the history of ChatMessage objects. It delegates context window trimming
    rules to a MemoryManager instance.
    """

    def __init__(self, system_prompt: str, memory_manager: MemoryManager) -> None:
        self._system_prompt = system_prompt
        self._memory_manager = memory_manager
        self._messages: List[ChatMessage] = []
        self._initialize_system_message()
        logger.debug("Conversation instance initialized with system prompt: '%s...'", system_prompt[:30])

    def _initialize_system_message(self) -> None:
        """Initialize the message history with only the system prompt."""
        self._messages = [ChatMessage(role=MessageRole.SYSTEM, content=self._system_prompt)]

    @property
    def messages(self) -> List[ChatMessage]:
        """Returns the list of messages in this conversation."""
        return self._messages

    @property
    def system_prompt(self) -> str:
        """Returns the active system prompt."""
        return self._system_prompt

    def update_system_prompt(self, new_prompt: str) -> None:
        """Updates the active system prompt and modifies/prepends it in the conversation history."""
        self._system_prompt = new_prompt
        if self._messages and self._messages[0].role == MessageRole.SYSTEM:
            self._messages[0].content = new_prompt
        else:
            self._messages.insert(0, ChatMessage(role=MessageRole.SYSTEM, content=new_prompt))
        logger.debug("System prompt updated: '%s...'", new_prompt[:30])

    def trim_messages(self) -> None:
        """Trim conversation history based on the memory manager's limits."""
        self._memory_manager.trim(self._messages)

    def add_user_message(self, content: str) -> None:
        """Appends a new user message to the conversation history.
        
        Trimming is deferred until after the assistant response to ensure the current prompt
        gets evaluated with full history context.
        """
        self._messages.append(ChatMessage(role=MessageRole.USER, content=content))
        logger.debug("Added user message of length %d. Total messages: %d", len(content), len(self._messages))

    def add_assistant_message(self, content: str) -> None:
        """Appends a new assistant message to the conversation history and trims history if necessary."""
        self._messages.append(ChatMessage(role=MessageRole.ASSISTANT, content=content))
        logger.debug("Added assistant message of length %d. Total messages: %d", len(content), len(self._messages))
        self.trim_messages()

    def clear(self) -> None:
        """Clears all conversation turns, preserving the current system prompt."""
        self._initialize_system_message()
        logger.info("Conversation history cleared, system prompt preserved.")
