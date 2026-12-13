"""LangChain agent for inspecting Stripe charges and issuing refunds."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_google_genai import ChatGoogleGenerativeAI

PROJECT_ENV = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(PROJECT_ENV if PROJECT_ENV.exists() else None)

try:
    from src.mcp_stripe import create_refund, get_charge
except ModuleNotFoundError:
    from mcp_stripe import create_refund, get_charge

SYSTEM_PROMPT = (
    "You are a Stripe payments assistant. Use the provided tools to look up charges "
    "and process refunds accurately.\n"
    "- Always call get_charge before attempting a refund.\n"
    "- create_refund expects amount in the smallest currency unit (e.g. cents for USD: $50 = 5000).\n"
    "- If create_refund returns status 'approval_required', stop and inform the user that human approval is required.\n"
    "- Report only verified values returned by tools; never fabricate IDs, amounts, or statuses."
)


def build_agent(model_name: str = "gemini-2.5-flash"):
    """Load environment configuration and compile the Stripe LangChain agent."""
    load_dotenv(PROJECT_ENV if PROJECT_ENV.exists() else None)

    if not os.getenv("GOOGLE_API_KEY"):
        raise RuntimeError("Missing GOOGLE_API_KEY in environment or .env file.")

    model = ChatGoogleGenerativeAI(
        model=model_name,
        temperature=0,
    )
    return create_agent(
        model=model,
        tools=[get_charge, create_refund],
        system_prompt=SYSTEM_PROMPT,
    )


def run_agent(query: str, agent=None) -> str:
    """Run a single user query through the agent and return the final text response."""
    if not query or not query.strip():
        raise ValueError("Query must be a non-empty string.")

    compiled_agent = agent or build_agent()
    result = compiled_agent.invoke(
        {"messages": [{"role": "user", "content": query}]}
    )
    final_message = result["messages"][-1]
    return final_message.text or str(final_message.content)


def main() -> None:
    """CLI entrypoint: runs a passed query or starts an interactive prompt."""
    agent = build_agent()
    cli_query = " ".join(sys.argv[1:]).strip()

    if cli_query:
        print(run_agent(cli_query, agent=agent))
        return

    print("Payflow Stripe Agent (type 'exit' or 'quit' to stop)")
    while True:
        try:
            query = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not query:
            continue
        if query.lower() in {"exit", "quit"}:
            break

        try:
            response = run_agent(query, agent=agent)
            print(f"Agent: {response}")
        except Exception as exc:
            print(f"Error: {exc}")


if __name__ == "__main__":
    main()
