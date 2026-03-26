// State
let videoReg = document.getElementById("video-reg");
let videoAuth = document.getElementById("video-auth");
let currentStream = null;
let historyData = [];

// Navigation
function showView(viewId) {
    document.querySelectorAll('.view').forEach(v => {
        v.classList.add('hidden');
        v.classList.remove('active');
    });
    
    document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
    
    document.getElementById('view-' + viewId).classList.remove('hidden');
    document.getElementById('view-' + viewId).classList.add('active');
    
    if (viewId === 'home') document.querySelector('.nav-btn[onclick="showView(\'home\')"]')?.classList.add('active');
    if (viewId === 'history') document.querySelector('.nav-btn[onclick="showView(\'history\')"]')?.classList.add('active');

    // Reset Registration UI if shown
    if (viewId === 'register') {
        document.getElementById('reg-content').classList.remove('hidden');
        document.getElementById('reg-success-overlay').classList.add('hidden');
        document.getElementById('reg-status').classList.add('hidden');
        startCamera(videoReg);
    } else if (viewId === 'auth') {
        startCamera(videoAuth);
    } else {
        stopCamera();
    }
}

async function startCamera(videoElement) {
    stopCamera();
    try {
        currentStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
        videoElement.srcObject = currentStream;
    } catch (err) {
        alert("Camera/Microphone access denied or unavailable. Please enable permissions.");
    }
}

function stopCamera() {
    if (currentStream) {
        currentStream.getTracks().forEach(track => track.stop());
        currentStream = null;
    }
}

function getFrame(videoElement) {
    const canvas = document.createElement("canvas");
    canvas.width = videoElement.videoWidth;
    canvas.height = videoElement.videoHeight;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(videoElement, 0, 0, canvas.width, canvas.height);
    return canvas.toDataURL("image/jpeg");
}

// Custom WAV Encoder for Cross-Browser Python Librosa Support
function recordWav(stream, durationMs, onStop) {
    const audioCtx = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 16000 });
    const source = audioCtx.createMediaStreamSource(stream);
    const processor = audioCtx.createScriptProcessor(4096, 1, 1);
    
    let audioChunks = [];
    
    processor.onaudioprocess = function(e) {
        audioChunks.push(new Float32Array(e.inputBuffer.getChannelData(0)));
    };
    
    // Use a muted destination to keep processing alive without feedback
    const destination = audioCtx.createMediaStreamDestination();
    source.connect(processor);
    processor.connect(destination);
    
    setTimeout(() => {
        processor.disconnect();
        source.disconnect();
        audioCtx.close();
        
        let length = audioChunks.reduce((acc, chunk) => acc + chunk.length, 0);
        let merged = new Float32Array(length);
        let offset = 0;
        for (let chunk of audioChunks) {
            merged.set(chunk, offset);
            offset += chunk.length;
        }
        
        let buffer = new ArrayBuffer(44 + merged.length * 2);
        let view = new DataView(buffer);
        
        function writeString(view, offset, string) {
            for (let i = 0; i < string.length; i++) {
                view.setUint8(offset + i, string.charCodeAt(i));
            }
        }
        
        writeString(view, 0, 'RIFF');
        view.setUint32(4, 36 + merged.length * 2, true);
        writeString(view, 8, 'WAVE');
        writeString(view, 12, 'fmt ');
        view.setUint32(16, 16, true);
        view.setUint16(20, 1, true); // PCM
        view.setUint16(22, 1, true); // 1 channel
        view.setUint32(24, 16000, true); // sampleRate (16kHz expected by liveness model)
        view.setUint32(28, 16000 * 2, true); // byteRate
        view.setUint16(32, 2, true); // blockAlign
        view.setUint16(34, 16, true); // bitsPerSample
        writeString(view, 36, 'data');
        view.setUint32(40, merged.length * 2, true);
        
        let p = 44;
        for (let i = 0; i < merged.length; i++) {
            let s = Math.max(-1, Math.min(1, merged[i]));
            view.setInt16(p, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
            p += 2;
        }
        
        onStop(new Blob([view], { type: 'audio/wav' }));
    }, durationMs);
}

const PHRASES = [
    "my voice verifies my identity",
    "secure authentication system",
    "grant access to my account"
];

// Registration logic
async function startRegistration() {
    const btn = document.getElementById('btn-start-reg');
    const statusBox = document.getElementById('reg-status');
    const recIndicator = document.getElementById('recording-indicator-reg');
    const phraseLabel = document.getElementById('reg-phrase-label');
    const phraseText = document.getElementById('reg-phrase');
    
    btn.disabled = true;
    statusBox.classList.add('hidden');
    
    try {
        // Capture face frame instantly
        const frame = getFrame(videoReg);
        const audioBlobs = [];
        
        for (let i = 0; i < PHRASES.length; i++) {
            phraseLabel.innerText = `Phrase ${i+1} of 3 to speak:`;
            phraseText.innerText = `"${PHRASES[i]}"`;
            
            recIndicator.classList.remove('hidden');
            recIndicator.innerText = `🔴 Recording Phrase ${i+1}...`;
            
            await new Promise((resolve, reject) => {
                try {
                    recordWav(currentStream, 3000, (blob) => {
                        audioBlobs.push(blob);
                        resolve();
                    });
                } catch (e) {
                    reject(e);
                }
            });
            
            recIndicator.classList.add('hidden');
            
            if (i < PHRASES.length - 1) {
                statusBox.classList.remove('hidden');
                statusBox.className = 'status-box info';
                statusBox.innerText = `Great! Waiting 2 seconds...`;
                await new Promise(r => setTimeout(r, 2000));
                statusBox.classList.add('hidden');
            }
        }
        
        statusBox.classList.remove('hidden');
        statusBox.className = 'status-box info';
        statusBox.innerText = 'Analyzing face and extracting voice traits...';
        
        const formData = new FormData();
        formData.append("image", frame);
        formData.append("audio_0", audioBlobs[0], "register_0.wav");
        formData.append("audio_1", audioBlobs[1], "register_1.wav");
        formData.append("audio_2", audioBlobs[2], "register_2.wav");
        
        const res = await fetch("/register", {
            method: "POST",
            body: formData
        });
        const data = await res.json();
        
        if (data.success) {
            // Show amazing success overlay!
            document.getElementById('reg-content').classList.add('hidden');
            document.getElementById('reg-success-overlay').classList.remove('hidden');
        } else {
            statusBox.className = 'status-box error';
            statusBox.innerText = data.result || "Error extracting traits";
        }
        
    } catch (e) {
        statusBox.classList.remove('hidden');
        statusBox.className = 'status-box error';
        statusBox.innerText = "JS Crash: " + e.message;
        console.error(e);
    } finally {
        btn.disabled = false;
    }
}

// Multimodal Auth logic
let authActive = false;
let faceChecks = 0;
let facePasses = 0;
let faceSims = [];
let voiceMatchResult = null;
let voiceAccuracy = null;
let timerInterval = null;
let faceInterval = null;
let voiceTimeout = null;

async function startMultimodalAuth() {
    if (authActive) return;
    authActive = true;
    
    faceChecks = 0;
    facePasses = 0;
    faceSims = [];
    voiceMatchResult = null; // null = pending
    voiceAccuracy = null;
    
    document.getElementById('btn-start-auth').disabled = true;
    document.getElementById('auth-status').classList.add('hidden');
    document.getElementById('auth-results').classList.remove('hidden');
    document.getElementById('res-face').innerText = '0/0';
    document.getElementById('res-voice').innerText = 'PENDING';
    document.getElementById('res-final').innerText = 'IN PROGRESS';
    document.getElementById('res-final').style.color = 'white';
    
    const timeDisplay = document.getElementById('auth-time-left');
    const fill = document.getElementById('auth-progress-fill');
    
    // Start 15s timer
    const totalTime = 15;
    let timeLeft = totalTime;
    
    // Random voice interval scheduling (between 2s and 10s start)
    const voiceRecordStartDelay = Math.floor(Math.random() * 8000) + 2000;
    const chosenPhraseIdx = Math.floor(Math.random() * PHRASES.length);
    document.getElementById('auth-phrase').innerText = `"${PHRASES[chosenPhraseIdx]}"`;
    
    timerInterval = setInterval(() => {
        timeLeft--;
        timeDisplay.innerText = timeLeft + 's';
        fill.style.width = ((totalTime - timeLeft) / totalTime * 100) + '%';
        
        if (timeLeft <= 0) {
            clearInterval(timerInterval);
            finishMultimodalAuth();
        }
    }, 1000);
    
    // Continuous face log (every 1.5s)
    faceInterval = setInterval(async () => {
        if (!authActive || timeLeft <= 0) {
            clearInterval(faceInterval);
            return;
        }
        
        const frame = getFrame(videoAuth);
        try {
            const res = await fetch("/verify_face", {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({image: frame})
            });
            const data = await res.json();
            faceChecks++;
            if (data.match) {
                 facePasses++;
            }
            if (data.sim !== undefined && data.sim > 0.0) {
                 faceSims.push(data.sim);
            }
            
            // Subtle indication of missing face
            if (data.error) {
                document.getElementById('res-face').innerHTML = `<span style="color:var(--danger)">Lost tracking</span>`;
            } else {
                 document.getElementById('res-face').innerText = `${facePasses}/${faceChecks}`;
            }
        } catch (e) {
            console.error("Face verify error", e);
        }
    }, 1500);
    
    // Schedule Voice Check
    voiceTimeout = setTimeout(() => {
        if (!authActive || timeLeft < 3) return; 
        
        const instruction = document.getElementById('auth-voice-instruction');
        const indicator = document.getElementById('recording-indicator-auth');
        instruction.classList.remove('hidden');
        indicator.classList.remove('hidden');
        
        recordWav(currentStream, 3000, async (audioBlob) => {
            instruction.classList.add('hidden');
            indicator.classList.add('hidden');
            
            document.getElementById('res-voice').innerText = 'ANALYZING...';
            const formData = new FormData();
            formData.append("audio", audioBlob, "auth.wav");
            formData.append("phrase_idx", chosenPhraseIdx);
            
            try {
                const res = await fetch("/verify_voice", { method: "POST", body: formData });
                const data = await res.json();
                voiceMatchResult = data.match || false;
                
                if (data.dist !== undefined) {
                    // Convert DTW distance (0 to ~4) to percentage 
                    voiceAccuracy = Math.max(0, Math.min(100, Math.round(100 - (data.dist * 25))));
                }
                
                if (data.error) {
                    document.getElementById('res-voice').innerHTML = `<span style="font-size: 14px; color: var(--danger); font-weight: normal;">${data.error}</span>`;
                } else {
                    document.getElementById('res-voice').innerText = voiceMatchResult ? `✅ MATCH (${voiceAccuracy}%)` : `❌ FAILED (${voiceAccuracy}%)`;
                }
            } catch (e) {
                document.getElementById('res-voice').innerText = `❌ ERROR`;
                voiceMatchResult = false;
                console.error("Voice verify error", e);
            }
        });
        
    }, voiceRecordStartDelay);
}

function finishMultimodalAuth() {
    authActive = false;
    clearInterval(faceInterval);
    document.getElementById('btn-start-auth').disabled = false;
    
    // Combine Results
    const facePassRate = faceChecks > 0 ? (facePasses / faceChecks) : 0;
    // Require >60% face match rate and voice match true
    const finalMatch = (facePassRate > 0.6) && (voiceMatchResult === true);
    
    let faceAccuracy = 0;
    if (faceSims.length > 0) {
        const avgSim = faceSims.reduce((a, b) => a + b, 0) / faceSims.length;
        // Cosine similarity to percentage
        faceAccuracy = Math.min(100, Math.max(0, Math.round(avgSim * 100)));
    }
    
    const finalEl = document.getElementById('res-final');
    if (finalMatch) {
        finalEl.innerText = "✅ AUTHENTICATION SUCCESS";
        finalEl.style.color = "var(--success)";
    } else {
        if (facePassRate <= 0.6) {
             finalEl.innerText = "❌ FAILED (Face Mismatch/Missing)";
        } else {
             finalEl.innerText = "❌ FAILED (Voice Mismatch)";
        }
        finalEl.style.color = "var(--danger)";
    }
    
    // Add to History
    const record = {
        time: new Date().toLocaleTimeString(),
        duration: "15s",
        face: `${faceAccuracy}%`,
        voice: voiceAccuracy !== null ? `${voiceAccuracy}%` : "Missed",
        result: finalMatch ? "SUCCESS" : "FAILED"
    };
    
    historyData.unshift(record);
    renderHistory();
}

function renderHistory() {
    const tbody = document.getElementById('history-body');
    const noHistory = document.getElementById('no-history');
    
    if (historyData.length === 0) {
        noHistory.classList.remove('hidden');
        tbody.innerHTML = '';
        return;
    }
    
    noHistory.classList.add('hidden');
    tbody.innerHTML = historyData.map(r => `
        <tr>
            <td>${r.time}</td>
            <td>${r.duration}</td>
            <td>${r.face}</td>
            <td>${r.voice}</td>
            <td style="color: ${r.result === 'SUCCESS' ? 'var(--success)' : 'var(--danger)'}; font-weight: bold;">${r.result}</td>
        </tr>
    `).join('');
}