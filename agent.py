import requests
import json
import re
from rich.console import Console
from rich.panel import Panel

console = Console()

OLLAMA_URL = "http://10.169.51.210:11434/api/generate"
MODEL = "qwen3-coder:30b"

# ── Tools ────────────────────────────────────────────────────────────────────

def calculator(expression: str) -> str:
    try:
        from math import sqrt, pow, pi, log
        result = eval(expression)
        return f"{expression} = {result}"
    except Exception as e:
        return f"Error: {e}"

def read_file(filepath: str) -> str:
    try:
        with open(filepath, "r") as f:
            return f.read()[:500000]
    except Exception as e:
        return f"Error reading file: {e}"

TOOLS = {
    "calculator": calculator,
    "read_file": read_file,
}


# ── Orchestrator ──────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are an AI agent with access to these tools:

1. calculator(expression) — for any math calculation
2. read_file(filepath) — to read contents of a file

To use a tool, respond EXACTLY in this format:
TOOL: tool_name
INPUT: tool_input

If you don't need a tool, just answer directly.
Only use one tool per response."""


def orchestrate(question: str , context: dict = {}) -> str:
    console.print(f"\n[cyan]Question:[/cyan] {question}")

    # Step 1 — Ask LLM which tool to use
    prompt = f"{SYSTEM_PROMPT}\n\nQuestion: {question}"

    response = requests.post(OLLAMA_URL, json={
        "model": MODEL,
        "prompt": prompt,
        "stream": False
    })

    raw = response.text.strip().split("\n")[-1]
    llm_response = json.loads(raw)["response"]
    console.print(f"[yellow]LLM decision:[/yellow] {llm_response}")

    # Step 2 — Parse tool call
    if "TOOL:" in llm_response and "INPUT:" in llm_response:
        tool_name = llm_response.split("TOOL:")[1].split("\n")[0].strip()
        tool_input = llm_response.split("INPUT:")[1].split("\n")[0].strip()

        if tool_name in TOOLS:
            console.print(f"[green]Calling tool:[/green] {tool_name}({tool_input})")
            tool_result = TOOLS[tool_name](tool_input)
            context["last_tool_result"] = tool_result
            context["last_tool"] = tool_name
            console.print(f"[green]Tool result:[/green] {tool_result}")

            # Step 3 — Send result back to LLM for final answer
            context_text = ""
            if "last_tool_result" in context:
                context_text = f"\nPrevious context: {context['last_tool_result']}\n"
            final_prompt = f"{question}\n\nTool result: {tool_result}\n\nNow give the final answer:"
            final_response = requests.post(OLLAMA_URL, json={
                "model": MODEL,
                "prompt": final_prompt,
                "stream": False
            })
            raw2 = final_response.text.strip().split("\n")[-1]
            return json.loads(raw2)["response"]
        else:
            return f"Unknown tool: {tool_name}"
    else:
        if "last_tool_result" in context:
            context_prompt = f"""Previous context:\n{context['last_tool_result']}\n\nQuestion: {question}\nAnswer:"""
            resp = requests.post(OLLAMA_URL, json={
                "model": MODEL,
                "prompt": context_prompt,
                "stream": False
            })
            raw = resp.text.strip().split("\n")[-1]
            return json.loads(raw)["response"]
        return llm_response


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    console.print(Panel.fit(
        "[bold green]Simple AI Agent[/bold green]\n"
        "[dim]Tools: calculator, read_file[/dim]"
    ))

    context = {}
    while True:
        question = input("\nYou: ").strip()
        if not question:
            break
        answer = orchestrate(question, context)
        console.print(f"\n[bold]Answer:[/bold] {answer}")