# Agent 

A simple AI agent built from scratch using the ReAct pattern.
No LangChain. No frameworks. Pure Python.

## Tools
- calculator — solves any math expression
- read_file — reads and answers questions about any file

## How it works
1. LLM decides which tool to use (Reason)
2. Tool executes (Act)  
3. Result fed back to LLM for final answer (Observe)

## Run
pip install -r requirements.txt
python agent.py

## Tech Stack
Python | LLaMA | Ollama | Rich