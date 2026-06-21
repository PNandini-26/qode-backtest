
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api import backtest_routes, meta_routes

app = FastAPI(
    title="Qode Backtesting Platform API",
    description="Backend API for running fundamental equity strategy backtests.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_ORIGIN,
        "http://localhost:3000", "http://127.0.0.1:3000",
        "http://localhost:5173", "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(backtest_routes.router)
app.include_router(meta_routes.router)


@app.get("/")
def root():
    return {"status": "ok", "service": "qode-backtest-api"}


@app.get("/health")
def health():
    return {"status": "healthy"}
