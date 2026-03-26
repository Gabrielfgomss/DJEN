from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import clients, dashboard, logs, monitored_items, schedules, search
from app.config import settings

app = FastAPI(
    title=settings.app_name,
    description="Diario de Justica Eletronico Nacional - Monitoring System",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(clients.router)
app.include_router(monitored_items.router)
app.include_router(search.router)
app.include_router(logs.router)
app.include_router(dashboard.router)
app.include_router(schedules.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
