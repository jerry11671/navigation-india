import json
import httpx
import os
import asyncio
import math
from datetime import datetime

import aiofiles

MEMORY_FILE = "dispatcher_memory.json"
LOTUS_URL = os.getenv("LOTUS_URL", "http://localhost:8004")


class Cortex:
    def __init__(self):
        # In-memory cache to prevent blocking reads
        self.memory_cache = self._load_memory_sync()

    def _load_memory_sync(self):
        if not os.path.exists(MEMORY_FILE):
            return {"users": {}}
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {"users": {}}

    async def _save_memory_async(self):
        # Non-blocking save
        async with aiofiles.open(MEMORY_FILE, "w", encoding="utf-8") as f:
            await f.write(json.dumps(self.memory_cache, indent=2))

    async def get_real_weather(self):
        try:
            url = "https://api.open-meteo.com/v1/forecast?latitude=33.21&longitude=-97.13&current_weather=true"
            async with httpx.AsyncClient() as client:
                resp = await client.get(url, timeout=1.0)  # Fast timeout
                if resp.status_code != 200:
                    raise Exception("API Error")
                data = resp.json()
                code = data["current_weather"]["weathercode"]
                return {
                    "temp": data["current_weather"]["temperature"],
                    "rain": code >= 51,
                    "storm": code >= 80,  # Severe storm detection
                    "condition": "Stormy" if code >= 80 else "Rainy" if code >= 51 else "Clear",
                }
        except:
            return {"temp": 25, "rain": False, "storm": False, "condition": "Sensor Offline"}

    async def consult_lotus(self, driver_id: str):
        try:
            url = f"{LOTUS_URL}/profiler/driver/{driver_id}"
            async with httpx.AsyncClient() as client:
                resp = await client.get(url, timeout=0.8)  # Ultra-fast timeout
                return resp.json() if resp.status_code == 200 else {}
        except:
            return {"tags": {}, "sentiment_avg": 0.0}

    def calculate_patience(self, user_id: str) -> float:
        """Exponential Decay Model: 1.0 -> 0.95 -> 0.85 -> 0.70"""
        user = self.memory_cache["users"].get(user_id, {"rejections": 0})
        rejections = user["rejections"]
        if rejections == 0:
            return 1.0
        # Formula: e^(-0.1 * rejections)
        return max(0.6, math.exp(-0.1 * rejections))

    def record_interaction(self, user_id: str, outcome: str):
        if user_id not in self.memory_cache["users"]:
            self.memory_cache["users"][user_id] = {"rejections": 0, "ltv_score": 0}

        if outcome == "REJECT":
            self.memory_cache["users"][user_id]["rejections"] += 1
        elif outcome == "ACCEPT":
            self.memory_cache["users"][user_id]["rejections"] = 0
            self.memory_cache["users"][user_id]["ltv_score"] += 1

        asyncio.create_task(self._save_memory_async())
