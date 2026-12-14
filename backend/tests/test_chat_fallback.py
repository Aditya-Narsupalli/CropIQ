import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from app.core.chat_agent import ChatAgent
from app.core.multi_agent import AgentType, Message, context_protocol


def test_chat_agent_returns_honest_fallback_when_gemini_is_unavailable():
    agent = ChatAgent()
    agent.gemini_client = None  # simulate a missing/invalid API key
    agent.kcc_index = None
    message = Message(
        sender=AgentType.COORDINATOR,
        receiver=AgentType.CHAT_ASSISTANT,
        content={"message": "How do I treat pests on my tomato crop?"},
        message_type="chat",
        context={"session_id": "test-session"},
    )

    response = asyncio.run(agent.handle_chat(message))

    assert response is not None
    assert response.message_type == "chat_response"
    assert isinstance(response.content, dict)
    # A plain "not available" message - not keyword-guessed advice - and no
    # source label, since nothing actually answered.
    assert "isn't set up" in response.content["response"]
    assert response.content["sources"] is None
    # Failed turns aren't saved as conversation history
    assert not context_protocol.get_context("chat_history_test-session")


def test_chat_agent_falls_back_to_groq_when_gemini_fails():
    agent = ChatAgent()
    agent.kcc_index = None
    agent.groq_api_key = "test-groq-key"
    agent.gemini_client = MagicMock()
    agent.gemini_client.models.generate_content.side_effect = RuntimeError("429 RESOURCE_EXHAUSTED quota")

    message = Message(
        sender=AgentType.COORDINATOR,
        receiver=AgentType.CHAT_ASSISTANT,
        content={"message": "What is ideal pH for wheat?"},
        message_type="chat",
        context={"session_id": "test-groq-fallback"},
    )

    with patch.object(
        agent,
        "_chat_with_groq",
        new=AsyncMock(return_value="Wheat grows best at pH 6.0 to 7.0.\nFOLLOWUPS: How do I test soil pH? | Which fertilizer helps wheat?"),
    ) as mock_groq:
        response = asyncio.run(agent.handle_chat(message))

    assert mock_groq.await_count == 1
    assert response.content["response"] == "Wheat grows best at pH 6.0 to 7.0."
    assert response.content["sources"]["label"] == "From Groq"
    assert response.content["suggestions"] == ["How do I test soil pH?", "Which fertilizer helps wheat?"]
    assert len(context_protocol.get_context("chat_history_test-groq-fallback")) == 2
