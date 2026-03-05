"""
CIRA — Interactive CLI.

Run with:
    python cli.py
    python cli.py --query "Your compliance question here"
"""

from __future__ import annotations

import argparse
import sys

from cira.agent import CIRAAgent
from cira.logging import setup_logging, get_logger

logger = get_logger(__name__)

BANNER = r"""
   _____ _____ _____            
  / ____|_   _|  __ \     /\    
 | |      | | | |__) |   /  \   
 | |      | | |  _  /   / /\ \  
 | |____ _| |_| | \ \  / ____ \ 
  \_____|_____|_|  \_\/_/    \_\
                                 
  Compliance Intelligence & Risk Agent
  Type 'help' for commands, 'exit' to quit.
"""

HELP_TEXT = """
Available commands:
  help         — Show this help message
  exit / quit  — Exit the CLI
  clear        — Clear the screen

Or type any compliance question to get started.
Example queries:
  - Identify gaps in our data privacy policy against UAE PDPL
  - What are the key requirements of ISO 27001 Section A.8?
  - Assess vendor risk for a cloud service provider
"""


def run_interactive() -> None:
    """Run the interactive CLI session."""
    setup_logging()
    print(BANNER)

    try:
        agent = CIRAAgent()
    except Exception as e:
        print(f"\n❌ Failed to initialize CIRA: {e}")
        print("   Make sure Ollama is running or your LLM provider is configured.")
        sys.exit(1)

    print("✅ Agent initialized. Ready for queries.\n")

    while True:
        try:
            user_input = input("cira> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue

        command = user_input.lower()
        if command in ("exit", "quit"):
            print("Goodbye!")
            break
        elif command == "help":
            print(HELP_TEXT)
            continue
        elif command == "clear":
            import os
            os.system("cls" if os.name == "nt" else "clear")
            print(BANNER)
            continue

        # Run the query
        print("\n⏳ Processing...\n")
        try:
            result = agent.query(user_input)
            print(f"\n{result}\n")
        except Exception as e:
            print(f"\n❌ Error: {e}\n")


def run_single_query(query: str) -> None:
    """Run a single query and exit."""
    setup_logging()
    agent = CIRAAgent()
    result = agent.query(query)
    print(result)


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="CIRA — Compliance Intelligence & Risk Agent CLI"
    )
    parser.add_argument(
        "--query", "-q",
        type=str,
        default=None,
        help="Run a single compliance query and exit",
    )
    args = parser.parse_args()

    if args.query:
        run_single_query(args.query)
    else:
        run_interactive()


if __name__ == "__main__":
    main()
