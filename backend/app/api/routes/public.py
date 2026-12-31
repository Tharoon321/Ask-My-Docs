"""The only endpoints that work without being logged in."""

from fastapi import APIRouter, Response

from app.api.dependencies import (
    ClientIP,
    SessionToken,
    clear_session_cookie,
    set_session_cookie,
)
from app.api.schemas import Account, Login, Signup, SignupOptions
from app.core.config import MIN_PASSWORD_LENGTH, SIGNUP_CODE
from app.services.accounts import log_in, log_out, sign_up

router = APIRouter(prefix="/api")


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/signup")
def signup_options() -> SignupOptions:
    return SignupOptions(
        code_required=bool(SIGNUP_CODE), min_password_length=MIN_PASSWORD_LENGTH
    )


@router.post("/signup")
def signup(body: Signup, ip: ClientIP, response: Response) -> Account:
    user, token = sign_up(body.username, body.password, body.code, ip)
    set_session_cookie(response, token)
    return Account(username=user.username)


@router.post("/login")
def login(body: Login, ip: ClientIP, response: Response) -> Account:
    user, token = log_in(body.username, body.password, ip)
    set_session_cookie(response, token)
    return Account(username=user.username)


@router.post("/logout", status_code=204)
def logout(token: SessionToken, response: Response) -> None:
    log_out(token)
    clear_session_cookie(response)
