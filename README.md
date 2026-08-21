# EchoLoop

EchoLoop is an agentic AI feedback loop platform designed for automated call center analysis and regression testing. It observes real customer interactions, understands why they failed using advanced multi-agent reasoning, reproduces the failure conditions by generating targeted adversarial scenarios, and evaluates conversational agents against those scenarios to drive continuous improvement.

## Problem Statement

Modern conversational AI and customer support agents often fail in complex real-world scenarios due to nuances like acoustic noise, overlapping speech, emotional volatility, and nuanced intents. When a failure occurs, identifying the true root cause and ensuring the agent is resilient to similar future issues is an intensive, manual, and error-prone process.

## Why EchoLoop Exists

EchoLoop automates the continuous improvement lifecycle of conversational agents. Instead of waiting for human QA teams to manually label failures and devise regression tests, EchoLoop automatically dissects failures, builds a digital twin of the challenging environment, and generates targeted regression tests.

## Core Product Idea / Feedback Loop

The platform operates on a continuous feedback loop:
1. **Observe**: Ingest real conversation transcripts and audio metadata.
2. **Understand**: Use a LangGraph multi-agent pipeline to perform root cause analysis on failures.
3. **Reproduce**: Build a Digital Twin of the customer/environment and generate an adversarial testing scenario.
4. **Evaluate**: Execute regression tests against the generated scenario.
5. **Improve**: Provide actionable insights and ensure agents do not regress on known failure modes.

## High-Level Architecture Diagram

```mermaid
graph TD
    A[Frontend UI] -->|HTTP POST| B(FastAPI Backend)
    B -->|Enqueue Job| C[(Redis Queue)]
    C -->|Dequeue| D[Python Worker]
    D -->|Run Pipeline| E{AI Core Layer}
    E -->|Analyze| F[Analyzer Node]
    E -->|Diagnose| G[Root Cause Node]
    E -->|Model| H[Digital Twin Node]
    E -->|Generate Test| I[Scenario Node]
    E -->|Results| D
    D -->|Persist| J[(PostgreSQL)]
    J -->|Read| A
```

## Detailed Architecture

EchoLoop enforces strict separation of concerns across its directories:

*   **`frontend/`**: The React presentation layer. Handles UI state, routing, and data visualization.
*   **`backend/app/`**: The FastAPI infrastructure layer. Handles API routing, Pydantic validation, Redis queueing, database ORM (SQLAlchemy), and asynchronous workers.
*   **`backend/ai_core/`**: The Agentic AI reasoning layer. A LangGraph-based workflow that manages the core AI reasoning and interaction with LLM providers.
*   **`model/`**: The future independent model/evaluation boundary. Will house the independent test harness and evaluator agents.

## End-to-End Data Flow

1.  **Frontend**: User triggers an analysis via the UI.
2.  **FastAPI**: Validates the request and returns an immediate 200 OK (status: `enqueued`).
3.  **Redis**: The job payload is pushed to an asynchronous task queue.
4.  **Worker**: A background process picks up the job.
5.  **AI Core**: The worker invokes the public boundary of the Agentic AI pipeline.
6.  **PostgreSQL**: The resulting analysis, root causes, and digital twin definitions are persisted.
7.  **Frontend**: Polls the API to display the completed results.

## AI Core Architecture

The AI Core relies on a LangGraph state machine with the following nodes:
*   **Analyzer**: Detects if a conversation failed and classifies the failure type (e.g., ASR_ERROR, NLU_ERROR).
*   **Root Cause Analysis**: Extracts the causal chain and contributing factors of the failure.
*   **Digital Twin**: Simulates the customer persona, behaviors, and acoustic environment.
*   **Scenario Generator**: Creates an adversarial scenario with specific constraints to test against the failure.

**Infrastructure:**
*   **LLM Provider Abstraction**: A unified interface for interacting with language models.
*   **Groq Provider**: The primary LLM provider utilized, specifically using `openai/gpt-oss-120b`.
*   **Structured Outputs**: Enforces strict JSON Schema adherence for deterministic reasoning.
*   **Retry/Error Handling**: Built-in exponential backoff and graceful degradation for provider rate limits.

## Backend Architecture

*   **FastAPI**: High-performance asynchronous web framework.
*   **PostgreSQL**: Primary relational datastore (with PGVector capabilities for future embedding storage).
*   **SQLAlchemy**: ORM for database interactions.
*   **Alembic**: Database migration management.
*   **Redis**: In-memory data structure store used as a message broker for background jobs.
*   **Worker**: Custom Python background worker looping over Redis queues.

## Frontend Architecture

*   **React**: Core UI library.
*   **Vite**: Next-generation frontend tooling and bundler.
*   **TypeScript**: Static typing for robust frontend development.
*   **Structure**: Organized into atomic components, domain-specific pages, API services, and centralized store.

## Docker-First Development Philosophy

EchoLoop is built with a Docker-first mindset to guarantee environment consistency across development, testing, and production. All services, tests, and dependencies are containerized.

## Docker Compose Service Architecture

The `docker-compose.yml` orchestrates the full stack:
*   `backend`: The FastAPI application server.
*   `worker`: The asynchronous task processor.
*   `db`: The PostgreSQL 16 database.
*   `redis`: The Redis 7 message broker.

## Configuration and Secrets

Configuration is managed via `.env` files.
*   **AI Core**: Requires `GROQ_API_KEY` for LLM provider access.
*   **Backend**: Requires `DATABASE_URL` and `REDIS_URL`.
*   *Security Note: `.env` files are strictly excluded from version control via `.gitignore`.*

## Testing Strategy

EchoLoop employs a comprehensive testing strategy verified inside the Docker environment:
*   **AI Core**: Unit tests for schema validation, error handling, provider integration, and mocked workflow execution.
*   **Backend**: E2E integration tests validating FastAPI routes, database CRUD, Redis queue behavior, and true asynchronous worker execution.

## Current Verified Implementation Status

*   [x] AI Core implemented
*   [x] Groq provider implemented
*   [x] Structured output verified
*   [x] FastAPI backend implemented
*   [x] PostgreSQL integrated
*   [x] Redis integrated
*   [x] Worker integrated
*   [x] AI Core → backend worker integration completed
*   [x] Docker stack verified
*   [x] AI Core tests: 10 passing
*   [x] Backend tests: 11 passing during Docker verification
*   [x] Frontend added and production build passing

## Remaining Integration Work

*   [ ] Frontend → real backend API integration is still pending
*   [ ] Riyan's independent model/evaluation component integration is still pending
*   [ ] Real evaluation harness is still pending
*   [ ] Full production E2E validation is still pending

## Engineering Decisions and Rationale

*   **Strict AI Core Boundary**: The AI reasoning layer (`backend/ai_core/`) is completely decoupled from the FastAPI infrastructure (`backend/app/`). This prevents domain logic from bleeding into transport logic and allows the AI Core to be tested independently.
*   **Custom Worker vs Celery**: A custom Redis worker loop was chosen over Celery to reduce architectural complexity and overhead for our specific queueing needs, while still providing robust retry and graceful degradation capabilities.
*   **Groq over Gemini**: Transitioned to Groq as the primary provider to leverage its native support for OpenAI-compatible API access and strict JSON Schema structured outputs.

## Development and Setup Commands

```bash
# Build the Docker stack
docker compose build

# Start all services
docker compose up -d

# Check service status
docker compose ps

# View backend logs
docker compose logs backend --tail=100

# Run AI Core tests
docker compose exec backend pytest -v ai_core/tests/

# Run Backend tests
docker compose exec backend pytest -v tests/
```

## Contribution Guidelines

1. Ensure you are working on the appropriate isolated branch (e.g., `RamKumar-Agent/backend`).
2. Adhere to the strict architectural boundaries (do not mix FastAPI code into `ai_core`).
3. Run all tests inside Docker before requesting a review.
4. Ensure `.env` secrets are never committed.

## Security Guidelines

*   Never print, log, or expose API keys.
*   All provider metadata and generation results must use internal wrappers to avoid leaking provider state or causing race conditions.
*   Dependabot or similar vulnerability scanning should be active on the repository.

## Roadmap

1. Complete the React frontend to FastAPI integration.
2. Develop the independent model/evaluation layer (`model/`).
3. Replace the static evaluation scaffold in the worker with the real evaluation harness.
4. Implement a comprehensive E2E test suite running across the entire stack.

## Final Architecture Diagram

```mermaid
graph LR
    subgraph Client
        A[React Frontend]
    end
    subgraph Infrastructure Layer
        B[FastAPI App]
        C[(PostgreSQL)]
        D[(Redis Queue)]
        E[Background Worker]
    end
    subgraph Reasoning Layer
        F[AI Core Pipeline]
        G((Groq LLM API))
    end
    subgraph Evaluation Layer
        H[Test Harness / Models]
    end

    A <-->|REST API| B
    B <--> C
    B -->|Enqueue| D
    D -->|Dequeue| E
    E <--> C
    E <-->|Invoke Pipeline| F
    F <--> G
    E -.->|Future E2E Eval| H
```
