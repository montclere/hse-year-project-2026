"""Локальная замена двух ответов AITunnel для Docker Compose."""

import json

from fastapi import FastAPI, Request

app = FastAPI()


@app.post("/v1/chat/completions")
async def complete(request: Request):
    body = await request.json()
    payload = json.loads(body["messages"][-1]["content"])
    if "documents" in payload:
        (doc,) = payload["documents"]
        assert doc["version"] == payload["rules_version"]
        result = {"status": "answered", "answer": "Ответ", "citations": [doc["chunk_id"]]}
    else:
        result = {"query": "Counterspell"}
    message = {"role": "assistant", "content": json.dumps(result)}
    return {
        "id": "test",
        "object": "chat.completion",
        "created": 1,
        "model": body["model"],
        "choices": [{"index": 0, "finish_reason": "stop", "message": message}],
    }
