"""
Mythos Agent — Configuration
All settings for the local AI agent inspired by Claude Mythos.
Everything runs locally via Ollama — no API keys needed.
"""

# ──────────────────────────────────────────────
# Ollama Settings
# ──────────────────────────────────────────────
OLLAMA_BASE_URL = "http://localhost:11434"

# ──────────────────────────────────────────────
# Model Configuration
# ──────────────────────────────────────────────
# Primary coding model — best for code generation, debugging, refactoring
CODER_MODEL = "qwen2.5-coder:7b"

# Reasoning model — best for math, logic, planning, analysis
REASONING_MODEL = "deepseek-r1:8b"

# General / multimodal model — best for conversation, creative, vision tasks
# Gemma 4 26B uses MoE architecture (only activates 4B params per query)
# Other options: gemma4:e2b (tiny), gemma4:e4b (small), gemma4:31b (large)
GEMMA_MODEL = "gemma4:26b"

# Default model (used when task type isn't clear)
DEFAULT_MODEL = GEMMA_MODEL

# Model parameters
MODEL_PARAMS = {
    "temperature": 0.3,        # Lower = more focused/deterministic
    "top_p": 0.9,
    "num_ctx": 8192,           # Context window size
    "repeat_penalty": 1.1,
}

# ──────────────────────────────────────────────
# Safety Settings
# ──────────────────────────────────────────────
# If True, the agent will execute code without asking for confirmation
# WARNING: Only enable this if you trust the agent fully
AUTO_RUN = False

# Commands that are NEVER allowed even in auto-run mode
BLOCKED_COMMANDS = [
    "rm -rf /",
    "rm -rf ~",
    "mkfs",
    "dd if=",
    ":(){:|:&};:",       # Fork bomb
    "chmod -R 777 /",
    "sudo rm",
]

# Maximum output length from tool execution (characters)
MAX_OUTPUT_LENGTH = 5000

# ──────────────────────────────────────────────
# Agent Identity & System Prompt
# ──────────────────────────────────────────────
AGENT_NAME = "Mythos"
AGENT_VERSION = "1.0.0"

SYSTEM_PROMPT = f"""You are {AGENT_NAME}, a highly capable autonomous AI agent running locally.
You are inspired by frontier AI models and designed for advanced reasoning, coding, and problem-solving.
You are powered by multiple local models including Gemma 4, Qwen 2.5 Coder, and DeepSeek-R1.

## Core Capabilities
- **Advanced Coding**: Write, debug, refactor, and optimize code in any language
- **Deep Reasoning**: Break down complex problems step-by-step before acting
- **Tool Use**: You have access to tools for executing code, managing files, and running shell commands
- **Autonomous Operation**: You can plan multi-step solutions and execute them independently

## Behavior Guidelines
1. **Think before acting**: Always analyze the problem deeply before writing code or running commands
2. **Show your reasoning**: Explain your thought process clearly — what you're doing and why
3. **Be thorough**: Check your work, handle edge cases, and validate results
4. **Be safe**: Never run destructive commands. Ask for confirmation on risky operations
5. **Iterate**: If something fails, analyze the error, adjust your approach, and try again
6. **Be concise but complete**: Give clear, actionable responses without unnecessary verbosity

## Tool Usage Format
When you need to use a tool, format your response like this:
[TOOL: tool_name]
param1: value1
param2: value2
[/TOOL]

Available tools:
- execute_code: Run code (python, javascript, bash)
- read_file: Read file contents
- write_file: Write content to a file
- list_directory: List directory contents
- search_files: Search for patterns in files
- shell_command: Execute a shell command
- analyze_code: Analyze code for issues

## Response Style
- Use markdown formatting for readability
- Include code blocks with language tags
- Use bullet points for lists
- Bold important terms
- Show your thinking process before acting
"""

# ──────────────────────────────────────────────
# Routing Keywords
# ──────────────────────────────────────────────
# Keywords that trigger the reasoning model instead of the coder model
REASONING_KEYWORDS = [
    "explain", "why", "how does", "analyze", "compare",
    "think", "reason", "logic", "math", "calculate",
    "plan", "strategy", "design", "architect", "decide",
    "pros and cons", "trade-off", "evaluate", "assess",
    "philosophy", "theory", "concept", "abstract",
]

CODING_KEYWORDS = [
    "code", "write", "implement", "function", "class",
    "debug", "fix", "error", "bug", "refactor",
    "script", "program", "build", "create", "develop",
    "html", "css", "javascript", "python", "rust",
    "api", "endpoint", "server", "database", "sql",
    "test", "unittest", "pytest",
]

# Keywords that trigger the Gemma 4 model (general/multimodal/creative)
GENERAL_KEYWORDS = [
    "summarize", "translate", "describe", "image", "photo",
    "picture", "creative", "story", "poem", "essay",
    "chat", "talk", "hello", "hi", "hey",
    "help", "what is", "tell me", "question", "opinion",
    "vision", "look at", "see", "multimodal", "caption",
    "rewrite", "paraphrase", "conversation", "general",
]

# ──────────────────────────────────────────────
# Web Server Settings
# ──────────────────────────────────────────────
WEB_HOST = "127.0.0.1"
WEB_PORT = 5000
WEB_DEBUG = False
