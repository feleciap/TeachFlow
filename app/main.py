from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers.users import router as users_router
from app.api.routers.auth import router as auth_router
from app.api.routers.people import router as people_router
from app.api.routers.learning import router as learning_router
from app.api.routers.schedule import router as schedule_router
from app.api.routers.materials import router as materials_router
from app.api.routers.reviews import router as reviews_router
from app.api.routers.workspaces import router as workspaces_router
from app.api.dependencies.logging import (logging_middleware,)
from app.core.config import settings
from app.core.exceptions import (global_exception_handler,)


app = FastAPI(title="TeachFlow API")


app.middleware("http")(logging_middleware)
app.add_exception_handler(Exception, global_exception_handler,)

app.include_router(users_router)
app.include_router(auth_router)
app.include_router(people_router)
app.include_router(learning_router)
app.include_router(schedule_router)
app.include_router(workspaces_router)
app.include_router(reviews_router)
app.include_router(materials_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    # Токены передаются в заголовке Authorization, куки не нужны.
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {
        "status": "OK",
    }