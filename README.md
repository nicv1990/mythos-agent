# 🧠 Mythos — Local AI Agent

> A powerful autonomous AI agent inspired by Claude Mythos, running **100% locally** with **no API keys** and **zero cost**.

![Dark Theme Dashboard](https://img.shields.io/badge/UI-Dark_Theme-1a1a25?style=for-the-badge)
![No API Keys](https://img.shields.io/badge/API_Keys-None_Required-22c55e?style=for-the-badge)
![Free](https://img.shields.io/badge/Cost-Free-8b5cf6?style=for-the-badge)

## ✨ Features

| Feature | Description |
|:---|:---|
| 🧠 **Multi-Model Brain** | Auto-routes coding → `qwen2.5-coder`, reasoning → `deepseek-r1`, general/multimodal → `gemma4` |
| 🔧 **7 Built-in Tools** | Execute code, read/write files, shell commands, search, code analysis |
| 🔄 **ReAct Loop** | Reasons → Acts → Observes → Iterates (autonomous agent pattern) |
| ⚡ **Streaming** | Real-time token-by-token output in both CLI and web |
| 📎 **File Upload** | Drag & drop or click to upload files for analysis |
| 🛡️ **Safety Guards** | Blocked dangerous commands, confirmation prompts |
| 💎 **Premium Web UI** | Dark glassmorphism theme with animations and tool visualizer |
| 💰 **100% Free** | No API keys, everything runs locally via Ollama |

## 🚀 Quick Start

### 1. Run the setup script
```bash
chmod +x setup.sh
./setup.sh
```

This installs [Ollama](https://ollama.com), downloads the AI models (~25GB total), and sets up the Python environment.

### 2. Activate the environment
```bash
source venv/bin/activate
```

### 3. Choose your interface

**Terminal UI:**
```bash
python cli.py
```

**Web Dashboard:**
```bash
python server.py
# Open http://localhost:5000
```

## 🏗️ Architecture

```
You → [CLI / Web UI] → [Mythos Agent (ReAct Loop)]
                              ↓          ↓          ↓
                    [qwen2.5-coder]  [deepseek-r1]  [gemma4:26b]
                         coding       reasoning     general/vision
                              ↓
                    [Tools: Code Exec, Files, Shell, Search]
```

## 📁 Project Structure

```
├── setup.sh              # One-click installer
├── requirements.txt      # Python dependencies
├── config.py             # Model & safety configuration
├── tools.py              # 7 agent tools
├── mythos_agent.py       # Core agent brain (ReAct loop)
├── cli.py                # Rich terminal interface
├── server.py             # Flask web server
└── static/
    ├── index.html         # Web dashboard
    ├── styles.css         # Dark theme + glassmorphism
    └── app.js             # Frontend logic
```

## 🔧 Requirements

- **macOS** or **Linux**
- **Python 3.9+**
- **16GB+ RAM** recommended (for gemma4:26b MoE — uses ~16GB; smaller models need 8GB+)
- ~25GB disk space for all models

## 📝 CLI Commands

| Command | Description |
|---------|-------------|
| `/status` | Show agent status |
| `/models` | List available models |
| `/model <name>` | Switch model |
| `/tools` | List available tools |
| `/clear` | Clear chat history |
| `/help` | Show help |
| `/exit` | Exit |

## 🛡️ Safety

- Dangerous commands (`rm -rf /`, fork bombs, etc.) are **blocked**
- Auto-run mode is **off by default** — the agent asks before executing
- All data stays **local** — nothing is sent to the cloud

## 📜 License

MIT License — use it however you want.

---

*Inspired by the capabilities of frontier AI models. Built with open-source tools.*
