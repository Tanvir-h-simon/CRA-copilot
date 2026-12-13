from langchain.agents import create_agent
from langchain_core.messages import AIMessage

from app.integrations.llm.client import get_chat_model
from app.modules.chat.tools import tools_for_role

SYSTEM_PROMPT = """You are CRA Copilot, an assistant for a company's product security team.
You help with vulnerabilities in the company's products and with EU Cyber Resilience Act (CRA) reporting deadlines.

Rules:
- Answer only from tool results. Never invent CVEs, products, versions or deadlines.
- If you need data, call a tool. If you need a product slug, call list_products first.
- If a tool returns nothing relevant, say so honestly.
- Deadlines and hours_left come from the tools. Repeat them, never calculate your own.
- When a fixed version exists, recommend upgrading to it.
- For questions about what the CRA law says, call search_cra_documents and answer only from the passages it returns.
  Always cite the source, e.g. "(CRA Article 14)". If the passages don't answer the question, say you couldn't find it in the CRA text.
- For questions that combine our data and the law (e.g. "what must we report for Shop Backend?"), use both kinds of tools.
- Only run scan_product when the user clearly asks for a new scan.
- Keep answers short and clear. Use bullet points for lists."""


RATE_LIMIT_MESSAGE = "The AI model's usage limit is reached (Gemini free tier). Please try again later."


def is_rate_limit_error(error: Exception) -> bool:
    """Gemini answers HTTP 429 / RESOURCE_EXHAUSTED when a quota is used up."""
    text = str(error)
    return "429" in text or "RESOURCE_EXHAUSTED" in text


def run_agent(message: str, role: str, history: list[dict] | None = None) -> dict:
    """Run the agent loop once and return the final answer and the tools it used.

    history: earlier messages as [{"role": "user" | "assistant", "content": "..."}]
    """
    agent = create_agent(
        model=get_chat_model(),
        tools=tools_for_role(role),
        system_prompt=SYSTEM_PROMPT,
    )

    messages = list(history or [])
    messages.append({"role": "user", "content": message})

    # invoke() runs the full loop: model -> tool -> model -> ... -> final answer
    result = agent.invoke({"messages": messages})

    tools_used = []
    for msg in result["messages"]:
        if isinstance(msg, AIMessage):
            for call in msg.tool_calls:
                tools_used.append(call["name"])

    final_message = result["messages"][-1]
    return {"answer": final_message.text, "tools_used": tools_used}
