# Nova Assist — Web Front End

The customer-facing chat widget for [Nova Assist](../NovaCell_AI_Support_Assistant_PRD.md),
implementing the chat interface specified in **PRD §9**. It's a thin presentation
layer over the existing FastAPI service — all grounding, confidence, boundary,
and escalation logic stays server-side.

## Stack (PRD §9.3)

- **React 18 + TypeScript**, built with **Vite**
- **Tailwind CSS** + **Radix UI** (accessible dialog/focus primitives)
- **React Query** (server state: starters, feedback, clear) + **Zustand** (transcript state)
- **Streaming** via `fetch` + `ReadableStream` reading the SSE body of `POST /chat/stream`
  (the stream endpoint is a POST, so the GET-only `EventSource` API is not used)
- **Vitest** + React Testing Library (unit), **Playwright** + `axe-core` (e2e + a11y)

## Run

The widget talks to the FastAPI backend. Start the backend first:

```bash
# from the repo root
uvicorn novacell_assistant.api:app --reload   # http://127.0.0.1:8000
```

Then the front end:

```bash
cd web
npm install
npm run dev        # http://localhost:5173
```

Vite proxies `/api/*` to the backend (`NOVA_API_URL`, default `http://127.0.0.1:8000`),
so the browser stays same-origin in dev. The backend already allows the Vite
dev origin via `NOVA_CORS_ORIGINS`.

## Scripts

| Command | Purpose |
|---|---|
| `npm run dev` | Vite dev server with API proxy |
| `npm run build` | Type-check + production bundle |
| `npm run test` | Unit tests (Vitest) |
| `npm run test:e2e` | Playwright e2e + accessibility scan |
| `npm run lint` / `npm run format` | ESLint / Prettier |

## API contract

Types in `src/types.ts` mirror `novacell_assistant/api.py`. Endpoints used:
`GET /starters`, `POST /chat`, `POST /chat/stream` (SSE), `POST /feedback`,
`POST /sessions/{id}/clear`.

## Layout

```
web/
  index.html              # mounts the widget into #nova-assist-root
  src/
    main.tsx              # React + React Query bootstrap
    App.tsx               # launcher + Radix dialog (UI-1)
    types.ts              # API contract types
    lib/api.ts            # typed client incl. fetch+ReadableStream SSE parser
    store/conversation.ts # Zustand: send/stream/rate/clear orchestration
    components/
      ChatPanel.tsx        # header, disclosure, transcript, composer
      DisclosureBanner.tsx # AI-disclosure notice (UI-2)
      Transcript.tsx       # message list + aria-live region (UI-3/14)
      MessageBubble.tsx    # answer/abstain/boundary/escalation styling (UI-7/8/9)
      StarterChips.tsx     # suggested prompts from /starters (UI-5)
      Composer.tsx         # input; blocks send mid-stream (UI-6)
      SourceList.tsx       # expandable source attribution (UI-7)
      FeedbackButtons.tsx  # helpful / not-helpful (UI-11)
      EscalationCard.tsx   # human-handoff card (UI-10)
  e2e/chat.spec.ts        # Playwright smoke + axe scan
```
