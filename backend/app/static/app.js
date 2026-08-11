// FinTrade AI Admin Dashboard Client Controller
document.addEventListener("DOMContentLoaded", () => {
    // 1. Auth Guard
    const token = localStorage.getItem("admin_token");
    if (!token && window.location.pathname !== "/login.html") {
        window.location.href = "/login.html";
        return;
    }

    // Logout handling
    const logoutBtn = document.getElementById("logout-btn");
    if (logoutBtn) {
        logoutBtn.addEventListener("click", () => {
            localStorage.removeItem("admin_token");
            window.location.href = "/login.html";
        });
    }

    // State Variables
    let selectedEventId = null;
    let activeArticleId = null;
    let researchData = null;

    // Elements
    const storiesContainer = document.getElementById("stories-container");
    const emptyState = document.getElementById("empty-state");
    const activeWorkspace = document.getElementById("active-workspace");
    
    // Filters
    const filterPeriod = document.getElementById("filter-period");
    const filterCategory = document.getElementById("filter-category");
    const filterRegion = document.getElementById("filter-region");
    const filterSource = document.getElementById("filter-source");

    // Fetch and render top stories
    async function loadStories() {
        try {
            const period = filterPeriod.value;
            const category = filterCategory.value;
            const region = filterRegion.value;
            const sourceId = filterSource ? filterSource.value : "";
            
            let url = `/api/news/top?period=${period}`;
            if (category) url += `&category=${category}`;
            if (region) url += `&region=${region}`;
            if (sourceId) url += `&source_id=${sourceId}`;
            
            const response = await fetch(url, {
                headers: { "Authorization": `Bearer ${token}` }
            });
            
            if (response.status === 401) {
                localStorage.removeItem("admin_token");
                window.location.href = "/login.html";
                return;
            }
            
            const stories = await response.json();
            renderStoriesList(stories);
        } catch (err) {
            console.error("Failed to load stories:", err);
            storiesContainer.innerHTML = `<div style="color: var(--accent-red); font-size:14px; padding:10px;">Failed to fetch stories from API.</div>`;
        }
    }

    // Render ranked events cards
    function renderStoriesList(stories) {
        storiesContainer.innerHTML = "";
        if (stories.length === 0) {
            storiesContainer.innerHTML = `<div style="color: var(--text-secondary); text-align:center; padding-top:20px; font-size:13px;">No events match filters.</div>`;
            return;
        }
        
        stories.forEach(ev => {
            const importanceClass = ev.importance_score >= 85 ? 'critical' : (ev.importance_score >= 50 ? 'medium' : 'low');
            const importanceLabel = ev.importance_score >= 85 ? 'CRITICAL' : (ev.importance_score >= 50 ? 'MEDIUM' : 'LOW');
            
            const card = document.createElement("div");
            card.className = `story-card ${selectedEventId === ev.event_id ? 'active' : ''}`;
            card.innerHTML = `
                <div class="story-header">
                    <span class="importance-pill ${importanceClass}">${importanceLabel} • ${ev.importance_score}</span>
                    <span class="source-count">${ev.source_count} sources</span>
                </div>
                <h4 class="story-title">${ev.title}</h4>
                <div class="story-meta">
                    <span>${ev.event_type}</span>
                    <span>${ev.company ? ev.company.ticker : ev.region}</span>
                </div>
            `;
            
            card.addEventListener("click", () => {
                // Remove active classes
                document.querySelectorAll(".story-card").forEach(c => c.classList.remove("active"));
                card.classList.add("active");
                selectEvent(ev.event_id);
            });
            storiesContainer.appendChild(card);
        });
    }

    // Event selection handling
    async function selectEvent(eventId) {
        selectedEventId = eventId;
        emptyState.style.display = "none";
        activeWorkspace.style.display = "flex";
        
        // Reset tabs to Research
        switchTab("tab-research");
        
        // Clear old editorial/article IDs
        activeArticleId = null;
        document.getElementById("editor-title").value = "";
        document.getElementById("editor-body").value = "";
        document.getElementById("editor-version-dropdown").innerHTML = '<option value="">Active (Version 1)</option>';
        document.getElementById("fact-check-tbody").innerHTML = '<tr><td colspan="3" style="text-align:center; color:var(--text-secondary);">No blog draft generated yet. Go to Research tab to build draft.</td></tr>';
        document.getElementById("btn-publish").style.display = "none";
        document.getElementById("btn-approve").style.display = "inline-block";
        document.getElementById("btn-reject").style.display = "inline-block";
        document.getElementById("article-status-text").textContent = "Draft";

        try {
            const response = await fetch(`/api/news/events/${eventId}/research`, {
                headers: { "Authorization": `Bearer ${token}` }
            });
            
            researchData = await response.json();
            renderResearchPane(researchData);
        } catch (err) {
            console.error("Failed to load research:", err);
        }
    }

    // Render Research Details
    function renderResearchPane(data) {
        document.getElementById("active-event-title").textContent = data.event.title;
        document.getElementById("active-event-meta").textContent = `${data.event.event_type} • Region: ${data.event.region} • Updated: ${new Date(data.event.latest_update_at).toLocaleTimeString()}`;
        
        // Data Gaps
        const gapsCard = document.getElementById("data-gaps-card");
        const gapsContainer = document.getElementById("data-gaps-container");
        if (data.data_gaps && data.data_gaps.length > 0) {
            gapsCard.style.display = "flex";
            gapsContainer.innerHTML = "<strong>Data Gaps Recorded:</strong><br>" + data.data_gaps.map(g => `• ${g}`).join("<br>");
        } else {
            gapsCard.style.display = "none";
        }
        
        // What Happened list
        const whatHappened = document.getElementById("research-what-happened");
        whatHappened.innerHTML = data.current_facts.length > 0 
            ? data.current_facts.map(f => `<li><strong>${f.metric}</strong>: ${f.value} <span style="font-size:11px;color:var(--text-secondary)">(${f.source})</span></li>`).join("")
            : "<li>No event facts parsed yet.</li>";
            
        // Comparable Events
        const comparables = document.getElementById("research-comparables");
        comparables.innerHTML = data.comparable_events.length > 0
            ? data.comparable_events.map(e => `<li><strong>${e.title}</strong> (${e.event_date}) - Sim score: ${e.similarity_score.toFixed(2)}</li>`).join("")
            : "<li>No comparable events found in vector database.</li>";
            
        // Official Disclosures
        const disclosures = document.getElementById("research-disclosures");
        disclosures.innerHTML = "";
        if (data.official_disclosures && data.official_disclosures.length > 0) {
            // Group by period/year
            data.official_disclosures.forEach(disc => {
                const box = document.createElement("div");
                box.className = "metric-box";
                box.innerHTML = `
                    <div class="metric-value">${disc.value}</div>
                    <div class="metric-label">${disc.metric} (${disc.period || 'Annual'})</div>
                    <div style="font-size: 9px; color: var(--text-secondary); margin-top:2px;">Source: ${disc.source}</div>
                `;
                disclosures.appendChild(box);
            });
        } else {
            disclosures.innerHTML = `<div style="grid-column: span 2; font-size:13px; color:var(--text-secondary)">No official company disclosures available.</div>`;
        }
        
        // Macro indicators
        const macro = document.getElementById("research-macro");
        macro.innerHTML = "";
        if (data.macro_context && data.macro_context.facts && data.macro_context.facts.length > 0) {
            data.macro_context.facts.forEach(f => {
                const row = document.createElement("div");
                row.className = "macro-box";
                row.innerHTML = `
                    <span><strong>${f.metric}</strong></span>
                    <span>${f.value} <span style="font-size:10px; color:var(--text-secondary);">(${f.source})</span></span>
                `;
                macro.appendChild(row);
            });
        } else {
            macro.innerHTML = `<div style="font-size:13px; color:var(--text-secondary)">No relevant macro-indicators seeded for this category.</div>`;
        }
        
        // Previous Coverage
        const previous = document.getElementById("research-previous");
        previous.innerHTML = data.previous_publications.length > 0
            ? data.previous_publications.map(p => `<li><strong>${p.title}</strong> (${p.status})</li>`).join("")
            : "<li>No previous FinTrade coverage found for this topic. Editorial angle is fresh!</li>";
            
        // Contributing source articles list
        const sourceArticles = document.getElementById("research-source-articles");
        if (sourceArticles) {
            sourceArticles.innerHTML = "";
            if (data.sources && data.sources.length > 0) {
                data.sources.forEach(src => {
                    const li = document.createElement("li");
                    const dateStr = src.published_at ? new Date(src.published_at).toLocaleDateString("en-IN", {
                        day: 'numeric',
                        month: 'short',
                        year: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit'
                    }) : "Date Unknown";
                    
                    li.innerHTML = `
                        <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:4px;">
                            <strong style="color:var(--text-primary); font-size:13.5px;">${src.title || 'Official Disclosure / Release'}</strong>
                            <span style="font-size:11px; background:rgba(30,144,255,0.1); color:#1e90ff; padding:2px 8px; border-radius:10px; font-weight:bold; white-space:nowrap; margin-left:8px;">
                                ${src.name}
                            </span>
                        </div>
                        <div style="display:flex; justify-content:space-between; align-items:center; font-size:11px; color:var(--text-secondary);">
                            <span>Published: ${dateStr}</span>
                            <a href="${src.url}" target="_blank" style="color:#1e90ff; text-decoration:none; display:inline-flex; align-items:center; gap:2px; font-weight:500;">
                                View Official Source ↗
                            </a>
                        </div>
                    `;
                    sourceArticles.appendChild(li);
                });
            } else {
                sourceArticles.innerHTML = "<li>No contributing source articles listed.</li>";
            }
        }
            
        // Render Stock Graph
        renderStockGraph(data.market_context);
    }

    // Dynamic SVG Stock Graph Renderer
    function renderStockGraph(market) {
        const container = document.getElementById("market-chart-container");
        container.innerHTML = "";
        
        if (!market || !market.prices || market.prices.length === 0) {
            container.innerHTML = `<div style="padding: 40px 0; font-size:13px; color:var(--text-secondary); text-align:center;">Market stock trend unavailable for this event.</div>`;
            return;
        }
        
        const prices = market.prices.map(p => typeof p === 'object' ? p.y : p);
        const width = 340;
        const height = 140;
        const padding = 20;
        
        // Find min/max values
        const minVal = Math.min(...prices);
        const maxVal = Math.max(...prices);
        const valRange = maxVal - minVal || 1.0;
        
        // Calculate points
        const points = prices.map((price, idx) => {
            const x = padding + (idx / (prices.length - 1)) * (width - 2 * padding);
            const y = height - padding - ((price - minVal) / valRange) * (height - 2 * padding);
            return `${x},${y}`;
        }).join(" ");
        
        container.innerHTML = `
            <svg class="svg-chart-container" viewBox="0 0 ${width} ${height}">
                <polyline class="chart-line" points="${points}"></polyline>
                <!-- Axis lines -->
                <line class="chart-axis" x1="${padding}" y1="${height - padding}" x2="${width - padding}" y2="${height - padding}"></line>
                <line class="chart-axis" x1="${padding}" y1="${padding}" x2="${padding}" y2="${height - padding}"></line>
                <!-- Labels -->
                <text class="chart-text" x="${padding + 4}" y="${padding + 10}">${maxVal.toFixed(2)}</text>
                <text class="chart-text" x="${padding + 4}" y="${height - padding - 4}">${minVal.toFixed(2)}</text>
                <text class="chart-text" x="${width / 2}" y="${height - 2}" text-anchor="middle">30-Day Trend (${market.ticker})</text>
            </svg>
        `;
    }

    // Tabs navigation
    document.querySelectorAll(".tab-btn").forEach(btn => {
        btn.addEventListener("click", () => {
            const targetPane = btn.getAttribute("data-tab");
            switchTab(targetPane);
        });
    });

    function switchTab(paneId) {
        document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
        document.querySelectorAll(".tab-pane").forEach(p => p.classList.remove("active"));
        
        const selectedBtn = document.querySelector(`.tab-btn[data-tab="${paneId}"]`);
        if (selectedBtn) selectedBtn.classList.add("active");
        
        const selectedPane = document.getElementById(paneId);
        if (selectedPane) selectedPane.classList.add("active");
    }

    // LangGraph Loading Spinner Steps Orchestrator
    const loadingOverlay = document.getElementById("loading-overlay");
    const triggerBtn = document.getElementById("btn-trigger-generation");
    const regenBtn = document.getElementById("btn-regenerate-draft");

    async function triggerDraftGeneration() {
        if (!selectedEventId) return;
        
        // Disable buttons & show loading
        triggerBtn.disabled = true;
        regenBtn.disabled = true;
        loadingOverlay.style.display = "flex";
        
        // Reset loader steps
        const steps = ["step-ingest", "step-analyze", "step-outline", "step-draft", "step-verify"];
        steps.forEach(sid => {
            const el = document.getElementById(sid);
            el.className = "loading-step";
        });
        
        // Sequence mock animations to show node changes
        let stepIdx = 0;
        const stepInterval = setInterval(() => {
            if (stepIdx < steps.length) {
                const el = document.getElementById(steps[stepIdx]);
                el.className = "loading-step active";
                if (stepIdx > 0) {
                    document.getElementById(steps[stepIdx - 1]).className = "loading-step completed";
                }
                stepIdx++;
            } else {
                clearInterval(stepInterval);
            }
        }, 1500);

        try {
            const response = await fetch(`/api/news/events/${selectedEventId}/blog`, {
                method: "POST",
                headers: { "Authorization": `Bearer ${token}` }
            });
            
            clearInterval(stepInterval);
            loadingOverlay.style.display = "none";
            triggerBtn.disabled = false;
            regenBtn.disabled = false;
            
            if (response.ok) {
                const data = await response.json();
                loadArticleWorkspace(data);
            } else {
                alert("Failed to generate blog draft.");
            }
        } catch (err) {
            clearInterval(stepInterval);
            loadingOverlay.style.display = "none";
            triggerBtn.disabled = false;
            regenBtn.disabled = false;
            console.error("Draft generation failed:", err);
            alert("Draft generation crashed.");
        }
    }

    triggerBtn.addEventListener("click", triggerDraftGeneration);
    regenBtn.addEventListener("click", triggerDraftGeneration);

    // Populates editor & checklists from LangGraph results
    function loadArticleWorkspace(data) {
        activeArticleId = data.published_article_id;
        
        // Set editorial editor inputs
        document.getElementById("editor-title").value = data.title || "";
        document.getElementById("editor-body").value = data.draft || "";
        
        // Set status
        updateStatusDisplay(data.quality_status);
        
        // Populate versions dropdown
        fetchVersionsList();
        
        // Populate claims check list
        renderFactChecklist(data.fact_checklist);
        
        // Switch view to editor
        switchTab("tab-editor");
    }

    function updateStatusDisplay(status) {
        const textEl = document.getElementById("article-status-text");
        const dotEl = document.getElementById("status-draft-dot");
        
        let label = "Draft";
        let color = "var(--text-secondary)";
        
        if (status === "passed") {
            label = "FACT CHECKED (Draft)";
            color = "var(--accent-green)";
            document.getElementById("btn-publish").style.display = "none";
            document.getElementById("btn-approve").style.display = "inline-block";
        } else if (status === "failed") {
            label = "COMPLIANCE GATES FAILED";
            color = "var(--accent-red)";
            document.getElementById("btn-approve").style.display = "none";
        } else if (status === "needs_review") {
            label = "UNVERIFIED CLAIMS (Review Required)";
            color = "var(--accent-gold)";
        } else if (status === "approved") {
            label = "APPROVED";
            color = "var(--accent-cyan)";
            document.getElementById("btn-approve").style.display = "none";
            document.getElementById("btn-reject").style.display = "none";
            document.getElementById("btn-publish").style.display = "inline-block";
        } else if (status === "published") {
            label = "PUBLISHED";
            color = "var(--accent-green)";
            document.getElementById("btn-approve").style.display = "none";
            document.getElementById("btn-reject").style.display = "none";
            document.getElementById("btn-publish").style.display = "none";
        }
        
        textEl.textContent = label;
        dotEl.style.backgroundColor = color;
        dotEl.style.boxShadow = `0 0 6px ${color}`;
    }

    // Fetch and populate article versions dropdown
    async function fetchVersionsList() {
        if (!activeArticleId) return;
        try {
            const dropdown = document.getElementById("editor-version-dropdown");
            const response = await fetch(`/api/admin/articles/${activeArticleId}/versions`, {
                headers: { "Authorization": `Bearer ${token}` }
            });
            const versions = await response.json();
            
            dropdown.innerHTML = "";
            versions.forEach((v, idx) => {
                const opt = document.createElement("option");
                opt.value = v.id;
                opt.textContent = `Version ${v.version} (${new Date(v.created_at).toLocaleTimeString()}) — ${v.status_snapshot}`;
                dropdown.appendChild(opt);
            });
            
            // Add onchange handler once
            dropdown.onchange = async () => {
                const selectedVerId = dropdown.value;
                if (!selectedVerId) return;
                restoreVersion(selectedVerId);
            };
        } catch (err) {
            console.error("Failed to load versions:", err);
        }
    }

    // Restore older draft content
    async function restoreVersion(versionId) {
        try {
            const response = await fetch(`/api/admin/articles/${activeArticleId}/versions/${versionId}/restore`, {
                method: "POST",
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (response.ok) {
                const artRes = await fetch(`/api/admin/articles/${activeArticleId}`, {
                    headers: { "Authorization": `Bearer ${token}` }
                });
                const art = await artRes.json();
                document.getElementById("editor-body").value = art.content;
                alert("Historical version restored to editor.");
                fetchVersionsList();
            }
        } catch (err) {
            console.error("Failed to restore version:", err);
        }
    }

    // Save changes
    document.getElementById("btn-save-draft").addEventListener("click", async () => {
        if (!activeArticleId) return;
        const title = document.getElementById("editor-title").value;
        const content = document.getElementById("editor-body").value;
        
        try {
            const response = await fetch(`/api/admin/articles/${activeArticleId}`, {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({ title, content })
            });
            
            if (response.ok) {
                alert("Changes saved. Created new version snapshot.");
                fetchVersionsList();
            } else {
                alert("Failed to save changes.");
            }
        } catch (err) {
            console.error("Save failed:", err);
        }
    });

    // Approve & Reject API calls
    document.getElementById("btn-approve").addEventListener("click", async () => {
        if (!activeArticleId) return;
        try {
            const response = await fetch(`/api/admin/articles/${activeArticleId}/approve`, {
                method: "POST",
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (response.ok) {
                updateStatusDisplay("approved");
                alert("Article approved successfully.");
            }
        } catch (err) {
            console.error("Approval failed:", err);
        }
    });

    document.getElementById("btn-reject").addEventListener("click", async () => {
        if (!activeArticleId) return;
        try {
            const response = await fetch(`/api/admin/articles/${activeArticleId}/reject`, {
                method: "POST",
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (response.ok) {
                updateStatusDisplay("rejected");
                alert("Article rejected.");
            }
        } catch (err) {
            console.error("Rejection failed:", err);
        }
    });

    // Publish to public website simulator
    document.getElementById("btn-publish").addEventListener("click", async () => {
        if (!activeArticleId) return;
        try {
            const response = await fetch(`/api/admin/articles/${activeArticleId}/publish`, {
                method: "POST",
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (response.ok) {
                const result = await response.json();
                updateStatusDisplay("published");
                alert(`Story published successfully!\nURL: ${result.url}`);
            }
        } catch (err) {
            console.error("Publishing failed:", err);
        }
    });

    // Render claims list table
    function renderFactChecklist(checklist) {
        const tbody = document.getElementById("fact-check-tbody");
        tbody.innerHTML = "";
        
        if (!checklist || checklist.length === 0) {
            tbody.innerHTML = '<tr><td colspan="3" style="text-align:center; color:var(--text-secondary)">No factual claims checked in this draft.</td></tr>';
            return;
        }
        
        checklist.forEach(item => {
            const row = document.createElement("tr");
            
            const badgeClass = item.supported ? 'verified' : 'unverified';
            const badgeText = item.supported ? '✓ Supported' : '⚠ Unsupported';
            
            let sourceHtml = "None";
            if (item.sources && item.sources.length > 0) {
                sourceHtml = item.sources.map(src => {
                    const cleanUrl = src.url && src.url.startsWith("http") ? src.url : "#";
                    return `
                        <div class="tooltip-container">
                            <span style="border-bottom: 1px dashed var(--accent-cyan);">${src.name}</span>
                            <div class="tooltip-text">
                                <strong>Provenance Source:</strong> ${src.name}<br>
                                <strong>Reference URL:</strong> <a href="${cleanUrl}" target="_blank" style="color:var(--accent-cyan)">${cleanUrl}</a><br>
                                <strong>Retrieved Timestamp:</strong> ${src.retrieved_at ? new Date(src.retrieved_at).toLocaleString() : 'N/A'}
                            </div>
                        </div>
                    `;
                }).join(", ");
            } else {
                sourceHtml = `<span style="color: var(--accent-red)">Factual gap check failed.</span>`;
            }
            
            row.innerHTML = `
                <td><strong>${item.claim}</strong></td>
                <td><span class="status-badge-inline ${badgeClass}">${badgeText}</span></td>
                <td>${sourceHtml}</td>
            `;
            tbody.appendChild(row);
        });
    }

    // Ingestion Sync Button
    const runPipelineBtn = document.getElementById("run-pipeline-btn");
    if (runPipelineBtn) {
        runPipelineBtn.addEventListener("click", async () => {
            runPipelineBtn.disabled = true;
            runPipelineBtn.textContent = "Syncing News...";
            
            try {
                const response = await fetch("/api/admin/pipeline/run", {
                    method: "POST",
                    headers: { "Authorization": `Bearer ${token}` }
                });
                
                if (response.ok) {
                    alert("News ingestion sync has been triggered in the background!\nIt takes 15-30 seconds to fetch, classify, and cluster news events.\nWe will automatically reload the lists in 15 seconds.");
                    
                    // Auto reload after 15 seconds
                    setTimeout(() => {
                        loadStories();
                        runPipelineBtn.disabled = false;
                        runPipelineBtn.textContent = "Sync News Ingestion";
                    }, 15000);
                } else {
                    const err = await response.json();
                    alert(`Sync failed: ${err.detail || 'Internal error'}`);
                    runPipelineBtn.disabled = false;
                    runPipelineBtn.textContent = "Sync News Ingestion";
                }
            } catch (err) {
                console.error("Sync failed:", err);
                alert("Network error sync failed.");
                runPipelineBtn.disabled = false;
                runPipelineBtn.textContent = "Sync News Ingestion";
            }
        });
    }

    // Load and populate sources dropdown list
    async function loadSourcesFilter() {
        if (!filterSource) return;
        try {
            const response = await fetch("/api/news/sources", {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (response.ok) {
                const sources = await response.json();
                filterSource.innerHTML = '<option value="">All Sources</option>';
                sources.forEach(src => {
                    const opt = document.createElement("option");
                    opt.value = src.id;
                    opt.textContent = `${src.name} (${src.source_type.toUpperCase()})`;
                    filterSource.appendChild(opt);
                });
            }
        } catch (err) {
            console.error("Failed to load sources for filter:", err);
        }
    }

    // Trigger filters updates
    filterPeriod.addEventListener("change", loadStories);
    filterCategory.addEventListener("change", loadStories);
    filterRegion.addEventListener("change", loadStories);
    if (filterSource) {
        filterSource.addEventListener("change", loadStories);
    }

    // Initial Load
    loadSourcesFilter();
    loadStories();
});
