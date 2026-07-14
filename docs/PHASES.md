# Project Development Phases

This document records the evolution of the **Local Chat Interface** project. Rather than simply building a chatbot, this project was designed as a structured learning journey into the architecture behind modern Large Language Model (LLM) applications.

Each phase introduces one core concept, builds upon the previous implementation, and follows production-oriented software engineering principles.

---

# Learning Objectives

By completing this project, the following concepts were explored and implemented:

| Concept | Status |
|----------|--------|
| Ollama HTTP API | ✅ |
| Structured Request/Response Models | ✅ |
| Streaming Responses | ✅ |
| Conversation Memory | ✅ |
| System Prompts | ✅ |
| Runtime Model Switching | ✅ |
| Generation Parameters | ✅ |
| Context Window Management | ✅ |

---

# Phase 1 — Basic Chat

## Goal

Build a production-grade client capable of communicating with a local Ollama server.

## Problem

The application needed a structured and reusable way to communicate with a local language model instead of relying on shell commands.

## Solution

Implemented an HTTP client using **httpx** that communicates directly with Ollama's `/api/chat` endpoint.

The project introduced:

- Configuration management using Pydantic Settings
- Structured request and response models
- Custom exception hierarchy
- Health check support
- Interactive CLI

## Concepts Learned

- HTTP communication
- REST APIs
- Configuration management
- Pydantic models
- Separation of concerns
- Custom exceptions

## Major Components

- config.py
- client.py
- models.py
- exceptions.py
- main.py

---

# Phase 2 — Streaming Responses

## Goal

Receive responses incrementally instead of waiting for the complete answer.

## Problem

Waiting for an entire response before displaying anything created poor user experience.

## Solution

Implemented streaming using Ollama's streaming API.

The client now:

- Opens a streaming HTTP connection
- Parses NDJSON chunks
- Yields generated text progressively
- Streams directly into the terminal

## Concepts Learned

- Streaming APIs
- Python generators
- Incremental rendering
- Rich terminal output

## Major Components

- stream_chat()
- Rich streaming UI
- Generator-based response pipeline

---

# Phase 3 — Conversation History

## Goal

Allow the model to remember previous interactions.

## Problem

Each request was independent.

The model had no memory because only the newest message was sent.

## Solution

Introduced a Conversation class responsible for maintaining message history.

Each request now contains:

- System message
- Previous conversation
- Current user message

This enables multi-turn conversations.

## Concepts Learned

- Conversation state
- Context accumulation
- Runtime memory
- Message history management

## Major Components

- conversation.py
- Chat history management

---

# Phase 4 — System Prompts

## Goal

Support configurable assistant personas.

## Problem

The assistant always behaved the same way.

There was no mechanism for controlling behavior without modifying prompts manually.

## Solution

Added support for System Prompts.

Implemented:

- Default assistant persona
- Custom personas
- Runtime persona switching
- Persona preservation after clearing conversation

## Example Personas

- Helpful Assistant
- Pirate
- Python Tutor
- Professional Chef

## Concepts Learned

- System prompts
- Prompt engineering
- Persona design
- Instruction hierarchy

## Major Components

- personas.py
- Conversation system prompt support

---

# Phase 5 — Dynamic Model Switching

## Goal

Allow changing LLMs during runtime.

## Problem

Changing models required restarting the application.

## Solution

Introduced a Session object responsible for runtime state.

The active model became session state instead of configuration.

Implemented:

- Installed model discovery
- Runtime model switching
- Active model tracking

## Concepts Learned

- Runtime state
- Stateless clients
- Dependency injection
- Model abstraction

## Major Components

- session.py
- list_models()
- Runtime model switching

---

# Phase 6 — Generation Parameters

## Goal

Allow runtime control over model generation behavior.

## Problem

The application always generated responses using default sampling parameters.

## Solution

Introduced GenerationSettings.

Supported runtime configuration of:

- Temperature
- Top P
- Top K
- Repeat Penalty
- Seed
- Maximum Generated Tokens

These parameters are sent to Ollama through the request's options field.

## Concepts Learned

- Sampling
- Temperature
- Deterministic generation
- Creative generation
- Runtime parameter management

## Major Components

- generation.py
- Session generation settings
- CLI parameter commands

---

# Phase 7 — Context Window Management

## Goal

Prevent conversation history from growing indefinitely.

## Problem

Conversation history continually expanded.

Sending every previous message eventually exceeds the model's context window.

## Solution

Implemented a sliding context window.

Conversation history is managed using a dedicated MemoryManager.

Key features:

- Preserves System Prompt
- Removes oldest conversational turns
- Runtime configurable context size
- Turn-based history management

The application—not the language model—decides what information remains available.

## Concepts Learned

- Context windows
- Sliding window algorithms
- Memory management
- Conversation trimming
- Runtime context control

## Major Components

- memory.py
- Context commands
- Sliding history window

---

# Final Architecture

```
                Session
                   │
    ┌──────────────┼──────────────┐
    ▼              ▼              ▼
Active Model   Conversation   Generation Settings
                     │
                     ▼
              Memory Manager
                     │
                     ▼
               Ollama Client
                     │
                     ▼
               Local Ollama API
```

---

# Software Engineering Principles Applied

Throughout the project the following design principles were consistently followed:

- Separation of Concerns
- Single Responsibility Principle
- Layered Architecture
- Stateless Communication Layer
- Runtime State Management
- Type Safety
- Dependency Injection
- Modular Design
- Production-Oriented Logging
- Configuration over Hardcoding

---

# Skills Acquired

By completing this project, the following practical skills were developed:

### Python

- Pydantic
- HTTPX
- Rich
- Generators
- Context Managers
- Type Hints

### AI Engineering

- Ollama API
- Prompt Engineering
- Streaming LLM Responses
- Conversation State
- System Prompts
- Sampling Parameters
- Context Window Management

### Software Architecture

- Runtime State
- Configuration Management
- Layered Design
- Session Management
- Memory Management
- Production-grade Project Structure

---

# Future Enhancements

The current implementation serves as the foundation for more advanced AI applications.

Possible future extensions include:

- Persistent conversation storage
- SQLite conversation database
- Chat history export
- Markdown rendering
- File attachments
- Retrieval-Augmented Generation (RAG)
- Tool Calling
- Function Calling
- Voice Interface
- Web Interface
- Desktop GUI
- Multi-Agent Workflows

---

# Conclusion

The objective of this project was not simply to build a terminal chatbot.

Instead, the project focused on understanding the core architectural building blocks required for modern LLM-powered applications.

By the end of these seven phases, the application evolved into a reusable local AI engine capable of:

- Communicating with local language models
- Streaming responses
- Managing conversation history
- Applying system prompts
- Switching models dynamically
- Controlling generation behavior
- Managing context windows

This foundation can now be reused to build more advanced systems such as Retrieval-Augmented Generation (RAG), AI assistants, coding copilots, research assistants, and multi-agent applications.