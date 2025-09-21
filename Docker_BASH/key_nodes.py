import json, os
from typing import Tuple
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import asyncio

app = FastAPI()

STORAGE_FILE = "saved_keys.json"

class SecretRequest(BaseModel):
    key_id: str
    secret_frag: Tuple[str, str]

def load_keys():
    if os.path.exists(STORAGE_FILE):
        with open(STORAGE_FILE, "r") as f:
            data = f.read().strip()
            if not data:
                return {}         # treat empty file as empty dict
            return json.loads(data)
    return {}

def save_keys(data: dict):
    with open(STORAGE_FILE, "w") as f:
        json.dump(data, f, indent=4)

@app.post("/send_key_frag")
def send_key_frag(req: SecretRequest):
    keys_data = load_keys()

    if req.key_id in keys_data:   # key already exists
        raise HTTPException(status_code=403, detail="Bad request: fragment already stored!")

    keys_data[req.key_id] = req.secret_frag
    save_keys(keys_data)
    return {"status": 200, "msg": "Key saved successfully"}

approvals: dict[str, bool|None] = {}
import time
@app.get("/get_key_frag/{key_id}")
async def get_key_frag(key_id: str):
    keys_data = load_keys()
    if key_id not in keys_data:
        raise HTTPException(status_code=403, detail="Invalid key id")

    # mark pending approval
    approvals[key_id] = None
    # client can poll or you can block here using a loop
    start = time.time()
    while time.time() - start < 600:  # 5 min
        if approvals[key_id] is True:
            return {"approved": True, "fragment": keys_data[key_id]}
        elif approvals[key_id] is False:
            raise HTTPException(status_code=403, detail="Access denied")
        await asyncio.sleep(1)
    raise HTTPException(status_code=408, detail="Timed out waiting for approval")

@app.post("/approve/{key_id}")
def approve_key(key_id: str, approved: bool):
    approvals[key_id] = approved
    return {"status": "ok"}
