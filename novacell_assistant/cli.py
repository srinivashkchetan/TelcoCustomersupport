"""Interactive chat surface for Nova Assist (FR-1).

This is a terminal stand-in for the web/app chat UI. It demonstrates the full
turn loop, source attribution, abstention, boundary handling, escalation, and
per-answer feedback.

Usage:
    python -m novacell_assistant.cli            # start a chat session
    python -m novacell_assistant.cli --ask "..."  # single question, then exit
"""

from __future__ import annotations

import argparse
import sys

from .assistant import STARTER_PROMPTS, Assistant, Session
from .config import load_settings
from .models import AssistantResponse, ResponseKind

# ANSI helpers (kept minimal so output stays readable when piped).
BOLD = "\033[1m"
DIM = "\033[2m"
CYAN = "\033[36m"
YELLOW = "\033[33m"
RESET = "\033[0m"


def _c(text: str, color: str) -> str:
    if not sys.stdout.isatty():
        return text
    return f"{color}{text}{RESET}"


def _render(response: AssistantResponse) -> str:
    lines = [response.text]
    if response.sources:
        lines.append("")
        lines.append(_c("Sources:", DIM))
        seen = set()
        for doc in response.sources:
            if doc.citation in seen:
                continue
            seen.add(doc.citation)
            lines.append(_c(f"  • {doc.citation}", DIM))
    if response.escalation:
        lines.append("")
        lines.append(_c("— Handoff packet for the human agent —", YELLOW))
        lines.append(_c(response.escalation.summary(), DIM))
    if response.kind == ResponseKind.ANSWER:
        lines.append("")
        lines.append(_c(f"[confidence {response.confidence:.0%}]  Was this helpful? /yes  /no", DIM))
    return "\n".join(lines)


def _print_banner(assistant: Assistant) -> None:
    mode = "grounded (Claude)" if assistant.online else "offline extractive fallback"
    print(_c("\nNova Assist", BOLD) + _c(f"  · {mode}", DIM))
    print(_c("NovaCell self-serve support. I answer from NovaCell's verified sources only.", DIM))
    print(_c("You're chatting with an AI assistant; I can connect you to a human anytime.\n", DIM))
    print(_c("Try one of these:", DIM))
    for p in STARTER_PROMPTS:
        print(_c(f"  • {p}", DIM))
    print(_c("\nCommands: /yes  /no  /clear  /human  /sources  /quit\n", DIM))


def _run_interactive(assistant: Assistant) -> None:
    session = Session()
    _print_banner(assistant)
    last: AssistantResponse | None = None

    while True:
        try:
            raw = input(_c("you ▸ ", CYAN)).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not raw:
            continue

        low = raw.lower()
        if low in {"/quit", "/exit", "/q"}:
            break
        if low == "/clear":
            session.reset()
            print(_c("(conversation cleared)\n", DIM))
            continue
        if low in {"/yes", "/no"} and last is not None:
            assistant.feedback(session, helpful=(low == "/yes"))
            print(_c("(thanks for the feedback)\n", DIM))
            continue
        if low == "/sources" and last is not None:
            if last.sources:
                for doc in last.sources:
                    print(_c(f"  [{doc.id}] {doc.citation}", DIM))
                    print(_c(f"      {doc.text[:200]}", DIM))
            else:
                print(_c("(no sources for the last answer)", DIM))
            print()
            continue
        if low == "/human":
            raw = "I'd like to speak to a human please"

        last = assistant.handle(session, raw)
        print(_c("nova ◂ ", BOLD) + _render(last) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Nova Assist — NovaCell self-serve support")
    parser.add_argument("--ask", help="Ask a single question and exit", default=None)
    args = parser.parse_args(argv)

    assistant = Assistant(load_settings())

    if args.ask:
        session = Session()
        response = assistant.handle(session, args.ask)
        print(_render(response))
        return 0

    _run_interactive(assistant)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
