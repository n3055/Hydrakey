sudo apt install docker.io

sudo -i 

docker network create net1a
docker network create net1b
docker network create net1c

docker run -d --name hub1 \
  --network net1a \
  --network net1b \
  --network net1c \
  -p 8100:80 \
  tiangolo/uvicorn-gunicorn-fastapi:python3.11

docker run -d --name dev1 --network net1a tiangolo/uvicorn-gunicorn-fastapi:python3.11
docker run -d --name dev2 --network net1b tiangolo/uvicorn-gunicorn-fastapi:python3.11
docker run -d --name dev3 --network net1c tiangolo/uvicorn-gunicorn-fastapi:python3.11

