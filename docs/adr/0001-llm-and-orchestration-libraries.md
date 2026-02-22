# ADR 0001: LLM Provider and Orchestration Library Selection

## Status
Accepted

## Context
The framework needs to make LLM API calls across potentially many agents. Two decisions were required:
1. Which library to use for LLM API calls
2. Whether to use an existing agent orchestration library as the foundation

## Decisions

### LLM API: `litellm`
**Rejected: `anthropic` SDK**
Locks all LLM calls to Claude/Anthropic. Org policy on LLM providers may evolve, and we want to be able to switch between providers (Claude, GPT-4, Gemini, Azure-hosted models, etc.) without changing framework code.

**Chosen: `litellm`**
A thin, focused library that provides a single unified interface over 100+ LLM providers. Switching providers becomes a config change, not a code change.

---

### Orchestration: Custom implementation
**Rejected: LangGraph (and LangChain)**
LangGraph was considered because it is provider-agnostic and has built-in agent/memory abstractions. It was rejected for the following reasons:

1. **Design-time vs. runtime graph structure.** LangGraph requires the graph of nodes and edges to be defined at code-writing time. Our Master Agent must determine which sub-agents to spawn, in what order, and with what context *at runtime*, based on the contents of the spec file. The number and type of agents is not known upfront.

2. **Shared state conflicts with scoped context.** LangGraph passes a single, growing state object through all nodes. Our core design principle is that each sub-agent receives *only* the context relevant to its task — not the accumulated history of the entire pipeline. These two models are fundamentally opposed.

3. **Dynamic persona selection.** Sub-agents are selected based on the task at hand. LangGraph nodes are fixed functions, not dynamically instantiated based on runtime reasoning.

4. **Framework on framework.** This project's purpose is to build an orchestration framework. Using LangGraph as the foundation would mean building our orchestration logic on top of another orchestration framework's opinions, making it harder to reason about, debug, and evolve.

5. **Heavy dependency surface.** LangChain and LangGraph pull in a large number of transitive dependencies, which creates risk in environments where packages must be vetted through an internal artifactory.

**Chosen: Custom implementation in plain Python**
Gives full control over context scoping, agent selection, memory management, and pipeline state — all of which are central design concerns of this framework.

## Consequences
- We own all orchestration logic — more initial code, but no framework constraints.
- Context scoping and memory management can be designed exactly as needed.
- `litellm` must be available in org artifactory (it is a well-established, widely-used package).
- If LangGraph's design evolves to support dynamic graphs and scoped state, this decision should be revisited.
