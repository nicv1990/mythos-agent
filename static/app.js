/* ═══════════════════════════════════════════════════════
   Mythos Agent — Frontend Logic
   Handles chat, streaming, model switching, and UI state
   ═══════════════════════════════════════════════════════ */

const API_BASE = '';
let isStreaming = false;
let currentModel = '—';
let pendingFiles = [];  // Files uploaded and waiting to be sent with next message

// ──────────────── Initialization ────────────────
document.addEventListener('DOMContentLoaded', () => {
    fetchStatus();
    fetchModels();
    fetchTools();
    
    // Auto-refresh status every 10s
    setInterval(fetchStatus, 10000);
    
    // Focus input
    document.getElementById('userInput').focus();

    // Prevent default drag behavior on the whole window
    window.addEventListener('dragover', (e) => e.preventDefault());
    window.addEventListener('drop', (e) => e.preventDefault());
});

// ──────────────── API Calls ────────────────

async function fetchStatus() {
    try {
        const resp = await fetch(`${API_BASE}/api/status`);
        const data = await resp.json();
        updateStatus(data);
    } catch (e) {
        updateStatusError();
    }
}

async function fetchModels() {
    try {
        const resp = await fetch(`${API_BASE}/api/models`);
        const data = await resp.json();
        renderModels(data.models || []);
    } catch (e) {
        document.getElementById('modelList').innerHTML = 
            '<div class="model-item loading">Failed to load</div>';
    }
}

async function fetchTools() {
    try {
        const resp = await fetch(`${API_BASE}/api/tools`);
        const data = await resp.json();
        renderTools(data.tools || []);
    } catch (e) {
        document.getElementById('toolList').innerHTML = 
            '<div class="tool-item loading">Failed to load</div>';
    }
}

async function switchModel(model) {
    try {
        await fetch(`${API_BASE}/api/model`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ model }),
        });
        currentModel = model;
        updateModelBadge(model);
        fetchModels();
    } catch (e) {
        console.error('Failed to switch model:', e);
    }
}

async function clearChat() {
    try {
        await fetch(`${API_BASE}/api/clear`, { method: 'POST' });
        const container = document.getElementById('messagesContainer');
        container.innerHTML = '';
        // Re-add welcome message
        container.innerHTML = getWelcomeHTML();
        fetchStatus();
    } catch (e) {
        console.error('Failed to clear:', e);
    }
}

// ──────────────── Chat ────────────────

async function sendMessage() {
    const input = document.getElementById('userInput');
    const message = input.value.trim();
    
    if (!message || isStreaming) return;
    
    // Hide welcome message
    const welcome = document.getElementById('welcomeMessage');
    if (welcome) welcome.remove();
    
    // Build message — prepend file context if files are attached
    let fullMessage = message;
    if (pendingFiles.length > 0) {
        const fileList = pendingFiles.map(f => `- ${f.filename} (${formatFileSize(f.size)}) at path: ${f.path}`).join('\n');
        fullMessage = `I've uploaded the following file(s) for you to analyze:\n${fileList}\n\nUser request: ${message || 'Please analyze these files.'}`;
        // Show attachment info in user bubble
        const attachLabel = pendingFiles.map(f => `📎 ${f.filename}`).join(', ');
        addMessage('user', message ? `${message}\n\n${attachLabel}` : attachLabel);
        pendingFiles = [];
        renderFileAttachments();
    } else {
        if (!message) return;
        addMessage('user', message);
    }
    input.value = '';
    autoResize(input);
    
    // Show thinking indicator
    const thinkingId = showThinking();
    
    isStreaming = true;
    updateSendButton(true);
    
    try {
        const resp = await fetch(`${API_BASE}/api/chat/stream`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: fullMessage }),
        });
        
        // Remove thinking indicator
        removeThinking(thinkingId);
        
        // Create assistant message container
        const msgEl = addMessage('assistant', '', true);
        const contentEl = msgEl.querySelector('.message-text');
        
        const reader = resp.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        let fullResponse = '';
        
        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            
            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split('\n');
            buffer = lines.pop() || '';
            
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const event = JSON.parse(line.slice(6));
                        handleStreamEvent(event, contentEl, msgEl);
                        if (event.type === 'token') {
                            fullResponse += event.content;
                        }
                    } catch (e) {
                        // Skip invalid JSON
                    }
                }
            }
        }
        
        // Render final markdown
        if (fullResponse) {
            contentEl.innerHTML = renderMarkdown(fullResponse);
        }
        
    } catch (e) {
        removeThinking(thinkingId);
        addMessage('assistant', '❌ Failed to connect. Make sure Ollama and the server are running.');
    }
    
    isStreaming = false;
    updateSendButton(false);
    fetchStatus();
}

function handleStreamEvent(event, contentEl, msgEl) {
    switch (event.type) {
        case 'model_selected':
            currentModel = event.content;
            updateModelBadge(event.content);
            break;
            
        case 'token':
            contentEl.textContent += event.content;
            scrollToBottom();
            break;
            
        case 'tool_start':
            const toolCard = document.createElement('div');
            toolCard.className = 'tool-card';
            toolCard.innerHTML = `
                <div class="tool-card-header">⚙️ ${escapeHtml(event.content)}</div>
            `;
            msgEl.querySelector('.message-content').appendChild(toolCard);
            scrollToBottom();
            break;
            
        case 'tool_result':
            const resultCard = document.createElement('div');
            resultCard.className = `tool-card ${event.success ? 'success' : 'error'}`;
            resultCard.innerHTML = `
                <div class="tool-card-header">${event.success ? '✅' : '❌'} Result</div>
                <div class="tool-card-content">${escapeHtml(event.content)}</div>
            `;
            msgEl.querySelector('.message-content').appendChild(resultCard);
            scrollToBottom();
            break;
            
        case 'error':
            contentEl.textContent += `\n❌ ${event.content}`;
            break;
    }
}

function sendQuickPrompt(prompt) {
    document.getElementById('userInput').value = prompt;
    sendMessage();
}

// ──────────────── UI Rendering ────────────────

function addMessage(role, content, streaming = false) {
    const container = document.getElementById('messagesContainer');
    const msgEl = document.createElement('div');
    msgEl.className = `message ${role}`;
    
    const avatar = role === 'user' ? '👤' : '🧠';
    
    msgEl.innerHTML = `
        <div class="message-avatar">${avatar}</div>
        <div class="message-content">
            <div class="message-text">${streaming ? '' : renderMarkdown(content)}</div>
        </div>
    `;
    
    container.appendChild(msgEl);
    scrollToBottom();
    return msgEl;
}

function showThinking() {
    const container = document.getElementById('messagesContainer');
    const id = 'thinking-' + Date.now();
    const el = document.createElement('div');
    el.id = id;
    el.className = 'message assistant';
    el.innerHTML = `
        <div class="message-avatar">🧠</div>
        <div class="thinking">
            <div class="thinking-dots">
                <span></span><span></span><span></span>
            </div>
            Thinking...
        </div>
    `;
    container.appendChild(el);
    scrollToBottom();
    return id;
}

function removeThinking(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}

function updateStatus(data) {
    const dot = document.querySelector('#statusDot .dot');
    const text = document.getElementById('statusText');
    
    if (data.ollama_connected) {
        dot.className = 'dot connected';
        text.textContent = 'Connected';
    } else {
        dot.className = 'dot error';
        text.textContent = 'Disconnected';
    }
    
    document.getElementById('currentModel').textContent = 
        data.current_model?.split(':')[0] || '—';
    document.getElementById('msgCount').textContent = data.conversation_length || 0;
    document.getElementById('toolCount').textContent = data.tools_used || 0;
    
    updateModelBadge(data.current_model);
}

function updateStatusError() {
    const dot = document.querySelector('#statusDot .dot');
    const text = document.getElementById('statusText');
    dot.className = 'dot error';
    text.textContent = 'Server offline';
}

function updateModelBadge(model) {
    const badge = document.getElementById('badgeModel');
    badge.textContent = model ? model.split(':')[0] : '—';
}

function renderModels(models) {
    const list = document.getElementById('modelList');
    if (!models.length) {
        list.innerHTML = '<div class="model-item loading">No models found</div>';
        return;
    }
    
    list.innerHTML = models.map(m => `
        <div class="model-item ${m === currentModel ? 'active' : ''}" 
             onclick="switchModel('${m}')">
            <span class="model-dot"></span>
            ${m}
        </div>
    `).join('');
}

function renderTools(tools) {
    const list = document.getElementById('toolList');
    if (!tools.length) {
        list.innerHTML = '<div class="tool-item loading">No tools found</div>';
        return;
    }
    
    list.innerHTML = tools.map(t => `
        <div class="tool-item" title="${escapeHtml(t.description)}">
            🔧 ${t.name}
        </div>
    `).join('');
}

function updateSendButton(disabled) {
    document.getElementById('sendBtn').disabled = disabled;
}

// ──────────────── Utilities ────────────────

function scrollToBottom() {
    const container = document.getElementById('messagesContainer');
    container.scrollTop = container.scrollHeight;
}

function autoResize(el) {
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 150) + 'px';
}

function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
}

function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    sidebar.classList.toggle('visible');
    sidebar.classList.toggle('hidden');
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function renderMarkdown(text) {
    if (!text) return '';
    
    // Basic markdown rendering
    let html = escapeHtml(text);
    
    // Code blocks
    html = html.replace(/```(\w*)\n([\s\S]*?)```/g, (_, lang, code) => {
        return `<pre><code>${code.trim()}</code></pre>`;
    });
    
    // Inline code
    html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
    
    // Bold
    html = html.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    
    // Italic
    html = html.replace(/\*([^*]+)\*/g, '<em>$1</em>');
    
    // Line breaks
    html = html.replace(/\n/g, '<br>');
    
    return html;
}

function getWelcomeHTML() {
    return `
        <div class="welcome-message" id="welcomeMessage">
            <div class="welcome-icon">🧠</div>
            <h2>Welcome to Mythos</h2>
            <p>Your local AI agent powered by open-source models. Ask me anything — I can write code, analyze files, execute commands, and reason through complex problems.</p>
            <div class="quick-prompts">
                <button class="prompt-chip" onclick="sendQuickPrompt('Write a Python script that monitors CPU and memory usage')">📊 Monitor System</button>
                <button class="prompt-chip" onclick="sendQuickPrompt('Explain how neural networks learn step by step')">🧠 Explain AI</button>
                <button class="prompt-chip" onclick="sendQuickPrompt('Create a simple REST API in Python with Flask')">🔧 Build an API</button>
                <button class="prompt-chip" onclick="sendQuickPrompt('Analyze the files in my current directory')">📁 Analyze Files</button>
            </div>
        </div>
    `;
}

// ──────────────── File Upload ────────────────

function handleFileSelect(event) {
    const files = Array.from(event.target.files);
    if (files.length) uploadFiles(files);
    event.target.value = '';  // Reset so same file can be re-selected
}

function handleDragOver(event) {
    event.preventDefault();
    event.stopPropagation();
    document.getElementById('dropOverlay').classList.add('visible');
}

function handleDragLeave(event) {
    event.preventDefault();
    event.stopPropagation();
    // Only hide if we actually left the container
    const rect = document.getElementById('messagesContainer').getBoundingClientRect();
    if (event.clientX <= rect.left || event.clientX >= rect.right ||
        event.clientY <= rect.top || event.clientY >= rect.bottom) {
        document.getElementById('dropOverlay').classList.remove('visible');
    }
}

function handleDrop(event) {
    event.preventDefault();
    event.stopPropagation();
    document.getElementById('dropOverlay').classList.remove('visible');
    
    const files = Array.from(event.dataTransfer.files);
    if (files.length) uploadFiles(files);
}

async function uploadFiles(files) {
    for (const file of files) {
        // Show uploading chip
        const tempId = 'upload-' + Date.now() + '-' + Math.random().toString(36).slice(2);
        pendingFiles.push({
            id: tempId,
            filename: file.name,
            size: file.size,
            path: '',
            uploading: true,
        });
        renderFileAttachments();

        try {
            const formData = new FormData();
            formData.append('file', file);

            const resp = await fetch(`${API_BASE}/api/upload`, {
                method: 'POST',
                body: formData,
            });

            const data = await resp.json();

            if (data.success) {
                // Update the pending file with real data
                const idx = pendingFiles.findIndex(f => f.id === tempId);
                if (idx !== -1) {
                    pendingFiles[idx] = {
                        id: tempId,
                        filename: data.filename,
                        size: data.size,
                        path: data.path,
                        uploading: false,
                    };
                }
            } else {
                // Remove failed upload
                pendingFiles = pendingFiles.filter(f => f.id !== tempId);
                console.error('Upload failed:', data.error);
            }
        } catch (e) {
            pendingFiles = pendingFiles.filter(f => f.id !== tempId);
            console.error('Upload error:', e);
        }

        renderFileAttachments();
    }

    // Focus input after upload
    document.getElementById('userInput').focus();
}

function removeFile(id) {
    pendingFiles = pendingFiles.filter(f => f.id !== id);
    renderFileAttachments();
}

function renderFileAttachments() {
    const container = document.getElementById('fileAttachments');
    if (!pendingFiles.length) {
        container.innerHTML = '';
        return;
    }

    container.innerHTML = pendingFiles.map(f => `
        <div class="file-chip ${f.uploading ? 'uploading' : ''}" id="chip-${f.id}">
            <span class="file-chip-icon">${getFileIcon(f.filename)}</span>
            <span class="file-chip-name">${escapeHtml(f.filename)}</span>
            <span class="file-chip-size">${formatFileSize(f.size)}</span>
            ${f.uploading ? '' : `<button class="file-chip-remove" onclick="removeFile('${f.id}')" title="Remove">×</button>`}
        </div>
    `).join('');
}

function getFileIcon(filename) {
    const ext = filename.split('.').pop().toLowerCase();
    const icons = {
        py: '🐍', js: '📜', ts: '📘', html: '🌐', css: '🎨',
        json: '📋', xml: '📄', md: '📝', txt: '📄', csv: '📊',
        jpg: '🖼️', jpeg: '🖼️', png: '🖼️', gif: '🖼️', svg: '🖼️',
        pdf: '📕', zip: '📦', tar: '📦', gz: '📦',
        sh: '⚙️', bash: '⚙️', zsh: '⚙️',
        c: '⚡', cpp: '⚡', h: '⚡', rs: '🦀', go: '🐹',
        java: '☕', rb: '💎', php: '🐘', swift: '🍎',
        plist: '⚙️', yaml: '📋', yml: '📋', toml: '📋',
    };
    return icons[ext] || '📎';
}

function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + 'B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + 'KB';
    return (bytes / (1024 * 1024)).toFixed(1) + 'MB';
}
