#!/bin/bash

# --- Step 1: Create networks C1..C15 ---
for i in {1..15}; do
    NET_NAME="C$i"
    if ! docker network ls --format '{{.Name}}' | grep -q "^${NET_NAME}$"; then
        docker network create "$NET_NAME"
        echo "Created network $NET_NAME"
    else
        echo "Network $NET_NAME already exists"
    fi
done

# --- Step 2: Run B1..B5 containers and attach to specified networks ---
declare -A CONTAINER_NETS
CONTAINER_NETS[B1]="C1 C2 C3 C4 C7"
CONTAINER_NETS[B2]="C7 C8 C9 C1 C10"
CONTAINER_NETS[B3]="C4 C5 C6 C3 C15"
CONTAINER_NETS[B4]="C13 C14 C15 C12 C6"
CONTAINER_NETS[B5]="C10 C11 C12 C9 C13"

BASE_PORT_B=8100


for idx in {1..5}; do
    NAME="B$idx"
    PORT=$((BASE_PORT_B + idx - 1))
    NETS=(${CONTAINER_NETS[$NAME]})

    echo "Starting container $NAME on port $PORT..."

    # Run container with first network and start uvicorn explicitly
    docker run -d --name "$NAME" --network "${NETS[0]}" -p "$PORT:8000" \
        tiangolo/uvicorn-gunicorn-fastapi:python3.11 uvicorn main:app --host 0.0.0.0 --port 8000

    # Attach remaining networks
    for NET in "${NETS[@]:1}"; do
        docker network connect "$NET" "$NAME"
    done
    docker cp "$(pwd)/Groups/B$idx.json" "$NAME":/app/B$idx.json
    docker cp "$(pwd)/saved_keys.json" "$NAME":/app/saved_keys.json
    docker cp "$(pwd)/B$idx.py" "$NAME":/app/main.py
    docker exec -it $NAME pip install requests httpx
done

# --- Step 3: Run C1..C15 containers connected to their own network ---
for i in {1..15}; do
    NAME="C$i"
    NET="C$i"

    echo "Starting container $NAME "

    docker run -d --name "$NAME" --network "$NET" \
        tiangolo/uvicorn-gunicorn-fastapi:python3.11 uvicorn main:app --host 0.0.0.0 --port 8000
    docker cp "$(pwd)/saved_keys.json" "$NAME":/app/saved_keys.json
    docker cp "$(pwd)/key_nodes.py" "$NAME":/app/main.py
done

echo "All Base and Children containers started and JSONs copied!"
