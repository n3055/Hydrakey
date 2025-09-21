import json, os
from typing import List, Tuple
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import requests
import asyncio
import httpx

app = FastAPI()

GROUPS_FILE = "B1.json"

def load_groups():
    if os.path.exists(GROUPS_FILE):
        with open(GROUPS_FILE, "r") as f:
            return json.load(f)
    else:
        raise FileNotFoundError(f"{GROUPS_FILE} not found")

# Usage
Groups = load_groups()

STORAGE_FILE = "saved_keys.json"

class SecretRequest(BaseModel):
    key_id: str
    secret_frag: List[Tuple[str, str]]
    same_group: bool
    x: int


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

@app.post("/send_base_frag")
def send_base_frag(req: SecretRequest):
    if len(req.secret_frag) != 3:
        raise HTTPException(status_code=403, detail="Bad request: length of the secret must be 3")

    keys_data = load_keys()

    if req.key_id in keys_data:
        raise HTTPException(status_code=403, detail="Key already present")

    group_index = 1 if req.same_group else 0
    group_nodes = Groups[group_index]

    for i in range(3):
        frag = req.secret_frag[i]
        r = requests.post(
            f"http://{group_nodes[i]}:8000/send_key_frag",
            json={"key_id": req.key_id, "secret_frag": frag}
        )
        if r.status_code != 200:
            raise HTTPException(status_code=502, detail="Failed to redistribute key frag")

    keys_data[req.key_id] = {
        "group": group_nodes,
        "x": req.x
    }
    save_keys(keys_data)
    return {"status": 200, "msg": "Key distributed successfully"}

@app.get("/get_base_frag/{key_id}")
async def get_base_frag(key_id: str):
    keys_data = load_keys()
    if key_id not in keys_data:
        raise HTTPException(status_code=403, detail="Bad request: invalid key id passed")

    record = keys_data[key_id]
    group_nodes = record["group"]

    async def fetch_fragment(node: str):
        try:
            async with httpx.AsyncClient(timeout=300.0) as client:
                r = await client.get(f"http://{node}:8000/get_key_frag/{key_id}")
                if r.status_code == 200:
                    data = r.json()
                    if data.get("approved") is True:
                        return data.get("fragment")
        except Exception:
            return None
        return None

    tasks = [fetch_fragment(node) for node in group_nodes]
    fragments = []
    for coro in asyncio.as_completed(tasks):
        frag = await coro
        if frag:
            fragments.append(frag)
        if len(fragments) >= 2:
            break

    if len(fragments) >= 2:
        return {"status": 200, "fragments": fragments,"x":record["x"]}

    raise HTTPException(status_code=502, detail="Reconstruction failed: not enough approved fragments")
