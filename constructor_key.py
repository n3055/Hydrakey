# base_node.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, List
import uvicorn

app = FastAPI()

# memory store: {group_id: {"threshold": int, "fragments": {node_id: fragment}}}
group_store: Dict[int, Dict] = {}

class FragmentRequest(BaseModel):
    node_id: str
    fragment: str   # the share/fragment this node sends
    threshold: int  # how many fragments needed to assemble (can be preset elsewhere)

@app.post("/submit-fragment/{group_id}")
def submit_fragment(group_id: int, req: FragmentRequest):
    """
    Receives a fragment from a leaf node for a specific group_id.
    Stores it until threshold is met.
    """
    # initialise if group not present
    if group_id not in group_store:
        group_store[group_id] = {
            "threshold": req.threshold,
            "fragments": {}
        }

    group_data = group_store[group_id]

    # If threshold already set for group, override only if not conflicting
    if "threshold" in group_data and group_data["threshold"] != req.threshold:
        raise HTTPException(status_code=400, detail="Threshold mismatch for group")

    # store fragment
    group_data["fragments"][req.node_id] = req.fragment
    fragments_count = len(group_data["fragments"])

    if fragments_count >= group_data["threshold"]:
        # You’d reconstruct the secret here. For now just concatenate fragments:
        assembled_key = "|".join(group_data["fragments"].values())
        # optionally clear after assembly
        # group_store.pop(group_id)
        return {
            "status": "assembled",
            "message": f"Threshold reached with {fragments_count} fragments.",
            "assembled_key": assembled_key,
            "fragments": group_data["fragments"]
        }

    return {
        "status": "waiting",
        "message": f"Stored fragment from {req.node_id}. "
                   f"{fragments_count}/{group_data['threshold']} collected.",
        "fragments_collected": fragments_count
    }

@app.get("/status/{group_id}")
def status(group_id: int):
    """
    Check how many fragments collected so far.
    """
    if group_id not in group_store:
        raise HTTPException(status_code=404, detail="Group not found")

    data = group_store[group_id]
    return {
        "threshold": data["threshold"],
        "fragments_collected": len(data["fragments"]),
        "fragments": list(data["fragments"].keys())
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)
