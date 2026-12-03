// ========== AUTH STATE ==========
let authToken = localStorage.getItem("dataforge_token");
let currentUserData = null;
const THEME_STORAGE_KEY = "dataforge_theme";
const initialTheme = localStorage.getItem(THEME_STORAGE_KEY) === "light" ? "light" : "dark";
document.documentElement.dataset.theme = initialTheme;

// ========== APP STATE ==========
let activeTab = "dashboard";
let activeFileId = null;
let activeFileName = "";
let currentRunId = null;

// Initialize Mermaid
mermaid.initialize({
    startOnLoad: false,
    theme: initialTheme === "light" ? "default" : "dark",
    securityLevel: 'loose',
});

document.addEventListener("DOMContentLoaded", () => {
    syncThemeButtons(initialTheme);
    checkAuthState();
    setupFileDropzones();
});

// ========== THEME FUNCTIONS ==========

function syncThemeButtons(theme) {
    const isLight = theme === "light";
    document.querySelectorAll("[data-theme-toggle]").forEach((button) => {
        button.setAttribute("aria-pressed", String(isLight));
        button.setAttribute("title", isLight ? "Switch to dark mode" : "Switch to light mode");
        button.setAttribute("aria-label", isLight ? "Switch to dark mode" : "Switch to light mode");
        button.innerHTML = `<i class="fa-solid ${isLight ? "fa-moon" : "fa-sun"}"></i>`;
    });
}

function setTheme(theme) {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem(THEME_STORAGE_KEY, theme);
    mermaid.initialize({ startOnLoad: false, theme: theme === "light" ? "default" : "dark", securityLevel: 'loose' });
    syncThemeButtons(theme);
}

function toggleTheme() {
    const currentTheme = document.documentElement.dataset.theme === "light" ? "light" : "dark";
    setTheme(currentTheme === "light" ? "dark" : "light");
}

// ========== AUTH FUNCTIONS ==========

async function checkAuthState() {
    if (!authToken) {
        showAuthOverlay();
        return;
    }

    try {
        const response = await fetch("/api/auth/me", {
            headers: { "Authorization": `Bearer ${authToken}` }
        });

        if (response.ok) {
            currentUserData = await response.json();
            showApp();
        } else {
            localStorage.removeItem("dataforge_token");
            authToken = null;
            showAuthOverlay();
        }
    } catch (e) {
        console.error("Auth check failed:", e);
        showAuthOverlay();
    }
}

function showAuthOverlay() {
    document.getElementById("auth-overlay").style.display = "flex";
    document.getElementById("app-container").style.display = "none";
}

function showApp() {
    document.getElementById("auth-overlay").style.display = "none";
    document.getElementById("app-container").style.display = "flex";

    // Set user profile pill
    document.getElementById("user-display-name").innerText = currentUserData.username;
    const roleBadge = document.getElementById("user-role-badge");
    roleBadge.innerText = currentUserData.role;
    roleBadge.className = "user-role-badge " + (currentUserData.role === "admin" ? "admin" : "");

    setupTabNavigation();
    checkHealth();
    loadHistory();
    setInterval(checkHealth, 15000);
}

function toggleAuthMode(e) {
    e.preventDefault();
    const loginForm = document.getElementById("login-form");
    const registerForm = document.getElementById("register-form");
    document.getElementById("login-error").innerText = "";
    document.getElementById("register-error").innerText = "";

    if (loginForm.style.display === "none") {
        loginForm.style.display = "block";
        registerForm.style.display = "none";
    } else {
        loginForm.style.display = "none";
        registerForm.style.display = "block";
    }
}

async function handleLogin(e) {
    e.preventDefault();
    const username = document.getElementById("login-username").value.trim();
    const password = document.getElementById("login-password").value;
    const errorDiv = document.getElementById("login-error");
    const btn = document.getElementById("login-btn");

    btn.disabled = true;
    btn.innerText = "Signing in...";
    errorDiv.innerText = "";

    try {
        const formData = new URLSearchParams();
        formData.append("username", username);
        formData.append("password", password);

        const response = await fetch("/api/auth/login", {
            method: "POST",
            headers: { "Content-Type": "application/x-www-form-urlencoded" },
            body: formData
        });

        const data = await response.json();

        if (response.ok) {
            authToken = data.access_token;
            localStorage.setItem("dataforge_token", authToken);
            await checkAuthState();
        } else {
            errorDiv.innerText = data.detail || "Login failed.";
        }
    } catch (err) {
        errorDiv.innerText = "Connection error. Is the server running?";
    } finally {
        btn.disabled = false;
        btn.innerText = "Sign In";
    }
}

async function handleRegister(e) {
    e.preventDefault();
    const username = document.getElementById("reg-username").value.trim();
    const email = document.getElementById("reg-email").value.trim();
    const password = document.getElementById("reg-password").value;
    const confirm = document.getElementById("reg-confirm").value;
    const errorDiv = document.getElementById("register-error");
    const btn = document.getElementById("register-btn");

    errorDiv.innerText = "";

    if (password !== confirm) {
        errorDiv.innerText = "Passwords do not match.";
        return;
    }

    btn.disabled = true;
    btn.innerText = "Creating account...";

    try {
        const response = await fetch("/api/auth/register", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username, email, password })
        });

        const data = await response.json();

        if (response.ok) {
            // Auto-login after registration
            document.getElementById("login-username").value = username;
            document.getElementById("login-password").value = password;
            document.getElementById("register-form").style.display = "none";
            document.getElementById("login-form").style.display = "block";
            document.getElementById("login-error").innerText = "";
            // Trigger login
            await handleLogin(new Event("submit"));
        } else {
            errorDiv.innerText = data.detail || "Registration failed.";
        }
    } catch (err) {
        errorDiv.innerText = "Connection error.";
    } finally {
        btn.disabled = false;
        btn.innerText = "Create Account";
    }
}

function handleLogout() {
    localStorage.removeItem("dataforge_token");
    authToken = null;
    currentUserData = null;
    showAuthOverlay();
}

// ========== AUTHENTICATED FETCH WRAPPER ==========

async function authFetch(url, options = {}) {
    if (!options.headers) options.headers = {};

    // For FormData, don't set Content-Type (browser sets boundary automatically)
    if (!(options.body instanceof FormData)) {
        if (!options.headers["Content-Type"]) {
            options.headers["Content-Type"] = "application/json";
        }
    }

    options.headers["Authorization"] = `Bearer ${authToken}`;

    const response = await fetch(url, options);

    // If 401, token expired — force re-login
    if (response.status === 401) {
        handleLogout();
        throw new Error("Session expired. Please log in again.");
    }

    return response;
}

// ========== TAB NAVIGATION ==========

function setupTabNavigation() {
    const navItems = document.querySelectorAll(".nav-item");
    navItems.forEach(item => {
        item.addEventListener("click", (e) => {
            e.preventDefault();
            navItems.forEach(i => i.classList.remove("active"));
            item.classList.add("active");
            
            const targetTab = item.getAttribute("data-tab");
            activeTab = targetTab;
            
            // Switch tabs
            document.querySelectorAll(".tab-pane").forEach(pane => pane.classList.remove("active"));
            const targetPane = document.getElementById(`${targetTab}-tab`);
            if (targetPane) {
                targetPane.classList.add("active");
            }
            
            // Update Page title
            const pageTitle = document.getElementById("page-title");
            const pageSubtitle = document.getElementById("page-subtitle");
            pageTitle.innerText = item.innerText.trim();
            
            // Custom descriptive subtitles
            if (targetTab === "dashboard") pageSubtitle.innerText = "Platform overview and services health parameters.";
            else if (targetTab === "sql") pageSubtitle.innerText = "Produce, optimize, and evaluate dialect-specific queries.";
            else if (targetTab === "etl") pageSubtitle.innerText = "Compile clean scheduling parameters and Airflow DAG sequences.";
            else if (targetTab === "modeling") pageSubtitle.innerText = "Establish dimensional schemas and relation links.";
            else if (targetTab === "dbt") pageSubtitle.innerText = "Construct staging models, schema YAML, and test specs.";
            else if (targetTab === "quality") pageSubtitle.innerText = "Validate data quality rules and detect violations.";
            else if (targetTab === "profiler") pageSubtitle.innerText = "Upload and analyze dataset schemas and statistics.";
            else if (targetTab === "governance") pageSubtitle.innerText = "Build data dictionaries and trace lineage flows.";
            else if (targetTab === "docs") pageSubtitle.innerText = "Render target runtime guides and dictionaries.";
            else if (targetTab === "history") {
                pageSubtitle.innerText = "View historical runs.";
                loadHistory();
            }
        });
    });
}

// ========== HEALTH CHECK (PUBLIC - NO AUTH) ==========

async function checkHealth() {
    try {
        const response = await fetch("/api/health");
        const data = await response.json();
        
        const overallIndicator = document.getElementById("overall-status");
        const statusFastAPI = document.getElementById("status-fastapi");
        const statusPG = document.getElementById("status-pg");
        const statusRedis = document.getElementById("status-redis");
        const statusGroq = document.getElementById("status-groq");
        
        if (data.status === "healthy") {
            overallIndicator.innerHTML = '<span class="dot success"></span> Systems Operational';
        } else {
            overallIndicator.innerHTML = '<span class="dot warning"></span> System Degraded';
        }
        
        statusFastAPI.className = "badge success";
        statusFastAPI.innerText = "Active";
        
        statusPG.className = data.services.database === "connected" ? "badge success" : "badge error";
        statusPG.innerText = data.services.database === "connected" ? "Connected" : "Disconnected";
        
        statusRedis.className = data.services.redis === "connected" ? "badge success" : "badge error";
        statusRedis.innerText = data.services.redis === "connected" ? "Connected" : "Disconnected";
        
        statusGroq.className = data.services.groq === "connected" ? "badge success" : "badge info";
        statusGroq.innerText = data.services.groq === "connected" ? "Connected" : "Fallback Mode";
        
        const statusAirflow = document.getElementById("status-airflow");
        if (statusAirflow) {
            statusAirflow.className = "badge success";
            statusAirflow.innerText = "Standby";
        }
        
    } catch (error) {
        console.error("Health check failed:", error);
        const overallIndicator = document.getElementById("overall-status");
        overallIndicator.innerHTML = '<span class="dot error"></span> Connection Lost';
    }
}

// ========== FILE UPLOAD (AUTHENTICATED) ==========

async function handleFileUpload(input) {
    if (!input.files || input.files.length === 0) return;

    await uploadSelectedFiles(Array.from(input.files), input);
}

async function uploadSelectedFiles(selectedFiles, input = null) {
    if (!selectedFiles || selectedFiles.length === 0) return;

    const formData = new FormData();
    const uploadUrl = selectedFiles.length > 1 ? "/api/upload/multiple" : "/api/upload";

    selectedFiles.forEach(file => {
        formData.append(selectedFiles.length > 1 ? "files" : "file", file);
    });
    
    try {
        const response = await authFetch(uploadUrl, {
            method: "POST",
            body: formData
        });
        
        if (!response.ok) {
            alert("File upload failed. Unsupported file type or size.");
            return;
        }
        
        const data = await response.json();
        const uploadedFiles = data.files || [data];
        const activeUpload = uploadedFiles[0];
        
        activeFileId = activeUpload.id;
        activeFileName = activeUpload.filename;
        
        // Show active file pill
        const pill = document.getElementById("active-file-pill");
        const nameSpan = document.getElementById("active-file-name");
        pill.style.display = "flex";
        nameSpan.innerText = uploadedFiles.length > 1 ? `${activeFileName} + ${uploadedFiles.length - 1} more` : activeFileName;
        
        // If on the profiler tab, show results
        if (activeTab === "profiler") {
            renderProfile(activeUpload);
        } else {
            const uploadMessage = uploadedFiles.length > 1
                ? `${uploadedFiles.length} files uploaded successfully. ${activeFileName} is active for generating context.`
                : `File ${activeFileName} uploaded and registered successfully. It is now active for generating context.`;
            alert(uploadMessage);
        }
        
    } catch (e) {
        console.error(e);
        alert("Upload error.");
    } finally {
        if (input) input.value = "";
    }
}

function setupFileDropzones() {
    const dropzone = document.getElementById("upload-dropzone");
    if (!dropzone) return;

    ["dragenter", "dragover"].forEach(eventName => {
        dropzone.addEventListener(eventName, (event) => {
            event.preventDefault();
            dropzone.classList.add("drag-over");
        });
    });

    ["dragleave", "drop"].forEach(eventName => {
        dropzone.addEventListener(eventName, (event) => {
            event.preventDefault();
            dropzone.classList.remove("drag-over");
        });
    });

    dropzone.addEventListener("drop", async (event) => {
        const droppedFiles = Array.from(event.dataTransfer.files || []);
        await uploadSelectedFiles(droppedFiles);
    });
}

function clearActiveFile() {
    activeFileId = null;
    activeFileName = "";
    document.getElementById("active-file-pill").style.display = "none";
    document.getElementById("profile-results").style.display = "none";
    document.getElementById("upload-dropzone").style.display = "flex";
}

// ========== GENERATE DATA ENGINEERING ARTIFACTS (AUTHENTICATED) ==========

async function generateAsset(type) {
    const promptArea = document.getElementById(`${type}-prompt`);
    if (!promptArea) return;
    
    const prompt = promptArea.value.trim();
    if (!prompt) {
        alert("Please enter a prompt or specification before generating.");
        return;
    }
    
    // Set UI loading state
    const btn = promptArea.nextElementSibling;
    const origHtml = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Processing...';
    
    const formData = new FormData();
    formData.append("prompt", prompt);
    if (activeFileId) {
        formData.append("file_id", activeFileId);
    }
    
    let url = `/api/${type}/generate`;
    if (type === "quality") url = "/api/quality/check";
    
    try {
        const response = await authFetch(url, {
            method: "POST",
            body: formData
        });
        
        const data = await response.json();
        
        currentRunId = data.run_id;
        
        // Populate outputs based on type
        populateOutputs(type, data);
        
        // Populate Explanation Mode
        populateExplanations(data.explanation);
        
    } catch (e) {
        console.error(e);
        alert("Generation request encountered an error.");
    } finally {
        btn.disabled = false;
        btn.innerHTML = origHtml;
    }
}

// ========== POPULATE OUTPUTS ==========

function populateOutputs(type, data) {
    const out = data.output;
    
    if (type === "sql") {
        document.getElementById("sql-output-code").innerText = out.sql_query;
    } else if (type === "etl") {
        document.getElementById("etl-output-code").innerText = out.code_snippet;
    } else if (type === "model") {
        const mCode = out.mermaid_code;
        document.getElementById("model-mermaid-code").value = mCode;
        renderMermaidDiagram("er-mermaid-diagram", mCode);
    } else if (type === "dbt") {
        document.getElementById("dbt-sql-code").innerText = out.model_sql;
        document.getElementById("dbt-schema-code").innerText = out.source_yml + "\n\n" + out.test_yml;
        document.getElementById("dbt-docs-code").innerText = out.docs_md;
    } else if (type === "metadata") {
        const mCode = out.lineage_mermaid;
        document.getElementById("lineage-mermaid-code").value = mCode || "";
        renderMermaidDiagram("lineage-mermaid-diagram", mCode);
        
        // Populate dictionary table
        const tbody = document.getElementById("dictionary-table-body").querySelector("tbody");
        tbody.innerHTML = "";
        const dict = out.dictionary_json || {};
        for (const [col, desc] of Object.entries(dict)) {
            tbody.innerHTML += `<tr><td><strong>${col}</strong></td><td>${desc}</td></tr>`;
        }
    }
}

// ========== MERMAID RENDERING ==========

async function renderMermaidDiagram(containerId, code) {
    const container = document.getElementById(containerId);
    container.innerHTML = `<div class="placeholder-text"><i class="fa-solid fa-spinner fa-spin"></i> Rendering diagram...</div>`;
    
    if (typeof code !== "string" || !code.trim()) {
        container.innerHTML = `<div class="placeholder-text error" style="color: var(--error)">No Mermaid diagram was returned for this request.</div>`;
        return;
    }
    
    try {
        const uniqueId = `mermaid-${Date.now()}`;
        const { svg } = await mermaid.render(uniqueId, code);
        container.innerHTML = svg;
    } catch (e) {
        console.error("Mermaid parsing error:", e);
        container.innerHTML = `<div class="placeholder-text error" style="color: var(--error)">Failed to render Mermaid diagram: ${e.message}</div>`;
    }
}

// ========== SUB TABS ==========

function switchSubTab(btn, tabId) {
    const parent = btn.parentNode;
    parent.querySelectorAll(".sub-tab-btn").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    
    const container = parent.parentNode;
    container.querySelectorAll(".sub-tab-content").forEach(c => c.classList.remove("active"));
    document.getElementById(tabId).classList.add("active");
}

// ========== PROFILER (AUTHENTICATED) ==========

async function profileDataset() {
    if (!activeFileId) {
        alert("Upload a dataset file first.");
        return;
    }
    
    const container = document.getElementById("profile-results");
    container.innerHTML = `<div class="placeholder-text"><i class="fa-solid fa-spinner fa-spin"></i> Profiling active dataset...</div>`;
    
    const formData = new FormData();
    formData.append("file_id", activeFileId);
    formData.append("prompt", "Analyze distributions and values");
    
    try {
        const response = await authFetch("/api/profile/file", {
            method: "POST",
            body: formData
        });
        
        const data = await response.json();
        currentRunId = data.run_id;
        
        // Re-render profiler pane
        renderProfilePage(data.output);
        populateExplanations(data.explanation);
        
    } catch (e) {
        console.error(e);
        alert("Profiler calculation failed.");
    }
}

function renderProfile(uploadData) {
    document.getElementById("upload-dropzone").style.display = "none";
    document.getElementById("profile-results").style.display = "block";
    
    const metadata = uploadData.metadata;
    document.getElementById("profile-rows").innerText = metadata.shape ? metadata.shape[0] : "-";
    document.getElementById("profile-cols").innerText = metadata.shape ? metadata.shape[1] : "-";
    
    let numCount = 0;
    const tableBody = document.getElementById("columns-table-body");
    tableBody.innerHTML = `<thead>
        <tr>
            <th>Column Name</th>
            <th>Type</th>
            <th>Completeness</th>
            <th>Cardinality</th>
        </tr>
    </thead>
    <tbody>`;
    
    const cols = metadata.columns || [];
    const colTypes = metadata.column_types || {};
    
    cols.forEach(col => {
        const type = colTypes[col] || "unknown";
        if (type.includes("int") || type.includes("float")) numCount++;
        
        tableBody.querySelector("tbody").innerHTML += `
            <tr>
                <td><strong>${col}</strong></td>
                <td><code style="background:none; padding:0;">${type}</code></td>
                <td>100%</td>
                <td>-</td>
            </tr>
        `;
    });
    
    document.getElementById("profile-numeric").innerText = numCount;
}

function renderProfilePage(profileOutput) {
    const container = document.getElementById("profiler-tab");
    container.innerHTML = `
        <div class="profiler-layout">
            <div class="profile-results-container" style="display:block;">
                <div class="profile-header">
                    <h3>File Profiling Summary</h3>
                    <button class="action-btn" onclick="profileDataset()"><i class="fa-solid fa-rotate"></i> Recalculate Profile</button>
                </div>
                <div class="profile-stats-grid">
                    <div class="stat-box">
                        <span class="label">Total Records</span>
                        <span class="val">${profileOutput.stats_json.row_count || 1000}</span>
                    </div>
                    <div class="stat-box">
                        <span class="label">Features/Columns</span>
                        <span class="val">${Object.keys(profileOutput.columns_json).length}</span>
                    </div>
                    <div class="stat-box">
                        <span class="label">Outlying Outliers</span>
                        <span class="val">${Object.values(profileOutput.stats_json.outliers).reduce((a,b)=>a+b, 0)}</span>
                    </div>
                </div>
                <div class="profile-columns-table">
                    <h4>Column Quality Overview</h4>
                    <table class="dark-table">
                        <thead>
                            <tr>
                                <th>Column Name</th>
                                <th>Type</th>
                                <th>Null Values</th>
                                <th>Cardinality</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${Object.entries(profileOutput.columns_json).map(([col, type]) => {
                                const nulls = profileOutput.stats_json.missing_values[col] || 0;
                                const card = profileOutput.stats_json.cardinality[col] || 0;
                                return `
                                    <tr>
                                        <td><strong>${col}</strong></td>
                                        <td><code>${type}</code></td>
                                        <td>${nulls > 0 ? `<span style="color:var(--warning)">${nulls} nulls</span>` : '0'}</td>
                                        <td>${card}</td>
                                    </tr>
                                `;
                            }).join('')}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    `;
}

// ========== DOCUMENTATION (AUTHENTICATED) ==========

async function generateDocumentation() {
    const runId = document.getElementById("docs-run-id").value;
    const docType = document.getElementById("docs-profile-type").value;
    
    if (!runId) {
        alert("Please specify a valid Run ID from the History Log.");
        return;
    }
    
    const formData = new FormData();
    formData.append("run_id", runId);
    formData.append("doc_type", docType);
    formData.append("doc_format", "markdown");
    
    try {
        const response = await authFetch("/api/docs/generate", {
            method: "POST",
            body: formData
        });
        
        const data = await response.json();
        const docsContainer = document.getElementById("docs-output-rendered");
        docsContainer.innerHTML = marked.parse(data.content);
        docsContainer.dataset.rawMarkdown = data.content;
        
    } catch (e) {
        console.error(e);
        alert("Documentation build error.");
    }
}

// ========== HISTORY (AUTHENTICATED) ==========

async function loadHistory() {
    try {
        const response = await authFetch("/api/history");
        const data = await response.json();
        
        const tbody = document.getElementById("history-table-body").querySelector("tbody");
        tbody.innerHTML = "";
        
        data.forEach(run => {
            tbody.innerHTML += `
                <tr>
                    <td><code>${run.id}</code></td>
                    <td><span class="badge info">${run.agent}</span></td>
                    <td>${run.inputs.prompt || 'Batch Run'}</td>
                    <td>${new Date(run.created_at).toLocaleString()}</td>
                </tr>
            `;
        });
    } catch (e) {
        console.error(e);
    }
}

// ========== UI HELPERS ==========

function toggleExplanation() {
    const body = document.getElementById("explanation-body");
    const chevron = document.getElementById("explanation-chevron");
    
    if (body.style.display === "none") {
        body.style.display = "grid";
        chevron.className = "fa-solid fa-chevron-down";
    } else {
        body.style.display = "none";
        chevron.className = "fa-solid fa-chevron-up";
    }
}

function populateExplanations(exp) {
    if (!exp) return;
    document.getElementById("exp-why").innerText = exp.why || "No metrics mapped.";
    document.getElementById("exp-business").innerText = exp.business_logic || "No logic mapped.";
    document.getElementById("exp-opt").innerText = exp.optimization || "No parameters logged.";
    document.getElementById("exp-output").innerText = exp.expected_output || "No output preview mapped.";
}

// Copy Action
function copyText(elementId) {
    const el = document.getElementById(elementId);
    const text = el.dataset.rawMarkdown || el.innerText || el.value;
    navigator.clipboard.writeText(text);
    alert("Text copied to clipboard.");
}

// Download/Export Action
function exportFile(type, defaultFilename) {
    let content = "";
    if (type === "sql") content = document.getElementById("sql-output-code").innerText;
    else if (type === "etl") content = document.getElementById("etl-output-code").innerText;
    else if (type === "model") content = document.getElementById("model-mermaid-code").value;
    else if (type === "quality") content = document.getElementById("quality-output-code").innerText;
    else if (type === "dbt") content = document.getElementById("dbt-sql-code").innerText;
    else if (type === "docs") {
        const docsEl = document.getElementById("docs-output-rendered");
        content = docsEl.dataset.rawMarkdown || docsEl.innerText;
    }
    
    const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = defaultFilename;
    link.click();
    URL.revokeObjectURL(url);
}
