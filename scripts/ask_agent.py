"""Ask the agent a question from the command line: ask_agent "<question>" [role]"""

import asyncio
import sys

import app.main  # noqa: F401  registers all models
from app.db.session import async_engine
from app.integrations.llm.client import is_rate_limit_error
from app.modules.chat.agent import run_agent
from app.modules.chat.services import RATE_LIMIT_MESSAGE


async def main() -> None:
    question = sys.argv[1] if len(sys.argv) > 1 else "Which CRA deadlines are coming up?"
    role = sys.argv[2] if len(sys.argv) > 2 else "admin"

    print(f"Role: {role}")
    print(f"Question: {question}\n")
    try:
        result = await run_agent(question, role)
    except Exception as error:
        if is_rate_limit_error(error):
            raise SystemExit(RATE_LIMIT_MESSAGE) from None
        raise
    finally:
        await async_engine.dispose()
    print(f"Tools used: {result['tools_used']}\n")
    print(result["answer"])


if __name__ == "__main__":
    asyncio.run(main())
