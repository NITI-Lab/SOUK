"""Request and response handling of the API judges."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from souk.config import JudgeConfig
from souk.judges.anthropic_judge import AnthropicJudge
from souk.judges.openai_judge import OpenAIJudge

CONVERSATION = [{"role": "user", "content": "hi"}]
ANSWER = '{"score": 8, "reasoning": "ok"}'


def _anthropic(temperature: float | None) -> AnthropicJudge:
    config = JudgeConfig(id="j", provider="anthropic", model="claude-sonnet-5-6", api_key="k", temperature=temperature)
    judge = AnthropicJudge(config)
    blocks = [SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=ANSWER)]
    judge.client = SimpleNamespace(messages=SimpleNamespace(create=AsyncMock()))
    judge.client.messages.create.return_value = SimpleNamespace(content=blocks)
    return judge


@pytest.mark.asyncio
async def test_anthropic_skips_thinking_block_and_omits_temperature():
    judge = _anthropic(None)
    result = await judge.evaluate(CONVERSATION, "criterion", "naturalness")
    assert result.score == 8
    assert "temperature" not in judge.client.messages.create.call_args.kwargs


@pytest.mark.asyncio
async def test_anthropic_sends_configured_temperature():
    judge = _anthropic(0.0)
    await judge.evaluate(CONVERSATION, "criterion", "naturalness")
    assert judge.client.messages.create.call_args.kwargs["temperature"] == 0.0


@pytest.mark.asyncio
async def test_openai_uses_max_completion_tokens():
    judge = OpenAIJudge(JudgeConfig(id="j", provider="openai", model="gpt-6.3-astra", api_key="k"))
    message = SimpleNamespace(message=SimpleNamespace(content=ANSWER))
    judge.client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=AsyncMock())))
    judge.client.chat.completions.create.return_value = SimpleNamespace(choices=[message])
    await judge.evaluate(CONVERSATION, "criterion", "naturalness")
    kwargs = judge.client.chat.completions.create.call_args.kwargs
    assert kwargs["max_completion_tokens"] == 16000
    assert "max_tokens" not in kwargs and "temperature" not in kwargs
