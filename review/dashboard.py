# review/dashboard.py
import os
import json
import sys
import shutil

# Reconfigure standard output to support unicode characters like ₹ on Windows
if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# Add the project root directory to the python path to resolve config
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import PENDING_DIR, OUTPUTS_DIR, CHARTS_DIR

QUEUE_FILE = os.path.join(PENDING_DIR, "queue.json")

def load_queue():
    if not os.path.exists(QUEUE_FILE):
        return []
    try:
        with open(QUEUE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading queue: {e}")
        return []

def save_queue(queue):
    try:
        with open(QUEUE_FILE, "w", encoding="utf-8") as f:
            json.dump(queue, f, indent=2)
    except Exception as e:
        print(f"Error saving queue: {e}")

def print_help():
    print("Indian Finance News Blog Agent - Review Dashboard CLI")
    print("Usage:")
    print("  python review/dashboard.py list           - List all pending drafts")
    print("  python review/dashboard.py view <index>   - View contents of a draft")
    print("  python review/dashboard.py approve <index> - Approve and publish a draft")
    print("  python review/dashboard.py reject <index>  - Reject a draft")

def list_drafts():
    queue = load_queue()
    pending = [entry for entry in queue if entry["status"] == "pending"]
    
    if not pending:
        print("\nNo pending drafts in the review queue.\n")
        return
        
    print(f"\n--- Pending Review Queue ({len(pending)} articles) ---")
    # We display their actual index in the global queue list for easy reference
    for idx, entry in enumerate(queue):
        if entry["status"] == "pending":
            fact_check = entry.get("fact_check", {})
            fc_status = "OK"
            if isinstance(fact_check, dict):
                if not fact_check.get("ok", True):
                    fc_status = f"WARNING ({', '.join(fact_check.get('issues', []))})"
            elif isinstance(fact_check, str):
                fc_status = fact_check
                
            print(f"[{idx}] {entry['title']}")
            print(f"    File: {entry['filename']}")
            print(f"    Fact Check: {fc_status}")
            print("-" * 50)
    print()

def view_draft(index):
    queue = load_queue()
    if index < 0 or index >= len(queue):
        print("Invalid index.")
        return
        
    entry = queue[index]
    filename = entry["filename"]
    
    if not os.path.exists(filename):
        print(f"File not found: {filename}")
        return
        
    print(f"\n==========================================")
    print(f"TITLE: {entry['title']}")
    print(f"FILE: {filename}")
    print(f"STATUS: {entry['status']}")
    print(f"==========================================\n")
    
    with open(filename, "r", encoding="utf-8") as f:
        print(f.read())
        
    print(f"\n==========================================\n")

def approve_draft(index):
    queue = load_queue()
    if index < 0 or index >= len(queue):
        print("Invalid index.")
        return
        
    entry = queue[index]
    if entry["status"] != "pending":
        print(f"Draft is already {entry['status']}.")
        return
        
    filename = entry["filename"]
    if not os.path.exists(filename):
        print(f"Source file not found: {filename}")
        return
        
    os.makedirs(OUTPUTS_DIR, exist_ok=True)
    basename = os.path.basename(filename)
    published_filename = os.path.join(OUTPUTS_DIR, basename)
    
    try:
        # Move file to outputs
        # Before moving, adjust chart paths: ../outputs/charts/ -> charts/
        with open(filename, "r", encoding="utf-8") as f:
            content = f.read()
            
        adjusted_content = content.replace("../outputs/charts/", "charts/")
        
        with open(published_filename, "w", encoding="utf-8") as f:
            f.write(adjusted_content)
            
        # Delete original draft
        os.remove(filename)
        
        # Update queue state
        entry["status"] = "approved"
        entry["published_filename"] = published_filename
        save_queue(queue)
        
        print(f"\nSuccessfully approved! Draft published to: {published_filename}\n")
    except Exception as e:
        print(f"Failed to approve draft: {e}")

def reject_draft(index):
    queue = load_queue()
    if index < 0 or index >= len(queue):
        print("Invalid index.")
        return
        
    entry = queue[index]
    if entry["status"] != "pending":
        print(f"Draft is already {entry['status']}.")
        return
        
    filename = entry["filename"]
    try:
        if os.path.exists(filename):
            os.remove(filename)
        entry["status"] = "rejected"
        save_queue(queue)
        print(f"\nDraft rejected and removed from pending.\n")
    except Exception as e:
        print(f"Failed to reject draft: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print_help()
        sys.exit(0)
        
    cmd = sys.argv[1].lower()
    
    if cmd == "list":
        list_drafts()
    elif cmd == "view":
        if len(sys.argv) < 3:
            print("Please specify a draft index to view.")
            sys.exit(1)
        view_draft(int(sys.argv[2]))
    elif cmd == "approve":
        if len(sys.argv) < 3:
            print("Please specify a draft index to approve.")
            sys.exit(1)
        approve_draft(int(sys.argv[2]))
    elif cmd == "reject":
        if len(sys.argv) < 3:
            print("Please specify a draft index to reject.")
            sys.exit(1)
        reject_draft(int(sys.argv[2]))
    else:
        print_help()
