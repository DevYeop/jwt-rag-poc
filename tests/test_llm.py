from types import SimpleNamespace as NS

from app import llm

CHUNKS = [{"doc": "a.md", "level": 1, "text": "허용된 문장"}]


def run(monkeypatch, response):
    seen = {}

    def create(**kwargs):
        seen.update(kwargs)
        return response

    client = NS(beta=NS(messages=NS(create=create)))
    monkeypatch.setattr(llm.anthropic, "Anthropic", lambda: client)
    return llm.answer("질문", CHUNKS), seen


def test_prompt_contains_only_given_chunks(monkeypatch):
    text, seen = run(monkeypatch, NS(stop_reason="end_turn", content=[NS(type="text", text="답")]))
    assert text == "답"
    assert "허용된 문장" in seen["messages"][0]["content"]


def test_refusal(monkeypatch):
    text, _ = run(monkeypatch, NS(stop_reason="refusal", content=[]))
    assert "답할 수 없습니다" in text
