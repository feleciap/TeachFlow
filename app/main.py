from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers.users import router as users_router
from app.api.routers.auth import router as auth_router
from app.api.dependencies.logging import (logging_middleware,)
from app.core.config import settings
from app.core.exceptions import (global_exception_handler,)
from app.database.db import init_db


app = FastAPI(title="TeachFlow API")


app.middleware("http")(logging_middleware)
app.add_exception_handler(Exception, global_exception_handler,)

app.include_router(users_router)
app.include_router(auth_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    # Токены передаются в заголовке Authorization, куки не нужны.
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup():
    await init_db()

    
@app.get("/")
async def root():
    return {
        "status": "OK",
    }


# from fastapi import FastAPI
# from fastapi.middleware.cors import CORSMiddleware

# from app.api.routers.users import router as users_router
# from app.api.routers.auth import router as auth_router
# from app.api.dependencies.logging import (logging_middleware,)
# from app.core.config import settings
# from app.core.exceptions import (global_exception_handler,)
# from app.database.db import init_db


# app = FastAPI(title="TeachFlow API")


# app.middleware("http")(logging_middleware)
# app.add_exception_handler(Exception, global_exception_handler,)

# app.include_router(users_router)
# app.include_router(auth_router)

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# @app.on_event("startup")
# async def startup():
#     await init_db()

    
# @app.get("/")
# async def root():
#     return {
#         "status": "OK",
#     }