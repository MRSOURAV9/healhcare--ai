document.addEventListener("DOMContentLoaded", () => {
    // --- GLOBAL INTERFACE THEME ENGINE ---
    const themeToggleBtn = document.getElementById('theme-toggle');
    const systemThemeContextState = localStorage.getItem('theme-layout');

    if (systemThemeContextState === 'light') {
        document.body.classList.add('light-theme');
        if (themeToggleBtn) themeToggleBtn.textContent = '🌙';
    } else {
        document.body.classList.remove('light-theme');
        if (themeToggleBtn) themeToggleBtn.textContent = '☀️';
    }

    if (themeToggleBtn) {
        themeToggleBtn.addEventListener('click', () => {
            document.body.classList.toggle('light-theme');
            if (document.body.classList.contains('light-theme')) {
                localStorage.setItem('theme-layout', 'light');
                themeToggleBtn.textContent = '🌙';
            } else {
                localStorage.setItem('theme-layout', 'dark');
                themeToggleBtn.textContent = '☀️';
            }
        });
    }

    // --- WORKSPACE CORE COMPONENT CONNECTORS ---
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const uploadDefault = document.getElementById('upload-default');
    const uploadStatusContainer = document.getElementById('upload-status-container');
    const loadingSpinner = document.getElementById('loading-spinner');
    const clinicalOutput = document.getElementById('clinical-output');
    const downloadBtn = document.getElementById('download-btn');
    const placeholderText = document.getElementById('placeholder-text');
    const errorDisplay = document.getElementById('error-display');

    const chatForm = document.getElementById('chat-form');
    const chatInput = document.getElementById('chat-input');
    const chatWindow = document.getElementById('chat-window');
    const clearChatBtn = document.getElementById('clear-chat-btn');

    const previewModal = document.getElementById('preview-modal');
    const closeModal = document.getElementById('close-modal');
    const modalBodyContent = document.getElementById('modal-body-content');
    const modalFilename = document.getElementById('modal-filename');

    // --- AUTOMATED ERROR CLEANING UTILITY ---
    function cleanErrorMessage(rawError) {
        if (!rawError) return "An unexpected error occurred.";
        
        // Catch resource exhaustion/rate limit errors cleanly
        if (rawError.includes("429") || rawError.includes("RESOURCE_EXHAUSTED")) {
            return "RESOURCE_EXHAUSTED: You exceeded your current Gemini API free tier quota. Please try again later or check your billing plan.";
        }
        
        // If it's a giant raw backend string dump, isolate the first short clean line before the curly brackets
        if (rawError.includes("{")) {
            let cleanText = rawError.split("{")[0].trim();
            if (cleanText.endsWith(".")) {
                cleanText = cleanText.slice(0, -1);
            }
            return cleanText || "Internal server exception raised during processing.";
        }
        
        return rawError;
    }

    // --- DRAG & DROP EVENT HOOKS ---
    if (dropZone && fileInput) {
        dropZone.addEventListener('click', (e) => {
            if (e.target.closest('.preview-card')) return;
            fileInput.click();
        });
        dropZone.addEventListener('dragover', (e) => { e.preventDefault(); dropZone.classList.add('drag-active'); });
        dropZone.addEventListener('dragleave', () => { dropZone.classList.remove('drag-active'); });
        dropZone.addEventListener('drop', (e) => {
            e.preventDefault();
            dropZone.classList.remove('drag-active');
            if(e.dataTransfer.files.length > 0) handleFiles(e.dataTransfer.files);
        });
        fileInput.addEventListener('change', (e) => {
            if(e.target.files.length > 0) handleFiles(e.target.files);
        });
    }

    // --- SIMPLE LAYOUT INLINE ERROR DISPLAY ---
    function displayInlineError(code, simpleMessage) {
        if (!errorDisplay) return;
        
        // Clear out raw code logs to display only clean code and short reason
        let friendlyMessage = cleanErrorMessage(simpleMessage);
        
        errorDisplay.innerHTML = `⚠️ <strong>Error Code: ${code}</strong><br>${friendlyMessage}`;
        
        errorDisplay.classList.remove('hidden');
        if (placeholderText) placeholderText.classList.add('hidden');
        if (clinicalOutput) clinicalOutput.classList.add('hidden');
        if (downloadBtn) downloadBtn.classList.add('hidden');
    }

    let localFileObjectUrls = [];

    // --- MULTI-FILE PAYLOAD TRANSMISSION ENGINE ---
    async function handleFiles(files) {
        if (!uploadStatusContainer || !loadingSpinner) return;
        const formData = new FormData();
        if (errorDisplay) { errorDisplay.classList.add('hidden'); errorDisplay.innerHTML = ''; }

        localFileObjectUrls.forEach(url => URL.revokeObjectURL(url));
        localFileObjectUrls = [];
        if (uploadDefault) uploadDefault.classList.add('hidden');
        uploadStatusContainer.classList.remove('hidden');
        
        uploadStatusContainer.innerHTML = `
            <div class="spinner" style="width:24px; height:24px; margin-bottom:8px;"></div>
            <p style="color: var(--accent-blue); font-weight:600; font-size:0.88rem;">Reading your file lines carefully...</p>
            <div class="preview-grid" id="loading-cards-view"></div>
        `;
        const loadingCardsView = document.getElementById('loading-cards-view');

        for (const file of files) {
            formData.append('files[]', file);
            const isImage = file.type.startsWith('image/');
            let thumbnailHtml = isImage ? `<img src="${URL.createObjectURL(file)}" alt="Thumb">` : `<span style="font-size:1.2rem;">📕</span>`;
            if (isImage) localFileObjectUrls.push(URL.createObjectURL(file));
            if (loadingCardsView) {
                loadingCardsView.innerHTML += `
                    <div class="preview-card" style="opacity: 0.4; pointer-events:none;">
                        <div class="preview-thumb-box">${thumbnailHtml}</div>
                        <span class="preview-meta-title">⏳ ${file.name}</span>
                    </div>
                `;
            }
        }

        loadingSpinner.classList.remove('hidden');
        if (clinicalOutput) clinicalOutput.classList.add('hidden');
        if (downloadBtn) downloadBtn.className = "liquid-btn btn-download hidden";
        if (placeholderText) placeholderText.classList.add('hidden');

        try {
            const response = await fetch('/process', { method: 'POST', body: formData });
            if (!response.ok) {
                loadingSpinner.classList.add('hidden'); 
                resetUploadContainer();
                let serverErr = "The server encountered a system error.";
                try { const errData = await response.json(); serverErr = errData.error || serverErr; } catch(e){}
                displayInlineError(response.status, serverErr);
                return;
            }
            const data = await response.json();
            loadingSpinner.classList.add('hidden');

            if (data.success) {
                if (clinicalOutput) { clinicalOutput.innerHTML = data.html_content; clinicalOutput.classList.remove('hidden'); }
                if (downloadBtn) { downloadBtn.href = `/download/${data.report_id}`; downloadBtn.classList.remove('hidden'); }
                appendMessage('bot', "✨ <strong>Success:</strong> I have compiled a summary of your medical files. You can read it in the File Summaries pane, or ask me specific questions below.");

                let finalizedHtml = `<h3 style="font-size:0.85rem; margin-bottom:4px; font-weight:700;">📂 Active Files Workspace</h3><div class="preview-grid">`;
                for (let i = 0; i < files.length; i++) {
                    const file = files[i];
                    let innerThumb = file.type.startsWith('image/') ? `<img src="${localFileObjectUrls[i]}" alt="Source">` : `<span style="font-size:1.2rem;">🔬</span>`;
                    finalizedHtml += `<div class="preview-card" data-url="${localFileObjectUrls[i] || 'SYSTEM_PDF'}" data-name="${file.name}" data-type="${file.type}"><div class="preview-thumb-box">${innerThumb}</div><span class="preview-meta-title">${file.name}</span></div>`;
                }
                finalizedHtml += `</div><p style="font-size: 0.72rem; color: var(--accent-blue); margin-top:10px; font-weight:700;">👉 Drop new medical files to replace this preview</p>`;
                uploadStatusContainer.innerHTML = finalizedHtml;
            } else {
                resetUploadContainer(); 
                displayInlineError("500", data.error);
            }
        } catch (error) {
            loadingSpinner.classList.add('hidden'); 
            resetUploadContainer(); 
            displayInlineError("NET_LOST", "Pipeline disrupted.");
        }
    }

    function resetUploadContainer() {
        if (placeholderText) placeholderText.classList.remove('hidden');
        if (uploadDefault) uploadDefault.classList.remove('hidden');
        if (uploadStatusContainer) { uploadStatusContainer.classList.add('hidden'); uploadStatusContainer.innerHTML = ''; }
        if (fileInput) fileInput.value = ''; 
    }

    // --- PREVIEW EXPANSION INTERACTIVE LIGHTBOX ---
    if (uploadStatusContainer) {
        uploadStatusContainer.addEventListener('click', (e) => {
            const targetCard = e.target.closest('.preview-card');
            if (!targetCard || !modalBodyContent || !modalFilename || !previewModal) return;

            const fileUrl = targetCard.getAttribute('data-url');
            const fileName = targetCard.getAttribute('data-name');
            const fileType = targetCard.getAttribute('data-type');

            modalBodyContent.innerHTML = ''; 
            modalFilename.textContent = fileName;

            if (fileType.startsWith('image/')) {
                modalBodyContent.innerHTML = `<img src="${fileUrl}" alt="Expanded Target View">`;
            } else {
                modalBodyContent.innerHTML = `
                    <div style="padding:2.5rem; text-align:center; background: var(--bg-main); border-radius:12px; border:1px dashed var(--border-color);">
                        <span style="font-size: 2rem; display:block; margin-bottom:6px;">📕</span>
                        <h4 style="color:var(--accent-blue); font-weight:700;">Medical PDF File Connected</h4>
                        <p style="color:var(--text-muted); font-size:0.85rem; margin-top:5px;">This file's text contents are successfully saved into the active session memory.</p>
                    </div>
                `;
            }
            previewModal.classList.add('active');
        });
    }

    if (closeModal && previewModal) {
        const hideModal = () => previewModal.classList.remove('active');
        closeModal.addEventListener('click', hideModal);
        previewModal.addEventListener('click', (e) => { if (e.target === previewModal) hideModal(); });
    }

    // --- CONVERSATIONAL CHAT BOT FRAMEWORK ---
    if (chatForm) {
        chatForm.addEventListener('submit', async (e) => {
            e.preventDefault(); 
            if (!chatInput) return;
            const text = chatInput.value.trim(); 
            if(!text) return;

            appendMessage('user', text); 
            chatInput.value = '';

            try {
                const response = await fetch('/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ message: text })
                });

                if (!response.ok) {
                    let errReason = "The server encountered an error.";
                    try { const payload = await response.json(); errReason = payload.error || errReason; } catch(e){}
                    
                    let friendlyReason = cleanErrorMessage(errReason);
                    appendMessage('bot', `❌ <strong>Error Code: ${response.status}</strong><br>${friendlyReason}`);
                    return;
                }

                const data = await response.json();
                appendMessage('bot', data.reply || "⚠️ Operational matrix returned an unparseable response.");
            } catch(err) {
                appendMessage('bot', "⚠️ <strong>Network Connection Failed:</strong> Unable to communicate with your server. Please check your connection and try again.");
            }
        });
    }

    function appendMessage(sender, text) {
        if (!chatWindow) return;
        const msgDiv = document.createElement("div"); 
        msgDiv.classList.add("chat-bubble", sender); 
        msgDiv.innerHTML = text;
        chatWindow.appendChild(msgDiv); 
        chatWindow.scrollTop = chatWindow.scrollHeight;
    }

    if (clearChatBtn) {
        clearChatBtn.addEventListener('click', async () => {
            if (confirm("Are you sure you want to clear your current conversation history?")) {
                try {
                    const response = await fetch('/clear_chat', { method: 'POST' });
                    const data = await response.json();
                    if (data.success && chatWindow) {
                        chatWindow.innerHTML = `
                            <div class="chat-bubble bot">
                                Conversation history cleared. Hello! I am your personal health assistant. How can I help you understand your health records today?
                            </div>
                        `;
                    }
                } catch (err) { console.error("History clearing operation failure paths."); }
            }
        });
    }
});