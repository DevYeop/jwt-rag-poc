import time

import bcrypt
import jwt

ALGORITHM = "HS256"
TTL_SECONDS = 3600


def hash_password(password):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt())


def verify_password(password, password_hash):
    data = password.encode()
    # bcrypt는 72바이트까지만 받는다
    return len(data) <= 72 and bcrypt.checkpw(data, password_hash)


def issue_token(username, secret):
    return jwt.encode({"sub": username, "exp": int(time.time()) + TTL_SECONDS}, secret, algorithm=ALGORITHM)


def read_subject(token, secret):
    """서명·만료가 올바르면 sub, 아니면 None."""
    try:
        claims = jwt.decode(token, secret, algorithms=[ALGORITHM], options={"require": ["sub", "exp"]})
    except jwt.InvalidTokenError:
        return None
    return claims["sub"]
