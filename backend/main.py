from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="TopDown API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from routers.books import router as books_router
from routers.steps import router as steps_router
from routers.cache import router as cache_router
from routers.knowledge_map import router as knowledge_map_router
from routers.curriculum import router as curriculum_router
from routers.ladder import router as ladder_router

app.include_router(books_router)
app.include_router(steps_router)
app.include_router(cache_router)
app.include_router(knowledge_map_router)
app.include_router(curriculum_router)
app.include_router(ladder_router)


@app.get("/api/health")
async def health_check():
    return {"status": "ok"}
