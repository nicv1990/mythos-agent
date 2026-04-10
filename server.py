"""
Mythos Agent — Flask Web Server
Serves the web dashboard and proxies requests to the agent.
"""

import json
import os
import time
from flask import Flask, request, jsonify, Response, send_from_directory, stream_with_context
from flask_cors import CORS
from werkzeug.utils import secure_filename

from mythos_agent import MythosAgent
from config import WEB_HOST, WEB_PORT, WEB_DEBUG, AGENT_NAME, AGENT_VERSION

app = Flask(__name__, static_folder='static', static_url_path='/static')
CORS(app)

# Upload config
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max

# Single agent instance for the web server
agent = MythosAgent()


@app.route('/')
def index():
    """Serve the main dashboard."""
    return send_from_directory('static', 'index.html')


@app.route('/api/status')
def status():
    """Get agent status."""
    return jsonify(agent.get_status())


@app.route('/api/chat', methods=['POST'])
def chat():
    """Non-streaming chat endpoint."""
    data = request.json
    message = data.get('message', '')
    
    if not message:
        return jsonify({"error": "No message provided"}), 400
    
    response = agent.chat(message)
    return jsonify({
        "response": response,
        "model": agent.current_model,
        "timestamp": time.time(),
    })


@app.route('/api/chat/stream', methods=['POST'])
def chat_stream():
    """Streaming chat endpoint using Server-Sent Events."""
    data = request.json
    message = data.get('message', '')
    
    if not message:
        return jsonify({"error": "No message provided"}), 400
    
    def generate():
        for event in agent.chat_stream(message):
            yield f"data: {json.dumps(event)}\n\n"
    
    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
        }
    )


@app.route('/api/models')
def models():
    """Get available models."""
    return jsonify({"models": agent.get_available_models()})


@app.route('/api/model', methods=['POST'])
def set_model():
    """Set the active model."""
    data = request.json
    model = data.get('model', '')
    if model:
        agent.set_model(model)
        return jsonify({"success": True, "model": model})
    return jsonify({"error": "No model specified"}), 400


@app.route('/api/clear', methods=['POST'])
def clear():
    """Clear conversation history."""
    agent.clear_history()
    return jsonify({"success": True})


@app.route('/api/tools')
def tools():
    """Get available tools."""
    from tools import TOOL_REGISTRY
    tool_list = []
    for name, info in TOOL_REGISTRY.items():
        tool_list.append({
            "name": name,
            "description": info["description"],
            "params": info["params"],
        })
    return jsonify({"tools": tool_list})


@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Upload a file for analysis."""
    if 'file' not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "Empty filename"}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(UPLOAD_FOLDER, filename)

    # Avoid overwriting — append number if exists
    base, ext = os.path.splitext(filename)
    counter = 1
    while os.path.exists(filepath):
        filepath = os.path.join(UPLOAD_FOLDER, f"{base}_{counter}{ext}")
        counter += 1

    file.save(filepath)

    return jsonify({
        "success": True,
        "filename": os.path.basename(filepath),
        "path": filepath,
        "size": os.path.getsize(filepath),
    })


@app.route('/api/uploads')
def list_uploads():
    """List uploaded files."""
    files = []
    if os.path.isdir(UPLOAD_FOLDER):
        for f in sorted(os.listdir(UPLOAD_FOLDER)):
            fp = os.path.join(UPLOAD_FOLDER, f)
            if os.path.isfile(fp):
                files.append({
                    "name": f,
                    "path": fp,
                    "size": os.path.getsize(fp),
                })
    return jsonify({"files": files})


if __name__ == '__main__':
    print(f"\n🚀 {AGENT_NAME} Web Dashboard")
    print(f"   Open http://{WEB_HOST}:{WEB_PORT} in your browser\n")
    app.run(host=WEB_HOST, port=WEB_PORT, debug=WEB_DEBUG)
