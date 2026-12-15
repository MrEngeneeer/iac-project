import socket

from fastapi import FastAPI

app = FastAPI(title="IaC Demo", version="1.0.0")


@app.get("/", summary="Узнать, какой экземпляр ответил")
def info() -> dict[str, str]:
    return {
        "service": app.title,
        "version": app.version,
        "hostname": socket.gethostname(),
    }


@app.get("/health", summary="Проверить работу API")
def health() -> dict[str, str]:
    return {"status": "ok"}
