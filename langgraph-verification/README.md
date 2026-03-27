# LangGraph + AgentSIM: Phone Verification Agent

A LangGraph ReAct agent that provisions real carrier-grade phone numbers, waits for OTP codes, and releases numbers using the [agentsim-sdk](https://github.com/agentsimdev/agentsim-python) Python package.

## How it works

1. Uses `create_react_agent` from `langgraph.prebuilt` (simplest LangGraph pattern)
2. `@tool` from `langchain_core.tools` wraps AgentSIM SDK calls
3. The agent automatically loops: provision -> wait for OTP -> release
4. The SDK context manager handles cleanup on exit

## Install

```bash
pip install langgraph langchain-openai langchain-core agentsim-sdk
```

## Environment

```bash
export AGENTSIM_API_KEY="asm_live_..."
export OPENAI_API_KEY="sk-..."  # Required for LangGraph LLM calls
```

## Run

```bash
# Standalone SDK demo (no LLM needed)
python langgraph_verify.py

# Full LangGraph ReAct agent (requires OPENAI_API_KEY)
# Uncomment the run_agent() call in langgraph_verify.py
```

## Key patterns

- Uses `agentsim.provision()` async context manager (not raw HTTP)
- `@tool` decorator from `langchain_core.tools` for LLM-callable tools
- Async tools (`async def`) for non-blocking OTP waits
- `create_react_agent` handles the agent-tool-agent loop automatically
- `OtpTimeoutError` sessions are not billed

## Links

- [AgentSIM Docs](https://docs.agentsim.dev)
- [LangGraph Docs](https://langchain-ai.github.io/langgraph/)
- [agentsim-sdk on PyPI](https://pypi.org/project/agentsim-sdk)
