# review/queue.py
import json
import os
import logging
from config import PENDING_DIR

logger = logging.getLogger("FinanceNewsAgent.ReviewQueue")
QUEUE_FILE = os.path.join(PENDING_DIR, "queue.json")

def add_to_review_queue(filename, title, fact_check_result):
    """
    Adds a generated draft to the queue file pending human approval.
    """
    os.makedirs(PENDING_DIR, exist_ok=True)
    entry = {
        "filename": filename,
        "title": title,
        "fact_check": fact_check_result,
        "status": "pending"
    }
    
    queue = []
    if os.path.exists(QUEUE_FILE):
        try:
            with open(QUEUE_FILE, "r", encoding="utf-8") as f:
                queue = json.load(f)
        except Exception as e:
            logger.warning(f"Could not load review queue {QUEUE_FILE} ({e}). Creating a new queue.")
            queue = []
            
    # Append the new entry
    queue.append(entry)
    
    try:
        with open(QUEUE_FILE, "w", encoding="utf-8") as f:
            json.dump(queue, f, indent=2)
        logger.info(f"Draft '{title}' added to review queue.")
    except Exception as e:
        logger.error(f"Failed to write review queue to {QUEUE_FILE}: {e}")
