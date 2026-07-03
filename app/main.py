from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine, Base
from app.routers import auth, students

# Create the database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Student Management REST API",
    description="A simple, secure REST API for managing students, built with FastAPI, SQLAlchemy, SQLite, and JWT Authentication.",
    version="1.0.0",
)

# CORS middleware config
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(students.router)

@app.get("/", tags=["root"])
def read_root():
    return {
        "message": "Welcome to the Student Management REST API",
        "docs_url": "/docs",
        "redoc_url": "/redoc",
        "status": "online"
    }
