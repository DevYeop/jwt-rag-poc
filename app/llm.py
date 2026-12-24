import anthropic

SYSTEM = (
    "당신은 사내 문서 도우미입니다. 제공된 문서 발췌만 근거로 한국어로 답하세요. "
    "발췌에 답이 없으면 '조회 가능한 문서에서는 확인할 수 없습니다'라고 답하세요."
)


def answer(question, chunks):
    context = "\n\n".join(f"<doc name=\"{c['doc']}\">\n{c['text']}\n</doc>" for c in chunks)
    response = anthropic.Anthropic().beta.messages.create(
        model="claude-opus-5-6",
        max_tokens=16000,
        output_config={"effort": "low"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=SYSTEM,
        messages=[{"role": "user", "content": f"{context}\n\n질문: {question}"}],
    )
    if response.stop_reason == "refusal":
        return "이 질문에는 답할 수 없습니다."
    return "".join(b.text for b in response.content if b.type == "text")
