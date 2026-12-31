"""Things an endpoint can ask for: the logged-in user, the visitor's address."""

from ipaddress import ip_address, ip_network
from typing import Annotated

from fastapi import Depends, HTTPException, Request, Response

from app.core.config import CLIENT_IP_HEADER, DEVELOPMENT, SESSION_LENGTH
from app.core.database import User
from app.services.accounts import find_user

# The __Host- prefix makes the browser insist on HTTPS and this exact host.
COOKIE = "session" if DEVELOPMENT else "__Host-session"


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE,
        token,
        max_age=SESSION_LENGTH,
        httponly=True,  # JavaScript can't read it
        secure=not DEVELOPMENT,  # only sent over HTTPS
        samesite="strict",  # never sent with a request that another site starts
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        COOKIE, httponly=True, secure=not DEVELOPMENT, samesite="strict"
    )


def session_token(request: Request) -> str:
    return request.cookies.get(COOKIE, "")


def current_user(token: Annotated[str, Depends(session_token)]) -> User:
    user = find_user(token) if token else None
    if user is None:
        raise HTTPException(401, "Please log in.")
    return user


def client_ip(request: Request) -> str:
    address = request.client.host if request.client else ""
    if CLIENT_IP_HEADER:
        address = request.headers.get(CLIENT_IP_HEADER, address)
    try:
        ip = ip_address(address)
    except ValueError:
        return "unknown"
    # One home gets a whole /64 of IPv6 addresses, so treat that as one visitor.
    return str(ip) if ip.version == 4 else str(ip_network(f"{ip}/64", strict=False))


CurrentUser = Annotated[User, Depends(current_user)]
SessionToken = Annotated[str, Depends(session_token)]
ClientIP = Annotated[str, Depends(client_ip)]
