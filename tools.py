"""
Mythos Agent — Tool Definitions
These are the tools the agent can use to interact with the real world.
Inspired by the agentic capabilities of Claude Mythos.
"""

import os
import subprocess
import tempfile
import json
import re
from pathlib import Path
from config import BLOCKED_COMMANDS, MAX_OUTPUT_LENGTH, AUTO_RUN


def _is_command_safe(command: str) -> bool:
    """Check if a shell command is safe to execute."""
    for blocked in BLOCKED_COMMANDS:
        if blocked in command:
            return False
    return True


def _truncate_output(output: str) -> str:
    """Truncate output if it exceeds the max length."""
    if len(output) > MAX_OUTPUT_LENGTH:
        return output[:MAX_OUTPUT_LENGTH] + f"\n\n... [Output truncated — {len(output)} chars total]"
    return output


def execute_code(language: str, code: str) -> dict:
    """
    Execute code in the specified language.
    Supports: python, javascript, bash/shell
    
    Returns: dict with 'success', 'output', 'error' keys
    """
    language = language.lower().strip()
    result = {"success": False, "output": "", "error": ""}
    
    try:
        if language in ("python", "python3", "py"):
            # Write to a temp file and execute
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(code)
                tmp_path = f.name
            try:
                proc = subprocess.run(
                    ["python3", tmp_path],
                    capture_output=True, text=True, timeout=30
                )
                result["output"] = _truncate_output(proc.stdout)
                result["error"] = proc.stderr
                result["success"] = proc.returncode == 0
            finally:
                os.unlink(tmp_path)
                
        elif language in ("javascript", "js", "node"):
            with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
                f.write(code)
                tmp_path = f.name
            try:
                proc = subprocess.run(
                    ["node", tmp_path],
                    capture_output=True, text=True, timeout=30
                )
                result["output"] = _truncate_output(proc.stdout)
                result["error"] = proc.stderr
                result["success"] = proc.returncode == 0
            finally:
                os.unlink(tmp_path)
                
        elif language in ("bash", "shell", "sh", "zsh"):
            if not _is_command_safe(code):
                result["error"] = "⛔ Command blocked for safety reasons."
                return result
            proc = subprocess.run(
                ["bash", "-c", code],
                capture_output=True, text=True, timeout=30
            )
            result["output"] = _truncate_output(proc.stdout)
            result["error"] = proc.stderr
            result["success"] = proc.returncode == 0
            
        else:
            result["error"] = f"Unsupported language: {language}. Use python, javascript, or bash."
            
    except subprocess.TimeoutExpired:
        result["error"] = "⏱️ Execution timed out (30 second limit)."
    except FileNotFoundError as e:
        result["error"] = f"Runtime not found: {e}. Make sure the language runtime is installed."
    except Exception as e:
        result["error"] = f"Execution error: {str(e)}"
    
    return result


def read_file(path: str) -> dict:
    """Read the contents of a file."""
    result = {"success": False, "output": "", "error": ""}
    try:
        path = os.path.expanduser(path)
        with open(path, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()
        result["output"] = _truncate_output(content)
        result["success"] = True
    except FileNotFoundError:
        result["error"] = f"File not found: {path}"
    except PermissionError:
        result["error"] = f"Permission denied: {path}"
    except Exception as e:
        result["error"] = f"Error reading file: {str(e)}"
    return result


def write_file(path: str, content: str) -> dict:
    """Write content to a file. Creates parent directories if needed."""
    result = {"success": False, "output": "", "error": ""}
    try:
        path = os.path.expanduser(path)
        os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        result["output"] = f"✅ Written {len(content)} chars to {path}"
        result["success"] = True
    except PermissionError:
        result["error"] = f"Permission denied: {path}"
    except Exception as e:
        result["error"] = f"Error writing file: {str(e)}"
    return result


def list_directory(path: str = ".") -> dict:
    """List contents of a directory with file sizes and types."""
    result = {"success": False, "output": "", "error": ""}
    try:
        path = os.path.expanduser(path)
        entries = []
        for item in sorted(Path(path).iterdir()):
            if item.name.startswith('.'):
                continue  # Skip hidden files by default
            if item.is_dir():
                count = sum(1 for _ in item.rglob('*') if _.is_file())
                entries.append(f"📁 {item.name}/ ({count} files)")
            else:
                size = item.stat().st_size
                if size < 1024:
                    size_str = f"{size}B"
                elif size < 1024 * 1024:
                    size_str = f"{size/1024:.1f}KB"
                else:
                    size_str = f"{size/(1024*1024):.1f}MB"
                entries.append(f"📄 {item.name} ({size_str})")
        
        result["output"] = f"Contents of {path}:\n" + "\n".join(entries) if entries else f"Empty directory: {path}"
        result["success"] = True
    except FileNotFoundError:
        result["error"] = f"Directory not found: {path}"
    except PermissionError:
        result["error"] = f"Permission denied: {path}"
    except Exception as e:
        result["error"] = f"Error listing directory: {str(e)}"
    return result


def search_files(pattern: str, directory: str = ".", file_glob: str = "*") -> dict:
    """Search for a pattern in files using grep."""
    result = {"success": False, "output": "", "error": ""}
    try:
        directory = os.path.expanduser(directory)
        proc = subprocess.run(
            ["grep", "-rnI", "--include", file_glob, pattern, directory],
            capture_output=True, text=True, timeout=15
        )
        output = proc.stdout.strip()
        if output:
            lines = output.split('\n')
            result["output"] = _truncate_output(
                f"Found {len(lines)} matches:\n" + "\n".join(lines)
            )
        else:
            result["output"] = f"No matches found for '{pattern}' in {directory}"
        result["success"] = True
    except subprocess.TimeoutExpired:
        result["error"] = "Search timed out."
    except Exception as e:
        result["error"] = f"Search error: {str(e)}"
    return result


def shell_command(command: str) -> dict:
    """Execute a shell command."""
    result = {"success": False, "output": "", "error": ""}
    
    if not _is_command_safe(command):
        result["error"] = "⛔ Command blocked for safety reasons."
        return result
    
    if not AUTO_RUN:
        # In non-auto mode, we still execute but log a warning
        pass
    
    try:
        proc = subprocess.run(
            command, shell=True,
            capture_output=True, text=True, timeout=30
        )
        result["output"] = _truncate_output(proc.stdout)
        result["error"] = proc.stderr if proc.returncode != 0 else ""
        result["success"] = proc.returncode == 0
    except subprocess.TimeoutExpired:
        result["error"] = "⏱️ Command timed out (30 second limit)."
    except Exception as e:
        result["error"] = f"Command error: {str(e)}"
    return result


def analyze_code(file_path: str) -> dict:
    """Analyze a code file for issues (basic static analysis)."""
    result = {"success": False, "output": "", "error": ""}
    
    read_result = read_file(file_path)
    if not read_result["success"]:
        return read_result
    
    content = read_result["output"]
    ext = os.path.splitext(file_path)[1].lower()
    issues = []
    lines = content.split('\n')
    
    for i, line in enumerate(lines, 1):
        # Common issues across languages
        if len(line) > 120:
            issues.append(f"  Line {i}: Line too long ({len(line)} chars)")
        if line.rstrip() != line and line.strip():
            issues.append(f"  Line {i}: Trailing whitespace")
    
    if ext == '.py':
        # Python-specific checks
        for i, line in enumerate(lines, 1):
            if 'import *' in line:
                issues.append(f"  Line {i}: Wildcard import (import *)")
            if line.strip().startswith('except:'):
                issues.append(f"  Line {i}: Bare except clause")
            if 'eval(' in line:
                issues.append(f"  Line {i}: Use of eval() — potential security risk")
            if 'exec(' in line:
                issues.append(f"  Line {i}: Use of exec() — potential security risk")
                
    elif ext in ('.js', '.ts'):
        # JavaScript/TypeScript checks
        for i, line in enumerate(lines, 1):
            if 'var ' in line:
                issues.append(f"  Line {i}: Use of 'var' — prefer 'let' or 'const'")
            if '==' in line and '===' not in line and '!==' not in line:
                issues.append(f"  Line {i}: Use of '==' — prefer '===' for strict equality")
    
    analysis = f"📊 Analysis of {file_path}\n"
    analysis += f"   Lines: {len(lines)}\n"
    analysis += f"   Size: {len(content)} chars\n"
    analysis += f"   Language: {ext or 'unknown'}\n\n"
    
    if issues:
        analysis += f"⚠️  {len(issues)} issues found:\n" + "\n".join(issues[:30])
        if len(issues) > 30:
            analysis += f"\n   ... and {len(issues) - 30} more"
    else:
        analysis += "✅ No issues found!"
    
    result["output"] = analysis
    result["success"] = True
    return result


# Tool registry — maps tool names to functions and descriptions
TOOL_REGISTRY = {
    "execute_code": {
        "function": execute_code,
        "description": "Execute code in python, javascript, or bash",
        "params": ["language", "code"],
    },
    "read_file": {
        "function": read_file,
        "description": "Read the contents of a file",
        "params": ["path"],
    },
    "write_file": {
        "function": write_file,
        "description": "Write content to a file",
        "params": ["path", "content"],
    },
    "list_directory": {
        "function": list_directory,
        "description": "List contents of a directory",
        "params": ["path"],
    },
    "search_files": {
        "function": search_files,
        "description": "Search for a pattern in files",
        "params": ["pattern", "directory", "file_glob"],
    },
    "shell_command": {
        "function": shell_command,
        "description": "Execute a shell command",
        "params": ["command"],
    },
    "analyze_code": {
        "function": analyze_code,
        "description": "Analyze a code file for issues",
        "params": ["file_path"],
    },
}
