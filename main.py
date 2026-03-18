from datetime import datetime

import uvicorn
from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from settings import get_db
from src.routes import skills, statistic
from src.routes.stats import router as stats_router
from src.routes.exchanges import router as exchanges_router

app = FastAPI(
    title="SkillSwap API",
    description="API для платформи обміну навичками між підлітками",
    version="2.0.0",
    contact={"name": "SkillSwap Team", "email": "support@skillswap.com"},
)

app.include_router(skills.router)
app.include_router(statistic.router)
app.include_router(stats_router)      
app.include_router(exchanges_router)  


@app.get("/", tags=["General"])
def read_root():
    return {
        "message": "Ласкаво просимо до SkillSwap API!",
        "version": "2.0.0",
        "endpoints": {
            "documentation": "/docs",
            "skills": "/skills",
            "exchanges": "/api/exchanges",
            "stats": "/api/stats",
            "health": "/health",
        },
    }


@app.get("/health", tags=["General"])
async def health_check(db: AsyncSession = Depends(get_db)):
    try:
        res = await db.execute(text("SELECT 1"))
        db_status = "connected" if res else "not connected"
    except Exception as e:
        db_status = f"error: {str(e)}"

    return {
        "status": "healthy",
        "database": {"status": db_status, "timestamp": datetime.now().isoformat()},
        "timestamp": datetime.now().isoformat(),
    }


if __name__ == "__main__":
    uvicorn.run(f"{__name__}:app", port=8000, reload=True)
