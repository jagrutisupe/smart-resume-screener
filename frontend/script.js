const API_BASE = "";

function loadState() {
    return {
        jdId: JSON.parse(localStorage.getItem("srs_jd_id") || "null"),
        jdTitle: localStorage.getItem("srs_jd_title") || "",
        candidateIds: JSON.parse(localStorage.getItem("srs_candidate_ids") || "[]"),
        candidateChips: JSON.parse(localStorage.getItem("srs_candidate_chips") || "[]"),
    };
}

function saveState(state) {
    localStorage.setItem("srs_jd_id", JSON.stringify(state.jdId));
    localStorage.setItem("srs_jd_title", state.jdTitle);
    localStorage.setItem("srs_candidate_ids", JSON.stringify(state.candidateIds));
    localStorage.setItem("srs_candidate_chips", JSON.stringify(state.candidateChips));
}

let currentJdId = null;
let candidateIds = [];

function restoreUI() {
    const state = loadState();
    currentJdId = state.jdId;
    candidateIds = state.candidateIds;

    if (state.jdId) {
        document.getElementById("jd-status").textContent =
            `Saved (id: ${state.jdId}, title: "${state.jdTitle}")`;
    }

    const list = document.getElementById("candidates-list");
    list.innerHTML = "";
    for (const chipText of state.candidateChips) {
        const chip = document.createElement("div");
        chip.className = "candidate-chip";
        chip.textContent = chipText;
        list.appendChild(chip);
    }
}

async function checkHealth() {
    try {
        const res = await fetch(`${API_BASE}/api/health`);
        const data = await res.json();
        if (data.llm_provider === "claude") {
            document.getElementById("llm-status").textContent = "LLM matching: Claude API connected";
        } else if (data.llm_provider === "gemini") {
            document.getElementById("llm-status").textContent = "LLM matching: Gemini API connected (free tier)";
        } else {
            document.getElementById("llm-status").textContent = "LLM matching: using keyword-overlap fallback";
        }
    } catch (e) {
        document.getElementById("llm-status").textContent = "Backend not reachable — is it running?";
    }
}

async function submitJD() {
    const title = document.getElementById("jd-title").value.trim();
    const text = document.getElementById("jd-text").value.trim();
    if (!title || !text) {
        alert("Please fill in both title and description.");
        return;
    }
    const form = new FormData();
    form.append("title", title);
    form.append("text", text);
    const res = await fetch(`${API_BASE}/job-descriptions`, { method: "POST", body: form });
    const data = await res.json();
    currentJdId = data.jd_id;
    document.getElementById("jd-status").textContent = `Saved (id: ${currentJdId}, title: "${title}")`;

    const state = loadState();
    state.jdId = currentJdId;
    state.jdTitle = title;
    saveState(state);
}

let uploadInProgress = false;

async function uploadResumes() {
    if (uploadInProgress) return;
    const files = document.getElementById("resume-file").files;
    if (!files.length) {
        alert("Choose at least one resume file.");
        return;
    }

    uploadInProgress = true;
    const state = loadState();

    try {
        for (const file of files) {
            const form = new FormData();
            form.append("file", file);
            const res = await fetch(`${API_BASE}/resumes`, { method: "POST", body: form });
            const data = await res.json();
            candidateIds.push(data.candidate_id);

            const eduText = data.education || "not detected";
            const expText = data.experience || "not detected";
            const chipText = `${data.name} — skills: ${data.skills.join(", ") || "none detected"} | education: ${eduText} | experience: ${expText}`;
            const chip = document.createElement("div");
            chip.className = "candidate-chip";
            chip.textContent = chipText;
            document.getElementById("candidates-list").appendChild(chip);

            state.candidateIds.push(data.candidate_id);
            state.candidateChips.push(chipText);
        }
        saveState(state);
    } catch (err) {
        alert("Upload failed: " + err.message);
    } finally {
        uploadInProgress = false;
        document.getElementById("resume-file").value = "";
    }
}

function scoreBadgeClass(score) {
    if (score >= 7) return "score-high";
    if (score >= 4) return "score-mid";
    return "score-low";
}

let matchInProgress = false;

async function runAllMatches() {
    if (matchInProgress) return;
    if (!currentJdId) {
        alert("Save a job description first.");
        return;
    }
    if (!candidateIds.length) {
        alert("Upload at least one resume first.");
        return;
    }

    matchInProgress = true;
    const button = document.getElementById("match-button");
    if (button) {
        button.disabled = true;
        button.textContent = "Scoring...";
    }

    const tbody = document.querySelector("#results-table tbody");
    tbody.innerHTML = `<tr><td colspan="3">Scoring in progress, please wait...</td></tr>`;

    try {
        const fragment = document.createDocumentFragment();

        for (const candidateId of candidateIds) {
            const form = new FormData();
            form.append("candidate_id", candidateId);
            form.append("jd_id", currentJdId);
            const res = await fetch(`${API_BASE}/match`, { method: "POST", body: form });

            if (!res.ok) {
                const errText = await res.text();
                tbody.innerHTML = `<tr><td colspan="3" style="color:#a8493d;">Error scoring candidate ${candidateId}: HTTP ${res.status} — ${errText}</td></tr>`;
                return;
            }

            const data = await res.json();
            const row = document.createElement("tr");
            row.innerHTML = `<td>${data.candidate}</td><td><span class="score-badge ${scoreBadgeClass(data.score)}">${data.score}</span></td><td>${data.justification}</td>`;
            fragment.appendChild(row);
        }

        tbody.innerHTML = "";
        tbody.appendChild(fragment);
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="3" style="color:#a8493d;">Request failed: ${err.message}</td></tr>`;
    } finally {
        matchInProgress = false;
        if (button) {
            button.disabled = false;
            button.textContent = "Score all candidates";
        }
    }
}

function resetAll() {
    localStorage.removeItem("srs_jd_id");
    localStorage.removeItem("srs_jd_title");
    localStorage.removeItem("srs_candidate_ids");
    localStorage.removeItem("srs_candidate_chips");
    currentJdId = null;
    candidateIds = [];
    document.getElementById("jd-status").textContent = "";
    document.getElementById("candidates-list").innerHTML = "";
    document.querySelector("#results-table tbody").innerHTML = "";
    document.getElementById("jd-title").value = "";
    document.getElementById("jd-text").value = "";
}

checkHealth();
restoreUI();