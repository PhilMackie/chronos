// Timer state management with localStorage persistence

const TIMER_KEY = 'chronos_timer';
const MODE_KEY = 'chronos_timer_mode';

// Timer states: IDLE, RUNNING, PAUSED
let timerState = 'IDLE';
let timerInterval = null;
let timerData = null; // { id, client, project, notes, startTime, pauseStart, totalPauseMs, mode, countdownMs }
let timerMode = localStorage.getItem(MODE_KEY) || 'stopwatch'; // 'stopwatch' or 'countdown'
let countdownNotified = false;

// ============ State Persistence ============

function saveTimerState() {
    const state = {
        state: timerState,
        data: timerData
    };
    localStorage.setItem(TIMER_KEY, JSON.stringify(state));
}

function loadTimerState() {
    const saved = localStorage.getItem(TIMER_KEY);
    if (!saved) return;

    try {
        const state = JSON.parse(saved);
        timerState = state.state || 'IDLE';
        timerData = state.data || null;

        if (timerState === 'RUNNING' || timerState === 'PAUSED') {
            restoreTimer();
        }
    } catch (e) {
        clearTimerState();
    }
}

function clearTimerState() {
    timerState = 'IDLE';
    timerData = null;
    localStorage.removeItem(TIMER_KEY);
    updateTimerUI();
}

// ============ Mode Toggle ============

function setTimerMode(mode) {
    if (timerState !== 'IDLE') return; // can't switch while running
    timerMode = mode;
    localStorage.setItem(MODE_KEY, mode);
    updateModeUI();
}

function updateModeUI() {
    const stopwatchBtn = document.getElementById('mode-stopwatch');
    const countdownBtn = document.getElementById('mode-countdown');
    const countdownInput = document.getElementById('countdown-input');

    stopwatchBtn.classList.toggle('active', timerMode === 'stopwatch');
    countdownBtn.classList.toggle('active', timerMode === 'countdown');
    countdownInput.classList.toggle('hidden', timerMode !== 'countdown');

    // Disable mode toggle while timer is active
    const disabled = timerState !== 'IDLE';
    stopwatchBtn.disabled = disabled;
    countdownBtn.disabled = disabled;
}

// ============ Notifications ============

function requestNotificationPermission() {
    if ('Notification' in window && Notification.permission === 'default') {
        Notification.requestPermission();
    }
}

function sendNotification(title, body) {
    if ('Notification' in window && Notification.permission === 'granted') {
        new Notification(title, { body });
    }
}

function playAlarm() {
    try {
        const ctx = new (window.AudioContext || window.webkitAudioContext)();

        // Play 3 beeps
        for (let i = 0; i < 3; i++) {
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.connect(gain);
            gain.connect(ctx.destination);

            osc.type = 'square';
            osc.frequency.value = 880;
            gain.gain.value = 0.3;

            const start = ctx.currentTime + i * 0.4;
            osc.start(start);
            osc.stop(start + 0.2);
        }
    } catch (e) {
        console.error('Audio playback failed:', e);
    }
}

// ============ Timer Display ============

function formatDuration(ms) {
    const totalSeconds = Math.floor(ms / 1000);
    const hours = Math.floor(totalSeconds / 3600);
    const minutes = Math.floor((totalSeconds % 3600) / 60);
    const seconds = totalSeconds % 60;
    return `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
}

function getElapsedMs() {
    if (!timerData || !timerData.startTime) return 0;

    const start = new Date(timerData.startTime).getTime();
    const pauseMs = timerData.totalPauseMs || 0;

    if (timerState === 'PAUSED') {
        // When paused, elapsed = pauseStart - start - previousPauses
        const pauseStart = new Date(timerData.pauseStart).getTime();
        return pauseStart - start - pauseMs;
    }

    // When running, elapsed = now - start - totalPauses
    return Date.now() - start - pauseMs;
}

function updateTimerDisplay() {
    const display = document.getElementById('timer-display');
    const elapsed = getElapsedMs();

    if (timerData && timerData.mode === 'countdown') {
        const remaining = (timerData.countdownMs || 0) - elapsed;
        display.textContent = formatDuration(Math.max(0, remaining));

        // Fire notification when countdown reaches zero
        if (remaining <= 0 && !countdownNotified && timerState === 'RUNNING') {
            countdownNotified = true;
            display.classList.add('finished');
            playAlarm();
            sendNotification('Chronos - Time\'s Up', `${timerData.clientName} / ${timerData.projectName} countdown complete`);
            // Auto-stop after notification
            timerStop();
        }
    } else {
        display.textContent = formatDuration(Math.max(0, elapsed));
    }
}

function updateTimerUI() {
    const display = document.getElementById('timer-display');
    const info = document.getElementById('timer-info');
    const btnPlay = document.getElementById('btn-play');
    const btnPause = document.getElementById('btn-pause');
    const btnResume = document.getElementById('btn-resume');
    const btnStop = document.getElementById('btn-stop');

    // Reset all
    display.className = 'timer-display';
    btnPlay.classList.add('hidden');
    btnPause.classList.add('hidden');
    btnResume.classList.add('hidden');
    btnStop.classList.add('hidden');

    const clientSelect = document.getElementById('timer-client');
    const projectSelect = document.getElementById('timer-project');
    const notesInput = document.getElementById('timer-notes');

    updateModeUI();

    switch (timerState) {
        case 'IDLE':
            if (timerMode === 'countdown') {
                const mins = parseInt(document.getElementById('countdown-minutes').value) || 25;
                display.textContent = formatDuration(mins * 60 * 1000);
            } else {
                display.textContent = '00:00:00';
            }
            info.textContent = '';
            btnPlay.classList.remove('hidden');
            // Enable selectors
            clientSelect.disabled = false;
            projectSelect.disabled = !clientSelect.value;
            notesInput.disabled = false;
            break;

        case 'RUNNING':
            display.classList.add('running');
            info.textContent = timerData ? `${timerData.clientName} / ${timerData.projectName}` : '';
            btnPause.classList.remove('hidden');
            btnStop.classList.remove('hidden');
            // Disable selectors while running
            clientSelect.disabled = true;
            projectSelect.disabled = true;
            notesInput.disabled = true;
            break;

        case 'PAUSED':
            display.classList.add('paused');
            info.textContent = timerData ? `${timerData.clientName} / ${timerData.projectName} (paused)` : 'paused';
            btnResume.classList.remove('hidden');
            btnStop.classList.remove('hidden');
            clientSelect.disabled = true;
            projectSelect.disabled = true;
            notesInput.disabled = true;
            break;
    }
}

function startTimerInterval() {
    if (timerInterval) clearInterval(timerInterval);
    timerInterval = setInterval(updateTimerDisplay, 1000);
    updateTimerDisplay();
}

function stopTimerInterval() {
    if (timerInterval) {
        clearInterval(timerInterval);
        timerInterval = null;
    }
}

// ============ Timer Actions ============

async function timerStart() {
    const clientSelect = document.getElementById('timer-client');
    const projectSelect = document.getElementById('timer-project');
    const notesInput = document.getElementById('timer-notes');

    const client = clientSelect.value;
    const project = projectSelect.value;
    const notes = notesInput.value.trim();

    if (!client) {
        showStatus('Select a client first', 'error');
        return;
    }
    if (!project) {
        showStatus('Select a project first', 'error');
        return;
    }

    // Validate countdown minutes
    let countdownMs = 0;
    if (timerMode === 'countdown') {
        const mins = parseInt(document.getElementById('countdown-minutes').value);
        if (!mins || mins <= 0) {
            showStatus('Enter countdown minutes', 'error');
            return;
        }
        countdownMs = mins * 60 * 1000;
        requestNotificationPermission();
    }

    try {
        const response = await fetch('/api/timer/start', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ client, project, notes })
        });
        const result = await response.json();

        if (!response.ok) {
            showStatus(result.error || 'Failed to start timer', 'error');
            return;
        }

        countdownNotified = false;
        timerData = {
            id: result.id,
            client,
            project,
            notes,
            clientName: clientSelect.options[clientSelect.selectedIndex].text,
            projectName: projectSelect.options[projectSelect.selectedIndex].text,
            startTime: result.start_time,
            pauseStart: null,
            totalPauseMs: 0,
            mode: timerMode,
            countdownMs: countdownMs
        };
        timerState = 'RUNNING';
        saveTimerState();
        updateTimerUI();
        startTimerInterval();
    } catch (err) {
        showStatus('Network error', 'error');
    }
}

function timerPause() {
    if (timerState !== 'RUNNING') return;

    timerData.pauseStart = new Date().toISOString();
    timerState = 'PAUSED';
    saveTimerState();
    stopTimerInterval();
    updateTimerUI();
    updateTimerDisplay();
}

function timerResume() {
    if (timerState !== 'PAUSED') return;

    // Add pause duration to total
    const pauseStart = new Date(timerData.pauseStart).getTime();
    const pauseEnd = Date.now();
    timerData.totalPauseMs = (timerData.totalPauseMs || 0) + (pauseEnd - pauseStart);
    timerData.pauseStart = null;

    timerState = 'RUNNING';
    saveTimerState();
    updateTimerUI();
    startTimerInterval();
}

async function timerStop() {
    if (timerState !== 'RUNNING' && timerState !== 'PAUSED') return;

    // If paused, account for final pause segment
    let totalPauseMs = timerData.totalPauseMs || 0;
    if (timerState === 'PAUSED' && timerData.pauseStart) {
        const pauseStart = new Date(timerData.pauseStart).getTime();
        totalPauseMs += Date.now() - pauseStart;
    }

    const endTime = new Date().toISOString();
    const pauseSeconds = Math.round(totalPauseMs / 1000);

    try {
        const response = await fetch('/api/timer/stop', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                id: timerData.id,
                end_time: endTime,
                pause_seconds: pauseSeconds
            })
        });
        const result = await response.json();

        if (!response.ok) {
            showStatus(result.error || 'Failed to stop timer', 'error');
            return;
        }

        const duration = formatDuration(result.duration_seconds * 1000);
        const modeLabel = timerData.mode === 'countdown' ? ' (countdown)' : '';
        showStatus(`Logged ${duration}${modeLabel}`, 'success');
    } catch (err) {
        showStatus('Network error - entry may not be saved', 'error');
    }

    stopTimerInterval();
    clearTimerState();
    loadRecentEntries();
}

function restoreTimer() {
    // Restore mode from timer data
    if (timerData && timerData.mode) {
        timerMode = timerData.mode;
    }
    countdownNotified = false;
    updateTimerUI();
    if (timerState === 'RUNNING') {
        startTimerInterval();
    } else if (timerState === 'PAUSED') {
        updateTimerDisplay();
    }
}

// ============ Client/Project Loading ============

let clientsCache = [];

async function loadClients() {
    try {
        const response = await fetch('/api/clients');
        clientsCache = await response.json();
        populateClientSelect('timer-client');
        populateClientSelect('manual-client');

        // Restore selection if timer is running
        if (timerData && timerState !== 'IDLE') {
            document.getElementById('timer-client').value = timerData.client;
            loadProjects();
            document.getElementById('timer-project').value = timerData.project;
        }
    } catch (err) {
        console.error('Failed to load clients:', err);
    }
}

function populateClientSelect(selectId) {
    const select = document.getElementById(selectId);
    if (!select) return;
    const current = select.value;
    select.innerHTML = '<option value="">Select client...</option>';
    clientsCache.forEach(client => {
        const opt = document.createElement('option');
        opt.value = client.slug;
        opt.textContent = client.name;
        select.appendChild(opt);
    });
    if (current) select.value = current;
}

function loadProjects() {
    const clientSlug = document.getElementById('timer-client').value;
    populateProjectSelect('timer-project', clientSlug);
}

function loadManualProjects() {
    const clientSlug = document.getElementById('manual-client').value;
    populateProjectSelect('manual-project', clientSlug);
}

function populateProjectSelect(selectId, clientSlug) {
    const select = document.getElementById(selectId);
    if (!select) return;
    select.innerHTML = '<option value="">Select project...</option>';
    select.disabled = true;

    if (!clientSlug) return;

    const client = clientsCache.find(c => c.slug === clientSlug);
    if (!client) return;

    client.projects.forEach(proj => {
        const opt = document.createElement('option');
        opt.value = proj.slug;
        opt.textContent = proj.name;
        select.appendChild(opt);
    });
    select.disabled = false;
}

// ============ Manual Entry ============

function toggleManualEntry() {
    const form = document.getElementById('manual-form');
    form.classList.toggle('hidden');
}

async function submitManualEntry() {
    const date = document.getElementById('manual-date').value;
    const client = document.getElementById('manual-client').value;
    const project = document.getElementById('manual-project').value;
    const duration = parseInt(document.getElementById('manual-duration').value);
    const notes = document.getElementById('manual-notes').value.trim();

    if (!date || !client || !project || !duration) {
        showStatus('Fill in all required fields', 'error');
        return;
    }

    try {
        const response = await fetch('/api/timer/manual', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                date, client, project,
                duration_minutes: duration,
                notes
            })
        });
        const result = await response.json();

        if (response.ok) {
            showStatus('Manual entry logged', 'success');
            document.getElementById('manual-duration').value = '';
            document.getElementById('manual-notes').value = '';
            document.getElementById('manual-form').classList.add('hidden');
            loadRecentEntries();
        } else {
            showStatus(result.error || 'Failed to save entry', 'error');
        }
    } catch (err) {
        showStatus('Network error', 'error');
    }
}

// ============ Recent Entries ============

async function loadRecentEntries() {
    try {
        const response = await fetch('/api/entries/recent');
        const entries = await response.json();
        renderEntries(entries);
    } catch (err) {
        console.error('Failed to load entries:', err);
    }
}

function renderEntries(entries) {
    const container = document.getElementById('recent-entries');

    if (!entries.length) {
        container.innerHTML = '<div class="placeholder-content"><p>No entries yet</p></div>';
        return;
    }

    container.innerHTML = entries.map(entry => {
        const duration = parseInt(entry.duration_seconds) || 0;
        const hours = Math.floor(duration / 3600);
        const minutes = Math.floor((duration % 3600) / 60);
        const durationStr = hours > 0 ? `${hours}h ${minutes}m` : `${minutes}m`;

        return `
        <div class="entry-item">
            <div class="entry-info">
                <div class="entry-client">${esc(entry.client)}</div>
                <div class="entry-project">${esc(entry.project)}</div>
                ${entry.notes ? `<div class="entry-notes">${esc(entry.notes)}</div>` : ''}
            </div>
            <div class="entry-meta">
                <div class="entry-duration">${durationStr}</div>
                <div class="entry-date">${entry.date}</div>
                <button class="entry-delete" onclick="deleteEntry('${entry.id}')">delete</button>
            </div>
        </div>`;
    }).join('');
}

async function deleteEntry(id) {
    if (!confirm('Delete this entry?')) return;

    try {
        const response = await fetch(`/api/entries/${id}`, { method: 'DELETE' });
        if (response.ok) {
            showStatus('Entry deleted', 'success');
            loadRecentEntries();
        }
    } catch (err) {
        showStatus('Failed to delete', 'error');
    }
}

function esc(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

// ============ Init ============

updateModeUI();
loadTimerState();
