import sys
import logging
from contextlib import contextmanager
from typing import Iterator
from rich.console import Console
from rich.panel import Panel

# Configure standard streams to use UTF-8 to prevent UnicodeEncodeError in Windows terminals
if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except AttributeError:
        # Fallback for old Python versions where reconfigure might not exist
        pass

from src.local_chat.config import Settings
from src.local_chat.client import OllamaClient
from pydantic import ValidationError
from src.local_chat.models import ChatMessage, MessageRole
from src.local_chat.exceptions import OllamaError
from src.local_chat.conversation import Conversation
from src.local_chat.personas import PERSONAS
from src.local_chat.session import Session
from src.local_chat.generation import GenerationSettings
from src.local_chat.memory import MemoryManager

# Initialize rich console for clean, colored CLI outputs
console = Console()


@contextmanager
def loading_indicator(cons: Console, message: str = "Thinking...") -> Iterator[None]:
    """Context manager to display a loading/thinking spinner.
    
    This allows substituting different loading animations easily later on.
    """
    with cons.status(f"[bold green]{message}[/bold green]", spinner="dots"):
        yield


def print_metrics(model: str, metrics: dict) -> None:
    """Print generation performance metrics in a clean block."""
    eval_duration_ns = metrics.get("eval_duration")
    eval_count = metrics.get("eval_count")
    
    if not eval_duration_ns or not eval_count:
        return
        
    duration_s = eval_duration_ns / 1e9
    speed = eval_count / duration_s if duration_s > 0 else 0.0
    
    console.print(f"[dim]──────────────────────────────────────[/dim]")
    console.print(f"[dim]Model:[/dim] {model}")
    console.print(f"[dim]Generation Time:[/dim] {duration_s:.2f} s")
    console.print(f"[dim]Tokens Generated:[/dim] {eval_count}")
    console.print(f"[dim]Speed:[/dim] {speed:.1f} tok/s")
    console.print(f"[dim]──────────────────────────────────────[/dim]")


def run_chat_loop(client: OllamaClient, settings: Settings) -> None:
    """Run an interactive CLI chat loop with system prompts, model switching, parameters, and context limits."""
    # Resolve starting system prompt and determine persona name
    default_key = settings.ollama_system_prompt.strip().lower()
    if default_key in PERSONAS:
        system_prompt = PERSONAS[default_key]
        active_persona = default_key.capitalize()
    else:
        # Fallback to check if setting matches predefined prompt strings
        system_prompt = settings.ollama_system_prompt
        active_persona = "Custom"
        for name, prompt_text in PERSONAS.items():
            if prompt_text.strip() == system_prompt.strip():
                active_persona = name.capitalize()
                break

    memory_manager = MemoryManager(max_turns=settings.conversation_max_turns)
    conversation = Conversation(system_prompt=system_prompt, memory_manager=memory_manager)
    generation_settings = GenerationSettings()
    session = Session(
        model=settings.ollama_default_model,
        conversation=conversation,
        generation_settings=generation_settings,
        memory_manager=memory_manager
    )

    console.print(
        Panel(
            f"[bold green]Local Chat Interface (Phase 7: Context Window Management)[/bold green]\n\n"
            f"Model:\n"
            f"[cyan]{session.current_model}[/cyan]\n\n"
            f"Persona:\n"
            f"[magenta]{active_persona}[/magenta]\n\n"
            f"Commands:\n"
            f"  [yellow]/model[/yellow]               - Show active model name\n"
            f"  [yellow]/models[/yellow]              - List installed models\n"
            f"  [yellow]/model <name>[/yellow]        - Switch active model\n"
            f"  [yellow]/persona[/yellow]             - View current persona details\n"
            f"  [yellow]/setpersona <name>[/yellow]  - Change persona (predefined name or custom prompt)\n"
            f"  [yellow]/params[/yellow]              - Show current generation parameters\n"
            f"  [yellow]/<param> <value>[/yellow]     - Update parameter (e.g. /temperature 1.2)\n"
            f"  [yellow]/resetparams[/yellow]         - Reset parameters to default values\n"
            f"  [yellow]/context[/yellow]             - Show current context usage details\n"
            f"  [yellow]/context <number>[/yellow]    - Update maximum history limit in turns (minimum 1)\n"
            f"  [yellow]/context reset[/yellow]      - Reset context size to default\n"
            f"  [yellow]/clear[/yellow]               - Clear conversation history\n"
            f"  [yellow]exit/quit[/yellow]            - Quit the chat session",
            title="Welcome",
            border_style="blue",
        )
    )

    while True:
        try:
            # Prompt the user for input
            user_input = console.input("\n[bold yellow]You[/bold yellow] > ").strip()
            
            # Allow clean exits
            if user_input.lower() in ("exit", "quit"):
                console.print("[yellow]Exiting chat session. Goodbye![/yellow]")
                break
                
            if not user_input:
                continue

            # Handle /models command (must check before /model <name>)
            if user_input.lower() == "/models":
                try:
                    installed_models = client.list_models()
                    console.print("\n[cyan]Installed Models:[/cyan]")
                    for m in installed_models:
                        if m == session.current_model:
                            console.print(f"  - [green]* {m}[/green] (active)")
                        else:
                            console.print(f"  - {m}")
                except OllamaError as err:
                    console.print(f"\n[bold red]Failed to retrieve models:[/bold red] {err}")
                continue

            # Handle /model command (with or without arguments)
            if user_input.lower().startswith("/model"):
                parts = user_input.split(maxsplit=1)
                if len(parts) == 1:
                    console.print(f"\n[cyan]Active Model:[/cyan] [bold]{session.current_model}[/bold]")
                    continue

                target_model = parts[1].strip()
                try:
                    installed_models = client.list_models()
                    # Perform exact or fallback match checking
                    if target_model in installed_models:
                        session.switch_model(target_model)
                        console.print(f"[cyan]Model switched successfully to:[/cyan] [bold]{target_model}[/bold]")
                    else:
                        fallback_match = None
                        for m in installed_models:
                            if m.lower() == target_model.lower() or m.split(":")[0].lower() == target_model.lower():
                                fallback_match = m
                                break
                        if fallback_match:
                            session.switch_model(fallback_match)
                            console.print(f"[cyan]Model switched successfully to:[/cyan] [bold]{fallback_match}[/bold]")
                        else:
                            console.print(f"[bold red]Error: Model '{target_model}' is not installed.[/bold red]")
                            console.print("[cyan]Use `/models` to list all installed models.[/cyan]")
                except OllamaError as err:
                    console.print(f"[bold red]Error checking installed models:[/bold red] {err}")
                continue

            # Handle /persona command
            if user_input.lower() == "/persona":
                console.print(f"\n[magenta]Active Persona:[/magenta] [bold]{active_persona}[/bold]")
                console.print(f"[magenta]System Prompt:[/magenta] {session.conversation.system_prompt}")
                console.print("\n[cyan]Predefined Options:[/cyan]")
                for name in PERSONAS:
                    console.print(f"  - [yellow]{name}[/yellow]")
                continue

            # Handle /setpersona command
            if user_input.lower().startswith("/setpersona"):
                parts = user_input.split(maxsplit=1)
                if len(parts) < 2:
                    console.print("\n[bold red]Error: Please specify a persona name or custom text.[/bold red]")
                    console.print("[cyan]Predefined options:[/cyan]")
                    for name in PERSONAS:
                        console.print(f"  - [yellow]{name}[/yellow]")
                    console.print("Or type a custom prompt: [yellow]/setpersona You are a Victorian butler.[/yellow]")
                    continue
                
                target = parts[1].strip()
                target_lower = target.lower()
                
                if target_lower in PERSONAS:
                    system_prompt = PERSONAS[target_lower]
                    active_persona = target_lower.capitalize()
                    session.conversation.update_system_prompt(system_prompt)
                    console.print(f"[magenta]System prompt updated to predefined persona [{active_persona}]:[/magenta] {system_prompt}")
                else:
                    system_prompt = target
                    active_persona = "Custom"
                    session.conversation.update_system_prompt(system_prompt)
                    console.print(f"[magenta]System prompt updated to custom persona:[/magenta] {system_prompt}")
                continue

            # Handle /params command
            if user_input.lower() == "/params":
                console.print("\n[cyan]Active Generation Parameters:[/cyan]")
                for k, v in session.generation_settings.model_dump().items():
                    val_str = f"{v:.4f}" if isinstance(v, float) else str(v)
                    console.print(f"  - [yellow]{k}[/yellow]: {val_str}")
                continue

            # Handle /resetparams command
            if user_input.lower() == "/resetparams":
                session.reset_generation_settings()
                console.print("[cyan]Generation parameters reset to defaults.[/cyan]")
                continue

            # Handle dynamic parameter updates
            param_commands = ["/temperature", "/top_p", "/top_k", "/repeat_penalty", "/seed", "/num_predict"]
            matched_command = None
            for cmd in param_commands:
                if user_input.lower().startswith(cmd):
                    matched_command = cmd
                    break

            if matched_command:
                parts = user_input.split(maxsplit=1)
                param_name = matched_command[1:]  # strip leading slash
                if len(parts) < 2:
                    current_val = getattr(session.generation_settings, param_name)
                    console.print(f"\n[bold red]Error: Please specify a value for {param_name}. Current: {current_val}[/bold red]")
                    continue

                value_str = parts[1].strip()
                try:
                    # Get target parameter type from GenerationSettings
                    field = session.generation_settings.model_fields[param_name]
                    field_type = field.annotation
                    
                    # Cast string input appropriately
                    if field_type == int:
                        casted_value = int(value_str)
                    elif field_type == float:
                        casted_value = float(value_str)
                    else:
                        casted_value = value_str

                    # Assign value to trigger validation
                    setattr(session.generation_settings, param_name, casted_value)
                    console.print(f"[cyan]{param_name} successfully set to:[/cyan] {casted_value}")
                except ValidationError as err:
                    msg = err.errors()[0]["msg"]
                    console.print(f"[bold red]Validation Error for {param_name}:[/bold red] {msg}")
                except ValueError:
                    expected_name = "integer" if field_type == int else "number"
                    console.print(f"[bold red]Error: Value must be a valid {expected_name}.[/bold red]")
                continue

            # Handle /context command
            if user_input.lower().startswith("/context"):
                parts = user_input.split(maxsplit=1)
                if len(parts) == 1:
                    msg_count = len(session.conversation.messages)
                    max_turns = session.memory_manager.max_turns
                    max_allowed_msgs = 1 + 2 * max_turns
                    turns_used = (msg_count - 1) // 2 if msg_count > 1 else 0
                    console.print(f"\n[cyan]Context Window Usage:[/cyan] {turns_used} / {max_turns} turns ({msg_count} / {max_allowed_msgs} messages)")
                    console.print(f"[dim]System prompt: {'Active' if msg_count > 0 else 'None'}[/dim]")
                    continue

                action = parts[1].strip()
                if action.lower() == "reset":
                    session.memory_manager.max_turns = settings.conversation_max_turns
                    session.conversation.trim_messages()
                    console.print(f"[cyan]Context window limit reset to default:[/cyan] {settings.conversation_max_turns} turns")
                    continue

                try:
                    new_limit = int(action)
                    if new_limit < 1:
                        console.print("[bold red]Error: Context limit must be at least 1 turn.[/bold red]")
                        continue
                    session.memory_manager.max_turns = new_limit
                    session.conversation.trim_messages()
                    console.print(f"[cyan]Context window limit updated to:[/cyan] {new_limit} turns")
                except ValueError:
                    console.print("[bold red]Error: Value must be a valid integer or 'reset'.[/bold red]")
                continue

            # Handle clear command
            if user_input.lower() == "/clear":
                session.conversation.clear()
                console.print("[cyan]Conversation history cleared. Active persona preserved.[/cyan]")
                continue

            # Handle /history command (developer only)
            if user_input.lower() == "/history":
                msg_count = len(session.conversation.messages)
                max_turns = session.memory_manager.max_turns
                max_msgs = 1 + 2 * max_turns
                console.print(f"\n[cyan]Raw Conversation History[/cyan] ({msg_count} / {max_msgs} messages limit, {max_turns} turns limit):")
                for idx, msg in enumerate(session.conversation.messages):
                    role_color = "red" if msg.role == MessageRole.SYSTEM else ("yellow" if msg.role == MessageRole.USER else "green")
                    console.print(f"  [{idx}] [bold {role_color}]{msg.role.value.upper()}[/bold {role_color}]: {msg.content}")
                continue

            # Add user message to conversation memory
            session.conversation.add_user_message(user_input)

            # Print Assistant Response prefix and stream chunks
            console.print("\n[bold green]Assistant[/bold green] > ", end="")
            
            assistant_response = ""
            metrics_container = {}
            generator = client.stream_chat(
                model=session.current_model,
                messages=session.conversation.messages,
                generation_settings=session.generation_settings,
                metrics=metrics_container
            )
            
            with loading_indicator(console, "Thinking..."):
                try:
                    first_chunk = next(generator)
                except StopIteration:
                    first_chunk = None

            if first_chunk is not None:
                console.print(first_chunk, end="", markup=False, highlight=False)
                console.file.flush()
                assistant_response += first_chunk
                
                for chunk in generator:
                    console.print(chunk, end="", markup=False, highlight=False)
                    console.file.flush()
                    assistant_response += chunk
            
            # Print a newline once the stream completes
            console.print()

            # Print generation performance metrics block
            print_metrics(session.current_model, metrics_container)

            # Record assistant response in conversation memory
            if assistant_response:
                session.conversation.add_assistant_message(assistant_response)

        except OllamaError as err:
            console.print(f"\n[bold red]Ollama client error:[/bold red] {err}")
        except KeyboardInterrupt:
            console.print("\n[yellow]Interrupted. Exiting chat session. Goodbye![/yellow]")
            break
        except Exception as exc:
            console.print(f"\n[bold red]Unexpected system error occurred:[/bold red] {exc}")
            break


def main() -> None:
    # 1. Load settings from environment/dotenv
    settings = Settings()
    
    # 2. Configure logging
    settings.setup_logging()
    
    logger = logging.getLogger("local_chat")
    logger.debug("Logging initialized successfully.")

    # 3. Instantiate and run client within context manager lifecycle
    try:
        with OllamaClient(settings) as client:
            # Perform health check
            if not client.health_check():
                console.print(
                    Panel(
                        f"[bold red]Initialization Failed[/bold red]\n"
                        f"Please ensure Ollama is running and model '{settings.ollama_default_model}' is pulled.\n"
                        f"Run: [bold cyan]ollama run {settings.ollama_default_model}[/bold cyan] to check status.",
                        title="Error",
                        border_style="red"
                    )
                )
                sys.exit(1)
            
            # Enter chat loop
            run_chat_loop(client, settings)
            
    except Exception as exc:
        console.print(f"[bold red]Failed to start local chat client:[/bold red] {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
