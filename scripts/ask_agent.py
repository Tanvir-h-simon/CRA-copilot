"""Ask the CRA Copilot agent a question from the terminal (no Swagger needed).

Run:  uv run python -m scripts.ask_agent "Which of our products are affected by CVE-2023-4863?"
Optional role (default admin):  uv run python -m scripts.ask_agent "Rescan shop-backend" viewer
"""
import sys

from app.modules.chat.agent import RATE_LIMIT_MESSAGE, is_rate_limit_error, run_agent

question = sys.argv[1] if len(sys.argv) > 1 else "Which CRA deadlines are coming up?"
role = sys.argv[2] if len(sys.argv) > 2 else "admin"

print(f"Role: {role}")
print(f"Question: {question}\n")
try:
    result = run_agent(question, role)
except Exception as error:
    if is_rate_limit_error(error):
        raise SystemExit(RATE_LIMIT_MESSAGE)
    raise
print(f"Tools used: {result['tools_used']}\n")
print(result["answer"])
