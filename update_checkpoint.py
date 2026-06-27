#!/usr/bin/env python3
"""
Checkpoint Updater - Run after completing each task
Usage: python update_checkpoint.py "Task completed" "Next task" <progress_percent>
"""

import json
import sys
from datetime import datetime

CHECKPOINT_FILE = "m:/E-USAM/.progress/CURRENT_TASK.json"

def update_checkpoint(completed_task, next_task, progress_percent):
    # Read current checkpoint
    try:
        with open(CHECKPOINT_FILE, 'r') as f:
            data = json.load(f)
    except:
        data = {
            "session_id": "",
            "completed_in_session": [],
            "blockers": []
        }

    # Update fields
    data["last_updated"] = datetime.now().isoformat()
    data["progress_percent"] = int(progress_percent)
    data["next_task"] = next_task

    # Add to completed list
    if completed_task:
        if "completed_in_session" not in data:
            data["completed_in_session"] = []
        data["completed_in_session"].append(f"✅ {completed_task}")

    # Write back
    with open(CHECKPOINT_FILE, 'w') as f:
        json.dump(data, f, indent=2)

    print(f"✅ Checkpoint updated!")
    print(f"   Completed: {completed_task}")
    print(f"   Next: {next_task}")
    print(f"   Progress: {progress_percent}%")

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python update_checkpoint.py 'completed' 'next' <percent>")
        print('Example: python update_checkpoint.py "GamificationService complete" "Integrate gamification" 30')
        sys.exit(1)

    update_checkpoint(sys.argv[1], sys.argv[2], sys.argv[3])
