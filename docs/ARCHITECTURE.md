# Architecture

## Design Philosophy

The project follows a layered architecture.

Business state is separated from networking.

Runtime state is separated from configuration.

Communication is separated from presentation.

---

Session

Owns:

- Active model
- Conversation
- Generation settings
- Memory manager

---

Conversation

Owns:

- Chat messages
- System prompt

---

Memory Manager

Responsible for:

- Sliding context window
- History trimming

---

Generation Settings

Responsible for:

- Temperature
- Top-p
- Top-k
- Repeat penalty
- Seed

---

Ollama Client

Responsible for:

- HTTP communication
- Streaming
- Model discovery
- Health checks

---

Architecture Diagram

(Session diagram)