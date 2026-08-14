// static/app.js

// State variables
let activeTab = "pending"; // "pending" or "published"
let queue = [];
let published = [];
let selectedIndex = null;
let isEditing = false;
let ingestPollingInterval = null;

// DOM Elements
const statPending = document.getElementById("stat-pending");
const statApproved = document.getElementById("stat-approved");
const statRejected = document.getElementById("stat-rejected");

const btnIngest = document.getElementById("btn-ingest");
const ingestSpinner = document.getElementById("ingest-spinner");
const ingestIcon = document.getElementById("ingest-icon");
const ingestBtnText = document.getElementById("ingest-btn-text");

const tabPending = document.getElementById("tab-pending");
const tabPublished = document.getElementById("tab-published");

const listLoader = document.getElementById("list-loader");
const listEmpty = document.getElementById("list-empty");
const sidebarList = document.getElementById("sidebar-list");

const bodyEmpty = document.getElementById("body-empty");
const articleWorkspace = document.getElementById("article-workspace");

const articleStatusBadge = document.getElementById("article-status-badge");
const btnEdit = document.getElementById("btn-edit");
const btnSave = document.getElementById("btn-save");
const btnApprove = document.getElementById("btn-approve");
const btnReject = document.getElementById("btn-reject");
const actionDivider = document.getElementById("action-divider");

const complianceBanner = document.getElementById("compliance-banner");
const complianceIssuesList = document.getElementById("compliance-issues-list");

const titleEditorContainer = document.getElementById("title-editor-container");
const inputEditTitle = document.getElementById("input-edit-title");
const articleReaderView = document.getElementById("article-reader-view");
const articleEditorView = document.getElementById("article-editor-view");
const textareaDraftEditor = document.getElementById("textarea-draft-editor");

const toastNotification = document.getElementById("toast-notification");
const toastMessage = document.getElementById("toast-message");

// Initialize application
document.addEventListener("DOMContentLoaded", () => {
    setupEventListeners();
    fetchQueue();
    checkIngestStatus();
    // Start periodic check for ingestion status every 5 seconds
    ingestPollingInterval = setInterval(checkIngestStatus, 5000);
});

// Setup event handlers
function setupEventListeners() {
    // Ingestion controls
    btnIngest.addEventListener("click", triggerIngestion);
    
    // Tab switching
    tabPending.addEventListener("click", () => switchTab("pending"));
    tabPublished.addEventListener("click", () => switchTab("published"));
    
    // Action buttons
    btnEdit.addEventListener("click", toggleEditMode);
    btnSave.addEventListener("click", saveDraftChanges);
    btnApprove.addEventListener("click", approveArticle);
    btnReject.addEventListener("click", rejectArticle);
}

// Show Toast Alert
function showToast(message) {
    toastMessage.textContent = message;
    toastNotification.classList.remove("hidden");
    setTimeout(() => {
        toastNotification.classList.add("hidden");
    }, 3500);
}

// Switch tabs: Pending Queue vs Published Blogs
function switchTab(tab) {
    if (tab === activeTab) return;
    activeTab = tab;
    selectedIndex = null;
    isEditing = false;
    
    if (tab === "pending") {
        tabPending.classList.add("active");
        tabPublished.classList.remove("active");
        fetchQueue();
    } else {
        tabPending.classList.remove("active");
        tabPublished.classList.add("active");
        fetchPublished();
    }
    
    resetWorkspace();
}

// Reset right pane view
function resetWorkspace() {
    bodyEmpty.classList.remove("hidden");
    articleWorkspace.classList.add("hidden");
    isEditing = false;
    btnEdit.classList.remove("hidden");
    btnSave.classList.add("hidden");
    titleEditorContainer.classList.add("hidden");
    articleReaderView.classList.remove("hidden");
    articleEditorView.classList.add("hidden");
}

// Fetch Pending Queue data
async function fetchQueue() {
    listLoader.classList.remove("hidden");
    sidebarList.innerHTML = "";
    
    try {
        const resp = await fetch("/api/queue");
        queue = await resp.json();
        renderSidebarList();
        updateStats();
    } catch (e) {
        logger.error("Failed to load queue:", e);
        showToast("Error loading review queue.");
    } finally {
        listLoader.classList.add("hidden");
    }
}

// Fetch Published Blogs data
async function fetchPublished() {
    listLoader.classList.remove("hidden");
    sidebarList.innerHTML = "";
    
    try {
        const resp = await fetch("/api/published");
        published = await resp.json();
        renderSidebarList();
    } catch (e) {
        console.error("Failed to load published blogs:", e);
        showToast("Error loading published blogs.");
    } finally {
        listLoader.classList.add("hidden");
    }
}

// Update stats header values
function updateStats() {
    const pendingCount = queue.filter(item => item.status === "pending").length;
    const approvedCount = queue.filter(item => item.status === "approved").length;
    const rejectedCount = queue.filter(item => item.status === "rejected").length;
    
    statPending.textContent = pendingCount;
    statApproved.textContent = approvedCount;
    statRejected.textContent = rejectedCount;
}

// Render Sidebar List Items
function renderSidebarList() {
    const items = activeTab === "pending" 
        ? queue.filter(item => item.status === "pending") 
        : published;
        
    if (items.length === 0) {
        listEmpty.classList.remove("hidden");
        sidebarList.classList.add("hidden");
        return;
    }
    
    listEmpty.classList.add("hidden");
    sidebarList.classList.remove("hidden");
    
    // Build list elements
    sidebarList.innerHTML = items.map((item, localIdx) => {
        // Map back to the original index in the queue array for pending items
        const globalIdx = activeTab === "pending" 
            ? queue.indexOf(item) 
            : localIdx;
            
        const isSelected = selectedIndex === globalIdx;
        let badgeHtml = "";
        
        if (activeTab === "pending") {
            const fc = item.fact_check || {};
            const isOk = (typeof fc === 'object') ? fc.ok !== false : true;
            badgeHtml = isOk 
                ? `<span class="badge badge-ok">Grounded</span>`
                : `<span class="badge badge-warning">Warning</span>`;
        } else {
            badgeHtml = `<span class="badge badge-published">Published</span>`;
        }
        
        return `
            <li class="list-item ${isSelected ? 'selected' : ''}" onclick="selectArticle(${globalIdx})">
                <div class="list-item-title">${item.title}</div>
                <div class="list-item-meta">
                    <span class="list-item-source">${activeTab === "pending" ? (item.source || "News") : "Outputs"}</span>
                    ${badgeHtml}
                </div>
            </li>
        `;
    }).join("");
}

// Handle Article Selection
async function selectArticle(index) {
    selectedIndex = index;
    isEditing = false;
    
    // Highlight item
    renderSidebarList();
    
    bodyEmpty.classList.add("hidden");
    articleWorkspace.classList.remove("hidden");
    
    if (activeTab === "pending") {
        btnEdit.classList.remove("hidden");
        btnApprove.classList.remove("hidden");
        btnReject.classList.remove("hidden");
        actionDivider.classList.remove("hidden");
        btnSave.classList.add("hidden");
        titleEditorContainer.classList.add("hidden");
        articleReaderView.classList.remove("hidden");
        articleEditorView.classList.add("hidden");
        
        await loadDraftDetails(index);
    } else {
        // Hide review actions for published posts
        btnEdit.classList.add("hidden");
        btnSave.classList.add("hidden");
        btnApprove.classList.add("hidden");
        btnReject.classList.add("hidden");
        actionDivider.classList.add("hidden");
        complianceBanner.classList.add("hidden");
        titleEditorContainer.classList.add("hidden");
        
        articleReaderView.classList.remove("hidden");
        articleEditorView.classList.add("hidden");
        
        loadPublishedDetails(index);
    }
}

// Load Details for a Pending Draft
async function loadDraftDetails(index) {
    try {
        const resp = await fetch(`/api/draft/${index}`);
        if (!resp.ok) throw new Error("Failed to fetch draft details.");
        
        const data = await resp.json();
        
        articleStatusBadge.textContent = "Pending Draft";
        articleStatusBadge.className = "article-badge";
        
        // Render Markdown content
        articleReaderView.innerHTML = marked.parse(data.content);
        textareaDraftEditor.value = data.content;
        inputEditTitle.value = data.metadata.title;
        
        // Show/hide compliance warning banner
        const fc = data.metadata.fact_check || {};
        if (typeof fc === 'object' && fc.ok === false) {
            complianceBanner.classList.remove("hidden");
            complianceIssuesList.innerHTML = fc.issues.map(issue => `<li>${issue}</li>`).join("");
        } else {
            complianceBanner.classList.add("hidden");
        }
    } catch (e) {
        console.error(e);
        showToast("Error loading draft details.");
    }
}

// Load Details for a Published Blog
function loadPublishedDetails(index) {
    const blog = published[index];
    articleStatusBadge.textContent = "Published Blog";
    articleStatusBadge.className = "article-badge badge-published";
    
    // Renders the published markdown
    articleReaderView.innerHTML = marked.parse(blog.content);
}

// Toggle Edit Mode in Draft Review
function toggleEditMode() {
    isEditing = !isEditing;
    
    if (isEditing) {
        btnEdit.classList.add("hidden");
        btnSave.classList.remove("hidden");
        btnApprove.classList.add("hidden");
        btnReject.classList.add("hidden");
        complianceBanner.classList.add("hidden"); // Hide warnings in edit mode
        
        titleEditorContainer.classList.remove("hidden");
        articleReaderView.classList.add("hidden");
        articleEditorView.classList.remove("hidden");
    } else {
        btnEdit.classList.remove("hidden");
        btnSave.classList.add("hidden");
        btnApprove.classList.remove("hidden");
        btnReject.classList.remove("hidden");
        
        titleEditorContainer.classList.add("hidden");
        articleReaderView.classList.remove("hidden");
        articleEditorView.classList.add("hidden");
        
        loadDraftDetails(selectedIndex);
    }
}

// Save Edited Draft Changes back to disk
async function saveDraftChanges() {
    const updatedContent = textareaDraftEditor.value;
    const updatedTitle = inputEditTitle.value;
    
    try {
        const resp = await fetch(`/api/draft/${selectedIndex}`, {
            method: "PUT",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                content: updatedContent,
                title: updatedTitle
            })
        });
        
        if (!resp.ok) throw new Error("Save request failed.");
        
        showToast("Draft changes saved successfully.");
        
        // Reload list and details
        await fetchQueue();
        toggleEditMode(); // Exit edit mode
    } catch (e) {
        console.error(e);
        showToast("Failed to save changes.");
    }
}

// Approve & Publish Article
async function approveArticle() {
    if (selectedIndex === null) return;
    
    if (!confirm("Are you sure you want to approve and publish this article?")) return;
    
    try {
        const resp = await fetch(`/api/draft/${selectedIndex}/approve`, {
            method: "POST"
        });
        
        if (!resp.ok) throw new Error("Approval request failed.");
        
        showToast("Article successfully approved and published!");
        
        // Reset view and reload
        resetWorkspace();
        fetchQueue();
    } catch (e) {
        console.error(e);
        showToast("Failed to approve article.");
    }
}

// Reject Article
async function rejectArticle() {
    if (selectedIndex === null) return;
    
    if (!confirm("Are you sure you want to reject this draft? It will be deleted from pending drafts.")) return;
    
    try {
        const resp = await fetch(`/api/draft/${selectedIndex}/reject`, {
            method: "POST"
        });
        
        if (!resp.ok) throw new Error("Rejection request failed.");
        
        showToast("Draft rejected and deleted.");
        
        resetWorkspace();
        fetchQueue();
    } catch (e) {
        console.error(e);
        showToast("Failed to reject draft.");
    }
}

// Trigger News Ingestion Pipeline
async function triggerIngestion() {
    btnIngest.disabled = true;
    
    try {
        const resp = await fetch("/api/ingest", { method: "POST" });
        const data = await resp.json();
        
        if (data.status === "started") {
            showToast("Ingestion run triggered. Running in background...");
            setIngestRunningUI(true);
        } else {
            showToast("Ingestion is already running.");
        }
    } catch (e) {
        console.error(e);
        showToast("Failed to trigger news ingestion.");
        btnIngest.disabled = false;
    }
}

// Check Ingestion Status (polling)
async function checkIngestStatus() {
    try {
        const resp = await fetch("/api/ingest/status");
        const data = await resp.json();
        
        if (data.ingesting) {
            setIngestRunningUI(true);
        } else {
            // If it was running and just stopped, refresh data
            const wasRunning = btnIngest.disabled && ingestBtnText.textContent === "Ingesting News...";
            setIngestRunningUI(false);
            if (wasRunning) {
                showToast("Background news ingestion complete!");
                if (activeTab === "pending") {
                    fetchQueue();
                }
            }
        }
    } catch (e) {
        console.error("Error checking ingest status:", e);
    }
}

// Toggle UI Elements between running/idle ingestion
function setIngestRunningUI(isRunning) {
    if (isRunning) {
        btnIngest.disabled = true;
        ingestSpinner.classList.remove("hidden");
        ingestIcon.classList.add("hidden");
        ingestBtnText.textContent = "Ingesting News...";
        btnIngest.classList.remove("btn-glow");
    } else {
        btnIngest.disabled = false;
        ingestSpinner.classList.add("hidden");
        ingestIcon.classList.remove("hidden");
        ingestBtnText.textContent = "Ingest News";
        btnIngest.classList.add("btn-glow");
    }
}
