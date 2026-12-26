from fastapi import FastAPI

app = FastAPI(
    title="NEXORA API",
    description="Backend API for the NEXORA e-commerce platform",
    version="1.0.0",
)


@app.get("/")
def root():
    return {
        "message": "Welcome to NEXORA API",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "NEXORA",
    }
