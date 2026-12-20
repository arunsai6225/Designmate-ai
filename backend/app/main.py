from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app.api.routes import router
from app.config import get_settings
from app.database import Base, engine
from app import models  # noqa: F401 - register ORM tables before creating the schema


SAMPLE_DESCRIPTION = (
    "A college community app for finding campus events, joining student groups, "
    "and meeting people with shared interests."
)


def initialize_database() -> None:
    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)
    if "projects" in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns("projects")}
        with engine.begin() as connection:
            if "description" not in columns:
                connection.execute(text("ALTER TABLE projects ADD COLUMN description VARCHAR(500) NOT NULL DEFAULT ''"))
            if "status" not in columns:
                connection.execute(text("ALTER TABLE projects ADD COLUMN status VARCHAR(32) NOT NULL DEFAULT 'Planning'"))
            if "is_sample" not in columns:
                connection.execute(text("ALTER TABLE projects ADD COLUMN is_sample BOOLEAN NOT NULL DEFAULT 0"))

    from sqlalchemy import select
    from app.database import SessionLocal
    from app.models import Project

    with SessionLocal() as db:
        sample = db.scalar(select(Project).where(Project.title == "CampusConnect"))
        if sample is None:
            db.add(
                Project(
                    title="CampusConnect",
                    description=SAMPLE_DESCRIPTION,
                    status="In progress",
                    is_sample=True,
                )
            )
            db.commit()
        elif not sample.is_sample:
            sample.is_sample = True
            if not sample.description.strip():
                sample.description = SAMPLE_DESCRIPTION
            if sample.status == "Planning":
                sample.status = "In progress"
            db.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield


settings = get_settings()
app = FastAPI(
    title="DesignMate AI API",
    description="API for the DesignMate AI UI/UX design assistant.",
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "designmate-api", "version": app.version}
