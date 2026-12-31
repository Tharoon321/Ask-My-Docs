"""Sign up, log in, log out, and find out who a session belongs to."""

import hashlib
import hmac
import logging
import secrets
import time
from uuid import uuid4

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from app.core import config
from app.core.database import Database, LoginSession, User
from app.core.passwords import hash_password, password_matches
from app.services.limits import count

logger = logging.getLogger(__name__)


class SignupError(ValueError):
    """The message is safe to show to the user."""


class LoginError(Exception):
    """Deliberately doesn't say whether the username or the password was wrong."""


def hash_token(token: str) -> str:
    # A fast hash is fine here: the token is 256 random bits, so it can't be guessed.
    return hashlib.sha256(token.encode()).hexdigest()


def start_session(user_id: str) -> str:
    """Create a session and return the secret token that goes in the cookie."""
    token = secrets.token_urlsafe(32)
    now = int(time.time())
    with Database.begin() as db:
        db.execute(delete(LoginSession).where(LoginSession.expires_at < now))
        db.add(
            LoginSession(
                token_hash=hash_token(token),
                user_id=user_id,
                expires_at=now + config.SESSION_LENGTH,
            )
        )
    return token


def check_password_strength(username: str, password: str) -> None:
    if len(password) < config.MIN_PASSWORD_LENGTH:
        raise SignupError(
            f"Use a password with at least {config.MIN_PASSWORD_LENGTH} characters."
        )
    if username in password.lower():
        raise SignupError("Your password can't contain your username.")
    if len(set(password)) < 6:
        raise SignupError("That password repeats itself too much. Try a longer phrase.")


def sign_up(username: str, password: str, code: str, ip: str) -> tuple[User, str]:
    count(f"signup-ip:{ip}", config.SIGNUP_PER_IP)
    # compare_digest takes the same time however much of the code was right.
    if not hmac.compare_digest(code.encode(), config.SIGNUP_CODE.encode()):
        if config.SIGNUP_CODE:
            raise SignupError("That invite code isn't right.")
    check_password_strength(username, password)
    count("signup-total", config.SIGNUP_TOTAL)

    user = User(
        id=str(uuid4()),
        username=username,
        password_hash=hash_password(password),
        created_at=int(time.time()),
    )
    try:
        with Database.begin() as db:
            db.add(user)
    except IntegrityError:
        # The database decides, so two sign-ups at once can't share a name.
        raise SignupError("That username is taken.") from None
    return user, start_session(user.id)


def log_in(username: str, password: str, ip: str) -> tuple[User, str]:
    count(f"login-ip:{ip}", config.LOGIN_PER_IP)
    count(f"login-user-ip:{username}|{ip}", config.LOGIN_PER_USER_AND_IP)
    count(f"login-user:{username}", config.LOGIN_PER_USER)

    with Database() as db:
        user = db.scalar(select(User).where(User.username == username))
    if not password_matches(password, user and user.password_hash):
        logger.warning("Failed login for %s from %s", username, ip)
        raise LoginError
    return user, start_session(user.id)


def log_out(token: str) -> None:
    with Database.begin() as db:
        db.execute(
            delete(LoginSession).where(LoginSession.token_hash == hash_token(token))
        )


def find_user(token: str) -> User | None:
    """Return the user this session belongs to, or None if it isn't valid."""
    with Database() as db:
        return db.scalar(
            select(User)
            .join(LoginSession, LoginSession.user_id == User.id)
            .where(
                LoginSession.token_hash == hash_token(token),
                LoginSession.expires_at > int(time.time()),
            )
        )
