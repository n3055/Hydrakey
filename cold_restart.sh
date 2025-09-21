#!/bin/bash

# List of all containers
BASE_CONTAINERS=("B1" "B2" "B3" "B4" "B5")
CHILD_CONTAINERS=()
for i in {1..15}; do
    CHILD_CONTAINERS+=("C$i")
done

ALL_CONTAINERS=("${BASE_CONTAINERS[@]}" "${CHILD_CONTAINERS[@]}")

echo "Stopping all containers..."
for NAME in "${ALL_CONTAINERS[@]}"; do
    echo "Stopping $NAME..."
    docker stop "$NAME"
done

echo "Starting all containers..."
for NAME in "${ALL_CONTAINERS[@]}"; do
    echo "Starting $NAME..."
    docker start "$NAME"
done

echo "Cold restart completed!"
