
import os

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from starlette.middleware.sessions import SessionMiddleware

from app.routers import orders
from app.routers.books import router as books_router
from app.routers import auth
# Load environment variables
load_dotenv()


# Create FastAPI application
app = FastAPI(
    title="BookStore API",
    description="A Book Management REST API",
    version="1.0.0"
)


# Verification request schema
class VerificationRequest(BaseModel):
    token: str


# Session middleware
app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SESSION_SECRET_KEY"),
    session_cookie="bookstore_session",
    same_site="lax",
    https_only=False,
    max_age=86400
)


# Frontend configuration
templates = Jinja2Templates(directory="frontend/templates")

app.mount(
    "/static",
    StaticFiles(directory="frontend/static"),
    name="static"
)



# Register API routers
app.include_router(
    books_router,
    prefix="/api/v1/books",
    tags=["Books"]
)

app.include_router(orders.router)
app.include_router(auth.router)

# Health check endpoint
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "message": "BookStore API is running"
    }


# Verification page
@app.get("/")
async def verification_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="verify.html",
        context={}
    )


# Session check endpoint
@app.get("/session-check")
async def session_check(request: Request):
    return {
        "human_verified": request.session.get("human_verified", False),
        "session_exists": bool(request.session)
    }


# Human verification endpoint
@app.post("/verify-human")
async def verify_human(
    data: VerificationRequest,
    request: Request
):
    secret_key = os.getenv("TURNSTILE_SECRET_KEY")

    if not secret_key:
        raise HTTPException(
            status_code=500,
            detail="Turnstile secret key is not configured."
        )

    # Verify token with Cloudflare
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://challenges.cloudflare.com/turnstile/v0/siteverify",
            data={
                "secret": secret_key,
                "response": data.token
            }
        )

    result = response.json()

    if result.get("success"):
        request.session["human_verified"] = True

        return {
            "success": True,
            "message": "Verification successful"
        }

    return {
        "success": False,
        "message": "Verification failed. Please try again."
    }


# BookStore frontend page
@app.get("/store")
async def bookstore_page(request: Request):
    if not request.session.get("human_verified"):
        return RedirectResponse(
            url="/",
            status_code=303
        )

    return templates.TemplateResponse(
        request=request,
        name="bookstore.html",
        context={}
    )
