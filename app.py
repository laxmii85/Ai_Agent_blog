# app.py
import os
import json
import shutil
import logging
from typing import Dict, Any
from fastapi import FastAPI, HTTPException, BackgroundTasks, Body
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from config import PENDING_DIR, OUTPUTS_DIR, CHARTS_DIR

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("FinanceNewsAgent.WebBackend")

app = FastAPI(title="Indian Finance News AI Blog Agent Dashboard")

QUEUE_FILE = os.path.join(PENDING_DIR, "queue.json")
ingesting = False

class DraftEditModel(BaseModel):
    content: str
    title: str = None

def load_queue() -> list:
    if not os.path.exists(QUEUE_FILE):
        return []
    try:
        with open(QUEUE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading review queue: {e}")
        return []

def save_queue(queue: list):
    try:
        os.makedirs(PENDING_DIR, exist_ok=True)
        with open(QUEUE_FILE, "w", encoding="utf-8") as f:
            json.dump(queue, f, indent=2)
    except Exception as e:
        logger.error(f"Error saving review queue: {e}")

def run_ingestion_task():
    global ingesting
    logger.info("Background ingestion task started...")
    try:
        from main import run as run_pipeline
        run_pipeline(force_all=True)
        logger.info("Background ingestion task completed successfully.")
    except Exception as e:
        logger.error(f"Background ingestion task failed: {e}")
    finally:
        ingesting = False

# Ensure outputs directories exist
os.makedirs(PENDING_DIR, exist_ok=True)
os.makedirs(OUTPUTS_DIR, exist_ok=True)
os.makedirs(CHARTS_DIR, exist_ok=True)

# ----------------- REST API Endpoints -----------------

@app.get("/api/queue")
def get_queue():
    """
    Returns the review queue.
    """
    return load_queue()

@app.get("/api/draft/{index}")
def get_draft(index: int):
    """
    Retrieves the raw markdown content and metadata of a specific draft.
    """
    queue = load_queue()
    if index < 0 or index >= len(queue):
        raise HTTPException(status_code=404, detail="Draft not found in queue.")
        
    entry = queue[index]
    filename = entry["filename"]
    
    if not os.path.exists(filename):
        raise HTTPException(status_code=404, detail=f"Draft file not found on disk: {filename}")
        
    try:
        with open(filename, "r", encoding="utf-8") as f:
            content = f.read()
        return {
            "index": index,
            "metadata": entry,
            "content": content
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading draft: {str(e)}")

@app.put("/api/draft/{index}")
def update_draft(index: int, payload: DraftEditModel):
    """
    Saves edited markdown content back to the pending draft file.
    """
    queue = load_queue()
    if index < 0 or index >= len(queue):
        raise HTTPException(status_code=404, detail="Draft not found in queue.")
        
    entry = queue[index]
    filename = entry["filename"]
    
    if not os.path.exists(filename):
        raise HTTPException(status_code=404, detail=f"Draft file not found on disk: {filename}")
        
    try:
        with open(filename, "w", encoding="utf-8") as f:
            f.write(payload.content)
            
        # If a new title is provided, update in metadata queue
        if payload.title:
            entry["title"] = payload.title
            save_queue(queue)
            
        logger.info(f"Updated draft file: {filename}")
        return {"status": "success", "message": "Draft saved successfully."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error writing draft: {str(e)}")

@app.post("/api/draft/{index}/approve")
def approve_draft(index: int):
    """
    Approves a draft: moves file to outputs, updates image reference paths, sets status.
    """
    queue = load_queue()
    if index < 0 or index >= len(queue):
        raise HTTPException(status_code=404, detail="Draft not found in queue.")
        
    entry = queue[index]
    if entry["status"] != "pending":
        raise HTTPException(status_code=400, detail=f"Draft is already {entry['status']}")
        
    filename = entry["filename"]
    if not os.path.exists(filename):
        raise HTTPException(status_code=404, detail=f"Source draft file not found: {filename}")
        
    basename = os.path.basename(filename)
    published_filename = os.path.join(OUTPUTS_DIR, basename)
    
    try:
        # Read draft and rewrite relative paths: ../outputs/charts/ -> charts/
        with open(filename, "r", encoding="utf-8") as f:
            content = f.read()
            
        adjusted_content = content.replace("../outputs/charts/", "charts/")
        
        with open(published_filename, "w", encoding="utf-8") as f:
            f.write(adjusted_content)
            
        # Delete original draft
        os.remove(filename)
        
        # Update queue metadata
        entry["status"] = "approved"
        entry["published_filename"] = published_filename
        save_queue(queue)
        
        logger.info(f"Published draft: {published_filename}")
        return {
            "status": "success", 
            "message": "Draft approved and published.", 
            "published_path": published_filename
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to approve draft: {str(e)}")

@app.post("/api/draft/{index}/reject")
def reject_draft(index: int):
    """
    Rejects a draft: deletes the file, sets status to rejected.
    """
    queue = load_queue()
    if index < 0 or index >= len(queue):
        raise HTTPException(status_code=404, detail="Draft not found in queue.")
        
    entry = queue[index]
    if entry["status"] != "pending":
        raise HTTPException(status_code=400, detail=f"Draft is already {entry['status']}")
        
    filename = entry["filename"]
    try:
        if os.path.exists(filename):
            os.remove(filename)
            
        entry["status"] = "rejected"
        save_queue(queue)
        
        logger.info(f"Rejected draft: {filename}")
        return {"status": "success", "message": "Draft rejected and file removed."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to reject draft: {str(e)}")

@app.post("/api/ingest")
def trigger_ingest(background_tasks: BackgroundTasks):
    """
    Triggers a background ingestion run of the main pipeline.
    """
    global ingesting
    if ingesting:
        return {"status": "already_running", "message": "Ingestion is currently running."}
        
    ingesting = True
    background_tasks.add_task(run_ingestion_task)
    return {"status": "started", "message": "Ingestion task initiated in the background."}

@app.get("/api/ingest/status")
def get_ingest_status():
    """
    Returns the status of background ingestion.
    """
    return {"ingesting": ingesting}

@app.get("/api/published")
def get_published_blogs():
    """
    Retrieves all approved/published blog posts.
    """
    queue = load_queue()
    published = [entry for entry in queue if entry["status"] == "approved"]
    
    results = []
    for entry in published:
        path = entry.get("published_filename")
        if path and os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
                results.append({
                    "title": entry["title"],
                    "filename": path,
                    "content": content
                })
            except Exception as e:
                logger.error(f"Error reading published blog {path}: {e}")
                
    return results

# Serve published blog static folder (including outputs/charts/)
app.mount("/outputs", StaticFiles(directory="outputs"), name="outputs")

# Serve UI files
@app.get("/")
def serve_index():
    return FileResponse("static/index.html")

# Serve all other static assets (style.css, app.js)
app.mount("/static", StaticFiles(directory="static"), name="static")

if __name__ == "__main__":
    import uvicorn
    # Run the FastAPI server using uvicorn on localhost:8000
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
