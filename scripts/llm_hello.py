"""First contact with the LLM through LangChain. Run:  uv run python -m scripts.llm_hello"""
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool

from app.core.config import settings
from app.integrations.llm.client import get_chat_model

print(f"Model: {settings.llm_model}\n")
llm = get_chat_model()

messages = [
    SystemMessage("You are a helpful assistant. Answer in one sentence."),
    HumanMessage("What is the EU Cyber Resilience Act?"),
]
reply = llm.invoke(messages)
print("TEXT ANSWER:", reply.text, "\n")


@tool
def list_open_incidents() -> str:
    """List the open CRA incidents of the company, with hours left until the next deadline."""
    return "not implemented yet"

llm_with_tools = llm.bind_tools([list_open_incidents])
reply = llm_with_tools.invoke([HumanMessage("Which of our incidents are due soon?")])

if reply.tool_calls:
    call = reply.tool_calls[0]
    print("TOOL CALL! The model did not answer with text. It asked us to run:")
    print("  name:     ", call["name"])
    print("  arguments:", call["args"])
else:
    print("No tool call, text answer:", reply.text)

print("\nThe tool schema LangChain sent to the model:")
print(list_open_incidents.tool_call_schema.model_json_schema())