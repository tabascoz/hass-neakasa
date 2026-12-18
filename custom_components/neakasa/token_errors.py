"""Shared expired-token / session-rejection detection."""

from __future__ import annotations

EXPIRED_TOKEN_PHRASES: tuple[str, ...] = (
    "session expired",
    "invalid session",
    "expired",
    "request auth error",
    "auth error",
    "auth required",
    "unauthorized",
    "unauthenticated",
    "tokeninvalid",
    "token is abnormal",
    "identityid is blank",
)


def is_expired_token(message: str) -> bool:
    """
    Return whether *message* words a rejected token or session.

    The IoT gateway answers with ``request auth error`` and its session words,
    while the account web API behind ``/catbox/record`` answers with
    ``TokenInvalid`` followed by ``token is abnormal``, and missing-session calls
    can report ``identityId is blank``. All of them mean the session we signed
    into is gone rather than the network having failed, so they must take the
    session-recovery path and not the communication ladder.
    """
    lowered = message.lower()
    return any(phrase in lowered for phrase in EXPIRED_TOKEN_PHRASES)
