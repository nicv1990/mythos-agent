"""
Mythos Agent — Rich Terminal Interface
A beautiful, color-coded CLI for interacting with the agent.
"""

import sys
import os
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.text import Text
from rich.live import Live
from rich.spinner import Spinner
from rich.table import Table
from rich import box

from mythos_agent import MythosAgent
from config import AGENT_NAME, AGENT_VERSION


console = Console()
agent = MythosAgent()


def print_banner():
    """Print the startup banner."""
    banner = f"""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║   ███╗   ███╗██╗   ██╗████████╗██╗  ██╗ ██████╗ ███████╗    ║
║   ████╗ ████║╚██╗ ██╔╝╚══██╔══╝██║  ██║██╔═══██╗██╔════╝   ║
║   ██╔████╔██║ ╚████╔╝    ██║   ███████║██║   ██║███████╗    ║
║   ██║╚██╔╝██║  ╚██╔╝     ██║   ██╔══██║██║   ██║╚════██║   ║
║   ██║ ╚═╝ ██║   ██║      ██║   ██║  ██║╚██████╔╝███████║   ║
║   ╚═╝     ╚═╝   ╚═╝      ╚═╝   ╚═╝  ╚═╝ ╚═════╝ ╚══════╝  ║
║                                                              ║
║          Local AI Agent • No API Keys • 100% Free            ║
║                         v{AGENT_VERSION}                            ║
╚══════════════════════════════════════════════════════════════╝
"""
    console.print(banner, style="bold cyan")


def print_status():
    """Print agent status."""
    status = agent.get_status()
    
    table = Table(title="Agent Status", box=box.ROUNDED, border_style="cyan")
    table.add_column("Property", style="bold white")
    table.add_column("Value", style="green")
    
    ollama_status = "✅ Connected" if status["ollama_connected"] else "❌ Not Connected"
    table.add_row("Ollama", ollama_status)
    table.add_row("Current Model", status["current_model"])
    table.add_row("Available Models", ", ".join(status["available_models"]) or "None")
    table.add_row("Chat History", f"{status['conversation_length']} messages")
    table.add_row("Tools Used", f"{status['tools_used']} calls")
    table.add_row("Auto-Run", "🟢 ON" if status["auto_run"] else "🔴 OFF")
    
    console.print(table)


def print_help():
    """Print available commands."""
    help_text = """
## Commands

| Command | Description |
|---------|-------------|
| `/status` | Show agent status and connection info |
| `/models` | List available Ollama models |
| `/model <name>` | Switch to a specific model |
| `/clear` | Clear conversation history |
| `/tools` | List available tools |
| `/help` | Show this help message |
| `/exit` or `/quit` | Exit the agent |

## Tips
- Just type naturally — the agent will route to the best model automatically
- Coding questions → **qwen2.5-coder**
- Reasoning/planning → **deepseek-r1**
- General/creative/multimodal → **gemma4**
- The agent can execute code, read/write files, and run shell commands
"""
    console.print(Markdown(help_text))


def print_tools():
    """Print available tools."""
    from tools import TOOL_REGISTRY
    
    table = Table(title="Available Tools", box=box.ROUNDED, border_style="magenta")
    table.add_column("Tool", style="bold white")
    table.add_column("Description", style="dim")
    table.add_column("Parameters", style="cyan")
    
    for name, info in TOOL_REGISTRY.items():
        table.add_row(name, info["description"], ", ".join(info["params"]))
    
    console.print(table)


def handle_command(command: str) -> bool:
    """Handle a / command. Returns True if should continue, False to exit."""
    parts = command.strip().split(maxsplit=1)
    cmd = parts[0].lower()
    arg = parts[1] if len(parts) > 1 else ""
    
    if cmd in ("/exit", "/quit", "/q"):
        console.print("\n👋 Goodbye!", style="bold yellow")
        return False
    
    elif cmd == "/status":
        print_status()
    
    elif cmd == "/models":
        models = agent.get_available_models()
        if models:
            console.print("\n📦 Available Models:", style="bold cyan")
            for m in models:
                marker = " ← active" if m == agent.current_model else ""
                console.print(f"  • {m}{marker}", style="green" if marker else "white")
        else:
            console.print("❌ No models found. Is Ollama running?", style="bold red")
    
    elif cmd == "/model":
        if arg:
            agent.set_model(arg)
            console.print(f"✅ Switched to model: {arg}", style="bold green")
        else:
            console.print(f"Current model: {agent.current_model}", style="cyan")
    
    elif cmd == "/clear":
        agent.clear_history()
        console.print("🧹 Conversation cleared.", style="bold yellow")
    
    elif cmd == "/tools":
        print_tools()
    
    elif cmd == "/help":
        print_help()
    
    else:
        console.print(f"Unknown command: {cmd}. Type /help for available commands.", style="red")
    
    return True


def main():
    """Main CLI loop."""
    print_banner()
    
    # Check Ollama connection
    if not agent.check_ollama():
        console.print(
            Panel(
                "[bold red]⚠️  Ollama is not running![/bold red]\n\n"
                "Start it with: [bold cyan]ollama serve[/bold cyan]\n"
                "Or run: [bold cyan]./setup.sh[/bold cyan] to set everything up",
                title="Connection Error",
                border_style="red",
            )
        )
        console.print("\nStarting anyway — you can connect Ollama later.\n", style="dim")
    else:
        models = agent.get_available_models()
        console.print(f"✅ Ollama connected • {len(models)} models available", style="bold green")
    
    console.print("Type your message or /help for commands.\n", style="dim")
    
    while True:
        try:
            # Get user input
            user_input = console.input("[bold cyan]You ›[/bold cyan] ").strip()
            
            if not user_input:
                continue
            
            # Handle commands
            if user_input.startswith("/"):
                if not handle_command(user_input):
                    break
                continue
            
            # Send to agent with streaming
            console.print()
            response_text = ""
            current_section = ""
            
            for event in agent.chat_stream(user_input):
                if event["type"] == "model_selected":
                    model_short = event["content"].split(":")[0].split("/")[-1]
                    console.print(f"  🧠 [{model_short}]", style="dim magenta")
                    console.print(f"[bold green]{AGENT_NAME} ›[/bold green] ", end="")
                    
                elif event["type"] == "token":
                    # Print tokens as they stream in
                    print(event["content"], end="", flush=True)
                    response_text += event["content"]
                    
                elif event["type"] == "tool_start":
                    console.print(f"\n\n  {event['content']}", style="bold yellow")
                    
                elif event["type"] == "tool_result":
                    success = event.get("success", True)
                    style = "green" if success else "red"
                    console.print(Panel(
                        event["content"],
                        title="Tool Result",
                        border_style=style,
                        padding=(0, 1),
                    ))
                    console.print(f"[bold green]{AGENT_NAME} ›[/bold green] ", end="")
                    
                elif event["type"] == "error":
                    console.print(f"\n❌ {event['content']}", style="bold red")
                    
                elif event["type"] == "done":
                    print()  # Final newline
            
            console.print()  # Spacing between turns
            
        except KeyboardInterrupt:
            console.print("\n\n👋 Interrupted. Type /exit to quit.", style="yellow")
        except EOFError:
            console.print("\n👋 Goodbye!", style="bold yellow")
            break


if __name__ == "__main__":
    main()
