import logging
import os
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from app import auth, embeddings, llm
from app.db import connect
from app.retrieval import search

DEFAULT_DB = Path(__file__).resolve().parent.parent / "poc.db"


class LoginIn(BaseModel):
    username: str
    password: str


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


def create_app(db_path=None, secret=None, embed=embeddings.embed, answer=llm.answer):
    db_path = db_path or os.environ.get("POC_DB", DEFAULT_DB)
    secret = secret or os.environ.get("JWT_SECRET", "")
    if len(secret.encode()) < 32:
        raise RuntimeError("JWT_SECRET 환경 변수를 32바이트 이상으로 설정하세요.")

    app = FastAPI(title="권한 등급별 RAG PoC")
    bearer = HTTPBearer(auto_error=False)

    def unauthorized():
        return HTTPException(401, "인증에 실패했습니다.", headers={"WWW-Authenticate": "Bearer"})

    def current_user(cred: HTTPAuthorizationCredentials | None = Depends(bearer)):
        username = cred and auth.read_subject(cred.credentials, secret)
        if not username:
            raise unauthorized()
        # 등급은 토큰이 아니라 요청마다 DB에서 읽는다
        with connect(db_path) as conn:
            row = conn.execute("SELECT level FROM users WHERE username = ?", (username,)).fetchone()
        if not row:
            raise unauthorized()
        return {"username": username, "level": row[0]}

    @app.post("/auth/login")
    def login(body: LoginIn):
        with connect(db_path) as conn:
            row = conn.execute("SELECT password_hash FROM users WHERE username = ?", (body.username,)).fetchone()
        if not row or not auth.verify_password(body.password, row[0]):
            raise unauthorized()
        return {"access_token": auth.issue_token(body.username, secret), "token_type": "bearer"}

    @app.get("/me")
    def me(user=Depends(current_user)):
        return user

    @app.post("/ask")
    def ask(body: AskIn, user=Depends(current_user)):
        with connect(db_path) as conn:
            chunks = search(conn, embed(body.question, "query"), user["level"])
        if not chunks:
            return {"answer": "조회 가능한 문서가 없습니다.", "sources": []}
        try:
            text = answer(body.question, chunks)
        except Exception:
            logging.exception("Claude 호출 실패")
            text = "답변 생성에 실패했습니다(Claude API 인증을 확인하세요). 검색된 근거만 표시합니다."
        return {"answer": text, "sources": chunks}

    return app
