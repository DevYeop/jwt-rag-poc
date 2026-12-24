# jwt-rag-poc

JWT로 로그인한 사용자의 권한 등급에 따라, 조회되는 문서 청크가 달라지는 RAG PoC입니다. 로컬에서만 씁니다.

SQLite 파일 하나에 사용자와 청크, 벡터를 모두 담습니다. 임베딩은 로컬 모델(`multilingual-e5-small`)로 만들고 답변은 Claude API가 합니다.

## 흐름

```mermaid
flowchart TD
    A[로그인] --> B[JWT 발급]
    B --> C[질문 + JWT]
    C --> D{서명·만료 검증}
    D -- 실패 --> X[401]
    D -- 성공 --> E[DB에서 현재 등급 조회]
    E --> F[SQLite 검색<br/>내 등급 이하만, 가까운 순 4개]
    F --> G[Claude API]
    G --> H[답변 + 근거 청크]
```

## 실행

Python 3.11에서 확인했습니다. 아래 명령은 PowerShell 기준입니다.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python -m scripts.ingest   # 처음 한 번은 임베딩 모델을 내려받습니다
$env:JWT_SECRET = python -c "import secrets; print(secrets.token_hex(32))"
$env:ANTHROPIC_API_KEY = "본인 키"
uvicorn app.main:create_app --factory
```

브라우저에서 http://127.0.0.1:8000/docs 를 엽니다. `POST /auth/login`으로 토큰을 받아 `Authorize`에 넣은 뒤 `POST /ask`를 호출합니다.

API 키가 없어도 검색 결과(`sources`)는 나옵니다. 답변 자리에는 실패 안내가 표시됩니다.

## 데모 계정

로컬 PoC 전용입니다. 실제 서비스에 쓰면 안 됩니다.

| 아이디 | 비밀번호 | 등급 | 볼 수 있는 문서 |
|---|---|---|---|
| staff | staff-demo-pw | 1 | 직원 안내 |
| lead | lead-demo-pw | 2 | 직원 안내, 팀장 가이드 |
| exec | exec-demo-pw | 3 | 전부 |

`data/`의 문서는 모두 지어낸 내용입니다. 문서를 추가할 때는 `data/manifest.json`에 등급을 꼭 적어야 합니다. 등급이 빠지면 수집이 중단됩니다.

## 권한 처리

- 권한 필터는 `app/retrieval.py`의 SQL 한 곳에 있습니다. 허용되지 않은 청크는 꺼내지 않으므로 Claude에도 전달되지 않습니다.
- 토큰에는 사용자 ID와 만료 시각만 담습니다. 등급은 요청마다 DB에서 읽어서, 강등하면 이미 발급한 토큰에도 바로 적용됩니다.

## 테스트

```powershell
pytest
```

키와 모델 다운로드 없이 돕니다.

## 만들지 않은 것

회원가입, 토큰 갱신과 폐기, 로그인 시도 제한, 부서별 권한, 문서 업로드 API, 대용량 처리.
