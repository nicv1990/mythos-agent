#!/bin/bash
# ══════════════════════════════════════════════════════
# Mythos Agent — One-Click Setup Script
# Installs Ollama, pulls models, and sets up Python env
# ══════════════════════════════════════════════════════

set -e

CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BOLD='\033[1m'
NC='\033[0m' # No Color

echo ""
echo -e "${CYAN}${BOLD}"
echo "  ███╗   ███╗██╗   ██╗████████╗██╗  ██╗ ██████╗ ███████╗"
echo "  ████╗ ████║╚██╗ ██╔╝╚══██╔══╝██║  ██║██╔═══██╗██╔════╝"
echo "  ██╔████╔██║ ╚████╔╝    ██║   ███████║██║   ██║███████╗"
echo "  ██║╚██╔╝██║  ╚██╔╝     ██║   ██╔══██║██║   ██║╚════██║"
echo "  ██║ ╚═╝ ██║   ██║      ██║   ██║  ██║╚██████╔╝███████║"
echo "  ╚═╝     ╚═╝   ╚═╝      ╚═╝   ╚═╝  ╚═╝ ╚═════╝ ╚══════╝"
echo -e "${NC}"
echo -e "${BOLD}  Local AI Agent Setup — No API Keys Required${NC}"
echo ""

# ──────────────── Step 1: Check/Install Ollama ────────────────
echo -e "${YELLOW}[1/5]${NC} Checking for Ollama..."

if command -v ollama &> /dev/null; then
    echo -e "  ${GREEN}✅ Ollama is already installed${NC}"
else
    echo -e "  ${CYAN}📥 Installing Ollama...${NC}"
    
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        if command -v brew &> /dev/null; then
            brew install ollama
        else
            echo -e "  ${CYAN}Installing via curl...${NC}"
            curl -fsSL https://ollama.com/install.sh | sh
        fi
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        curl -fsSL https://ollama.com/install.sh | sh
    else
        echo -e "  ${RED}❌ Unsupported OS. Please install Ollama manually: https://ollama.com${NC}"
        exit 1
    fi
    
    echo -e "  ${GREEN}✅ Ollama installed${NC}"
fi

# ──────────────── Step 2: Start Ollama ────────────────
echo -e "${YELLOW}[2/5]${NC} Starting Ollama server..."

# Check if Ollama is already running
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo -e "  ${GREEN}✅ Ollama server is already running${NC}"
else
    echo -e "  ${CYAN}🚀 Starting Ollama in background...${NC}"
    ollama serve &> /dev/null &
    OLLAMA_PID=$!
    sleep 3
    
    if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
        echo -e "  ${GREEN}✅ Ollama server started (PID: $OLLAMA_PID)${NC}"
    else
        echo -e "  ${RED}⚠️  Could not start Ollama. Try running 'ollama serve' manually.${NC}"
    fi
fi

# ──────────────── Step 3: Pull Models ────────────────
echo -e "${YELLOW}[3/5]${NC} Pulling AI models (this may take a few minutes)..."

echo -e "  ${CYAN}📥 Pulling qwen2.5-coder:7b (coding model)...${NC}"
ollama pull qwen2.5-coder:7b

echo -e "  ${CYAN}📥 Pulling deepseek-r1:8b (reasoning model)...${NC}"
ollama pull deepseek-r1:8b

echo -e "  ${CYAN}📥 Pulling gemma4:26b (general/multimodal model — MoE, ~16GB)...${NC}"
ollama pull gemma4:26b

echo -e "  ${GREEN}✅ Models downloaded${NC}"

# ──────────────── Step 4: Python Virtual Environment ────────────────
echo -e "${YELLOW}[4/5]${NC} Setting up Python environment..."

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ ! -d "$SCRIPT_DIR/venv" ]; then
    echo -e "  ${CYAN}🐍 Creating virtual environment...${NC}"
    python3 -m venv "$SCRIPT_DIR/venv"
fi

echo -e "  ${CYAN}📦 Installing Python dependencies...${NC}"
source "$SCRIPT_DIR/venv/bin/activate"
pip install --quiet --upgrade pip
pip install --quiet -r "$SCRIPT_DIR/requirements.txt"

echo -e "  ${GREEN}✅ Python environment ready${NC}"

# ──────────────── Step 5: Verify ────────────────
echo -e "${YELLOW}[5/5]${NC} Verifying setup..."

# Check Ollama connection
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    MODELS=$(curl -s http://localhost:11434/api/tags | python3 -c "import sys,json; models=json.load(sys.stdin).get('models',[]); print(', '.join(m['name'] for m in models))" 2>/dev/null || echo "unknown")
    echo -e "  ${GREEN}✅ Ollama: Connected (models: $MODELS)${NC}"
else
    echo -e "  ${RED}⚠️  Ollama: Not responding${NC}"
fi

# Check Python deps
python3 -c "import flask, rich, requests" 2>/dev/null && \
    echo -e "  ${GREEN}✅ Python deps: All installed${NC}" || \
    echo -e "  ${RED}⚠️  Python deps: Some missing${NC}"

echo ""
echo -e "${GREEN}${BOLD}══════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}${BOLD}  ✅ Setup Complete!${NC}"
echo -e "${GREEN}${BOLD}══════════════════════════════════════════════════════${NC}"
echo ""
echo -e "  To use Mythos, activate the virtual environment first:"
echo ""
echo -e "  ${CYAN}source venv/bin/activate${NC}"
echo ""
echo -e "  Then choose how to run it:"
echo ""
echo -e "  ${BOLD}Terminal UI:${NC}   ${CYAN}python cli.py${NC}"
echo -e "  ${BOLD}Web Dashboard:${NC} ${CYAN}python server.py${NC}  (then open http://localhost:5000)"
echo ""
