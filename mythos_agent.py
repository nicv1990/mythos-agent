"""
Mythos Agent — Core Orchestrator
The brain of the operation. Implements a ReAct (Reasoning + Acting) loop
powered by local Ollama models. Routes tasks to the right model,
parses tool calls, and manages conversation state.

No API keys. No cloud. 100% local.
"""

import re
import json
import time
import requests
from typing import Optional, Generator
from config import (
    OLLAMA_BASE_URL, CODER_MODEL, REASONING_MODEL, GEMMA_MODEL, DEFAULT_MODEL,
    MODEL_PARAMS, SYSTEM_PROMPT, AGENT_NAME, AGENT_VERSION,
    REASONING_KEYWORDS, CODING_KEYWORDS, GENERAL_KEYWORDS, AUTO_RUN,
)
from tools import TOOL_REGISTRY


class MythosAgent:
    """
    Autonomous AI agent inspired by Claude Mythos.
    
    Features:
    - Multi-model routing (coding vs reasoning)
    - Tool calling with ReAct loop
    - Conversation memory
    - Streaming responses
    """
    
    def __init__(self):
        self.conversation_history = []
        self.current_model = DEFAULT_MODEL
        self.tool_history = []
        self.is_running = False
        
    # ──────────────────────────────────────────
    # Model Management
    # ──────────────────────────────────────────
    
    def select_model(self, user_message: str) -> str:
        """
        Intelligently route to the best model based on the user's message.
        Coding tasks → qwen2.5-coder
        Reasoning tasks → deepseek-r1
        General/multimodal/creative tasks → gemma4
        """
        message_lower = user_message.lower()
        
        coding_score = sum(1 for kw in CODING_KEYWORDS if kw in message_lower)
        reasoning_score = sum(1 for kw in REASONING_KEYWORDS if kw in message_lower)
        general_score = sum(1 for kw in GENERAL_KEYWORDS if kw in message_lower)
        
        scores = {
            CODER_MODEL: coding_score,
            REASONING_MODEL: reasoning_score,
            GEMMA_MODEL: general_score,
        }
        
        best_model = max(scores, key=scores.get)
        best_score = scores[best_model]
        
        if best_score > 0:
            selected = best_model
        else:
            selected = DEFAULT_MODEL

        available_models = self.get_available_models()
        if available_models and selected not in available_models:
            if DEFAULT_MODEL in available_models:
                selected = DEFAULT_MODEL
            else:
                selected = available_models[0]

        self.current_model = selected
            
        return self.current_model
    
    def set_model(self, model_name: str):
        """Manually set the active model."""
        self.current_model = model_name
        
    def check_ollama(self) -> bool:
        """Check if Ollama is running and accessible."""
        try:
            resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
            return resp.status_code == 200
        except requests.ConnectionError:
            return False
    
    def get_available_models(self) -> list:
        """Get list of models available in Ollama."""
        try:
            resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                return [m["name"] for m in data.get("models", [])]
            return []
        except Exception:
            return []
    
    # ──────────────────────────────────────────
    # Tool Parsing & Execution
    # ──────────────────────────────────────────
    
    def parse_tool_calls(self, response_text: str) -> list:
        """
        Parse tool calls from the agent's response.
        Format: [TOOL: tool_name]param: value[/TOOL]
        """
        tool_calls = []
        pattern = r'\[TOOL:\s*(\w+)\](.*?)\[/TOOL\]'
        matches = re.finditer(pattern, response_text, re.DOTALL)
        
        for match in matches:
            tool_name = match.group(1).strip()
            params_text = match.group(2).strip()
            
            # Parse parameters (key: value format)
            params = {}
            for line in params_text.split('\n'):
                line = line.strip()
                if ':' in line:
                    key, _, value = line.partition(':')
                    params[key.strip()] = value.strip()
            
            tool_calls.append({
                "tool": tool_name,
                "params": params,
                "raw": match.group(0),
            })
        
        return tool_calls
    
    def execute_tool(self, tool_name: str, params: dict) -> dict:
        """Execute a tool by name with the given parameters."""
        if tool_name not in TOOL_REGISTRY:
            return {
                "success": False,
                "output": "",
                "error": f"Unknown tool: {tool_name}. Available: {', '.join(TOOL_REGISTRY.keys())}"
            }
        
        tool_info = TOOL_REGISTRY[tool_name]
        tool_func = tool_info["function"]
        
        # Map params to function arguments
        try:
            # Filter to only expected params
            expected = tool_info["params"]
            filtered = {k: v for k, v in params.items() if k in expected}
            result = tool_func(**filtered)
        except Exception as e:
            result = {
                "success": False,
                "output": "",
                "error": f"Tool execution error: {str(e)}"
            }
        
        # Log tool usage
        self.tool_history.append({
            "tool": tool_name,
            "params": params,
            "result": result,
            "timestamp": time.time(),
        })
        
        return result
    
    # ──────────────────────────────────────────
    # Core Chat — Streaming
    # ──────────────────────────────────────────
    
    def _build_messages(self, user_message: str) -> list:
        """Build the messages array for the Ollama API."""
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        
        # Add conversation history (keep last 20 messages to fit context)
        for msg in self.conversation_history[-20:]:
            messages.append(msg)
        
        messages.append({"role": "user", "content": user_message})
        return messages
    
    def chat_stream(self, user_message: str) -> Generator[dict, None, None]:
        """
        Send a message and stream the response.
        
        Yields dicts with keys:
        - type: 'token' | 'model_selected' | 'tool_start' | 'tool_result' | 'done' | 'error'
        - content: the actual content
        """
        # Select the best model for this task
        selected_model = self.select_model(user_message)
        yield {"type": "model_selected", "content": selected_model}
        
        # Build messages
        messages = self._build_messages(user_message)
        
        # Store user message in history
        self.conversation_history.append({"role": "user", "content": user_message})
        
        # Make streaming request to Ollama
        full_response = ""
        try:
            resp = requests.post(
                f"{OLLAMA_BASE_URL}/api/chat",
                json={
                    "model": selected_model,
                    "messages": messages,
                    "stream": True,
                    "options": MODEL_PARAMS,
                },
                stream=True,
                timeout=120,
            )
            
            if resp.status_code != 200:
                yield {"type": "error", "content": f"Ollama error (HTTP {resp.status_code}): {resp.text}"}
                return
            
            for line in resp.iter_lines():
                if line:
                    try:
                        data = json.loads(line)
                        if "message" in data and "content" in data["message"]:
                            token = data["message"]["content"]
                            full_response += token
                            yield {"type": "token", "content": token}
                        
                        if data.get("done", False):
                            break
                    except json.JSONDecodeError:
                        continue
                        
        except requests.ConnectionError:
            yield {
                "type": "error",
                "content": "❌ Cannot connect to Ollama. Make sure it's running: `ollama serve`"
            }
            return
        except requests.Timeout:
            yield {"type": "error", "content": "⏱️ Request timed out."}
            return
        
        # Store assistant response in history
        self.conversation_history.append({"role": "assistant", "content": full_response})
        
        # Check for tool calls in the response
        tool_calls = self.parse_tool_calls(full_response)
        
        if tool_calls:
            for tc in tool_calls:
                yield {
                    "type": "tool_start",
                    "content": f"🔧 Using tool: {tc['tool']} with params: {json.dumps(tc['params'])}"
                }
                
                # Execute the tool
                result = self.execute_tool(tc["tool"], tc["params"])
                
                yield {
                    "type": "tool_result",
                    "content": result["output"] if result["success"] else f"❌ {result['error']}",
                    "success": result["success"],
                }
                
                # Feed the tool result back to the model for a follow-up
                tool_context = (
                    f"Tool '{tc['tool']}' returned:\n"
                    f"{'Success' if result['success'] else 'Error'}: "
                    f"{result['output'] if result['success'] else result['error']}"
                )
                self.conversation_history.append({"role": "user", "content": f"[Tool Result]\n{tool_context}"})
                
                # Get follow-up response from the model
                follow_up_messages = self._build_messages("")
                # Remove the empty user message we just added
                follow_up_messages = follow_up_messages[:-1]
                
                try:
                    resp2 = requests.post(
                        f"{OLLAMA_BASE_URL}/api/chat",
                        json={
                            "model": selected_model,
                            "messages": follow_up_messages,
                            "stream": True,
                            "options": MODEL_PARAMS,
                        },
                        stream=True,
                        timeout=120,
                    )
                    
                    follow_up = ""
                    for line in resp2.iter_lines():
                        if line:
                            try:
                                data = json.loads(line)
                                if "message" in data and "content" in data["message"]:
                                    token = data["message"]["content"]
                                    follow_up += token
                                    yield {"type": "token", "content": token}
                                if data.get("done", False):
                                    break
                            except json.JSONDecodeError:
                                continue
                    
                    if follow_up:
                        self.conversation_history.append({"role": "assistant", "content": follow_up})
                        
                except Exception:
                    pass
        
        yield {"type": "done", "content": ""}
    
    def chat(self, user_message: str) -> str:
        """
        Non-streaming chat — returns the complete response as a string.
        Useful for the web API.
        """
        full_response = ""
        tool_outputs = []
        model_used = ""
        
        for event in self.chat_stream(user_message):
            if event["type"] == "token":
                full_response += event["content"]
            elif event["type"] == "model_selected":
                model_used = event["content"]
            elif event["type"] == "tool_result":
                tool_outputs.append(event["content"])
            elif event["type"] == "error":
                return f"Error: {event['content']}"
        
        return full_response
    
    # ──────────────────────────────────────────
    # State Management
    # ──────────────────────────────────────────
    
    def clear_history(self):
        """Clear conversation history."""
        self.conversation_history = []
        self.tool_history = []
    
    def get_status(self) -> dict:
        """Get current agent status."""
        return {
            "name": AGENT_NAME,
            "version": AGENT_VERSION,
            "current_model": self.current_model,
            "ollama_connected": self.check_ollama(),
            "available_models": self.get_available_models(),
            "conversation_length": len(self.conversation_history),
            "tools_used": len(self.tool_history),
            "auto_run": AUTO_RUN,
        }
