"""Pulls the token out of an `Authorization: Bearer <token>` header."""

from fastapi import HTTPException, status


def bearer_token_from_header(authorization):
    """Returns the token, or raises a 401 when the header is missing or isn't a Bearer token."""
    scheme, _, token = (authorization or '').partition(' ')
    if scheme.lower() != 'bearer' or not token.strip():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED,
                            detail='Send an access token as "Authorization: Bearer <token>".',
                            headers={'WWW-Authenticate': 'Bearer'})
    return token.strip()
