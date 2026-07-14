# Local Chat Interface

A production-style Python application for interacting with local language models via the Ollama HTTP API.

This project is built incrementally for educational purposes, focusing on standard software engineering patterns (dependency injection, strict type modeling, custom exception boundaries, and clean CLI display structures).

## Learning Goals & Project Phases

1. **Basic Chat**: Synchronous HTTP connection to Ollama, payload parsing, health checking, and custom error boundaries.
2. **Streaming Responses**: Handling server-sent response chunks to print output token-by-token.
3. **Conversation Memory**: Appending chat history to request payloads to enable multi-turn conversations.
4. **System Prompts**: Configuring the model's persona/behavior guidelines.
5. **Temperature Control**: Toggling model creativity.
6. **Model Switching**: Changing active models programmatically.
7. **Context Window Management**: Truncating or summarizing chat history to fit inside LLM context limits.
8. **Architecture Refactoring**: Reviewing and polishing design patterns.

## Installation & Setup

1. Create and activate a Python virtual environment:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   ```
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the CLI:
   ```bash
   python -m src.local_chat.main
   ```
