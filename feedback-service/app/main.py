from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

from .lotus import LotusEngine
from .tags import TAG_LIBRARY

app = FastAPI()
lotus = LotusEngine()


class FeedbackPayload(BaseModel):
    target_id: str
    role: Literal["driver", "rider"]
    text: str


@app.get("/")
def root():
    return {
        "system": "Project Lotus Profiler",
        "tags_loaded": len(set(TAG_LIBRARY.values())),
    }


@app.post("/profiler/ingest")
def ingest_feedback(payload: FeedbackPayload):
    return lotus.process_feedback(payload.target_id, payload.role, payload.text)


@app.get("/profiler/{role}/{target_id}")
def get_profile(role: Literal["driver", "rider"], target_id: str):
    return lotus.db.get(role, {}).get(target_id, {"tags": {}})
