"""Hash and check passwords with Argon2id."""

from threading import BoundedSemaphore

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

# OWASP's recommended minimum: 19 MiB of memory, 2 passes.
_hasher = PasswordHasher(memory_cost=19 * 1024, time_cost=2, parallelism=1)

# Hashing is slow and memory-hungry on purpose. Without a cap, a burst of logins
# could use up all the memory of a small server.
_slots = BoundedSemaphore(4)


def hash_password(password: str) -> str:
    with _slots:
        return _hasher.hash(password)


# Checked when the username doesn't exist, so that case takes just as long.
_DUMMY_HASH = hash_password("nobody has this password")


def password_matches(password: str, password_hash: str | None) -> bool:
    with _slots:
        try:
            _hasher.verify(password_hash or _DUMMY_HASH, password)
        except (VerificationError, InvalidHashError):
            return False
    return password_hash is not None
