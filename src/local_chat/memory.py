import logging
from typing import List
from src.local_chat.models import ChatMessage, MessageRole

logger = logging.getLogger(__name__)


class MemoryManager:
    """Manages context window trimming for conversation histories."""

    def __init__(self, max_turns: int) -> None:
        self.max_turns = max_turns
        logger.debug("MemoryManager initialized with max_turns=%d", max_turns)

    def trim(self, messages: List[ChatMessage]) -> None:
        """Trim messages in-place to stay within max_turns.
        
        Always preserves the system prompt at index 0. Keeps at most max_turns USER/ASSISTANT pairs.
        Maximum total message count allowed: 1 + 2 * max_turns.
        """
        max_allowed = 1 + 2 * self.max_turns
        while len(messages) > max_allowed:
            # Check if we can trim a USER/ASSISTANT pair
            if len(messages) >= 3 and messages[1].role == MessageRole.USER and messages[2].role == MessageRole.ASSISTANT:
                messages.pop(1)  # Remove USER
                messages.pop(1)  # Remove ASSISTANT
                logger.debug("Trimmed oldest USER/ASSISTANT turn pair from history. Current count: %d", len(messages))
            elif len(messages) > 1:
                # Fallback pop index 1 if turns are mismatched
                messages.pop(1)
                logger.debug("Trimmed oldest non-pair message from history. Current count: %d", len(messages))
            else:
                break
