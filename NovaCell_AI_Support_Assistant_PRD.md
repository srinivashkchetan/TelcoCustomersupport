# NovaCell AI Self-Serve Support Assistant — Product Requirements Document

**Grounded Tier-1 customer support, in plain language**

| Field | Detail |
|---|---|
| **Product** | NovaCell AI Self-Serve Support Assistant (internal codename: "Nova Assist") |
| **Document type** | Product Requirements Document (PRD) |
| **Version** | 1.0 — v1 (MVP) scope |
| **Status** | Draft for review |
| **Author** | Product Management |
| **Date** | 16 June 2026 |
| **Reviewers** | Engineering, Support Ops, Data/ML, Legal & Privacy, CX Leadership |

---

## Contents

1. [Problem & Objective](#1-problem--objective)
2. [Target Users & Key Use Cases](#2-target-users--key-use-cases)
3. [Scope](#3-scope)
4. [Functional Requirements](#4-functional-requirements)
5. [Non-Functional Requirements](#5-non-functional-requirements)
6. [Success Metrics](#6-success-metrics)
7. [Risks, Assumptions & Open Questions](#7-risks-assumptions--open-questions)
8. [Future Iterations (v2+)](#8-future-iterations-v2)
9. [Chat Interface Specification (Front End)](#9-chat-interface-specification-front-end)
- [Appendix A — Escalation Triggers](#appendix-a--escalation-triggers)
- [Appendix B — Example Boundary Dialogue](#appendix-b--example-boundary-dialogue)

---

## Executive Summary

NovaCell serves roughly 4 million subscribers, and customer support is one of its largest cost centres and its lowest-scoring experience. The majority of contacts are Tier-1, self-resolvable questions — issues whose answers already exist in NovaCell's own documentation but are scattered across a public FAQ, a database of resolved tickets, and PDF user guides.

This PRD specifies an AI-powered self-serve chat assistant that lets a customer ask a plain-language question and receive a trustworthy answer drawn only from NovaCell's verified knowledge. The assistant never invents prices, policies, or facts; when it cannot answer confidently, it says so and escalates gracefully to a human.

**The v1 goal is deflection with trust**: resolve a meaningful share of Tier-1 contacts without a human, while holding a near-zero tolerance for ungrounded answers. v1 deliberately excludes any live billing or CRM access, so no personalised account data is handled — a boundary the assistant is explicitly designed to recognise and route.

### At a glance

| Dimension | v1 Summary |
|---|---|
| **What it is** | A conversational, LLM-powered self-serve assistant on web and the NovaCell app. |
| **Knowledge** | Retrieval-grounded over three sources: FAQ, resolved tickets, and PDF guides. |
| **Promise** | Every answer traces to a NovaCell source. No hallucinated prices, policies, or facts. |
| **Boundary** | No personalised/account data in v1. Such asks are acknowledged and routed. |
| **Safety net** | Confidence-based abstention and graceful human escalation with full context. |
| **Primary metric** | Tier-1 self-serve containment rate, paired with a hallucination-rate ceiling. |

---

## 1. Problem & Objective

### 1.1 Problem

Customer support at NovaCell is expensive, inconsistent, and frustrating for everyone involved:

- **Customers wait.** People queue on hold for answers a well-written FAQ could provide, because there is no single surface that answers plain-language questions reliably.
- **Agents burn out.** Skilled agents spend their time on repetitive Tier-1 tickets instead of complex, high-value cases.
- **Answers are inconsistent.** The same question can yield different answers depending on which source (or which agent) a customer happens to reach.
- **Knowledge is fragmented.** Trustworthy answers exist, but split across a public FAQ, a resolved-ticket database, and official PDF guides — none of them conversational, none unified.

The recurring Tier-1 themes are well understood and stable:

- Slow or dropped mobile data
- Confusing or unexpected charges on a bill (general explanations, not personal amounts)
- SIM / eSIM activation problems
- Roaming setup before travel
- Voice-call issues
- Basic account and app questions

### 1.2 Objective

**Deflect Tier-1 contacts with trustworthy, grounded self-serve answers — reducing support cost and wait times while raising satisfaction, without ever sacrificing accuracy.**

Concretely, v1 aims to:

- Let any subscriber resolve common Tier-1 issues in plain language, 24/7, without contacting an agent.
- Ground every answer in NovaCell's verified sources, with a hallucination rate held to a strict ceiling.
- Hand off cleanly to a human — with context — whenever the assistant is unsure or the request is out of scope.
- Let Support Ops keep knowledge current without an engineering release.

### 1.3 Why now / why this approach

The constraints below are treated as fixed inputs to this PRD, not open design questions: AI/chat is the chosen solution; answers must be grounded in NovaCell's three sources; content stays current without engineering releases; there is no live billing/CRM access in v1; and escalation to a human must be graceful and well-defined.

---

## 2. Target Users & Key Use Cases

### 2.1 Users

| User | Type | What they need from v1 |
|---|---|---|
| **NovaCell subscribers** | Primary | A fast, plain-language answer to a Tier-1 question, at any hour, without waiting on hold. |
| **Support agents** | Secondary (benefit) | Fewer repetitive Tier-1 tickets, and warm handoffs that arrive with context already gathered. |
| **Support Ops / Knowledge team** | Secondary (operator) | A way to add, edit, and retire source content and see what customers ask — without an engineering release. |
| **CX leadership** | Stakeholder | Lower cost-to-serve, higher CSAT, and confidence that answers are accurate and on-policy. |

### 2.2 Representative personas

- **"Bill-shock Ben"** — sees an unexpected charge type and wants to understand what it is and why it appears (general explanation, not his personal balance).
- **"Travel-prep Tara"** — flies abroad next week and needs to set up roaming correctly before she leaves.
- **"New-SIM Sam"** — just received an eSIM and the activation isn't working.
- **"Dropped-data Dana"** — mobile data is slow or keeps dropping and wants step-by-step troubleshooting.

### 2.3 Key use cases

| Use case | Example question | Source(s) likely used |
|---|---|---|
| Data troubleshooting | "My mobile data keeps dropping — how do I fix it?" | Guides, FAQ, tickets |
| Bill explanation (general) | "What is a pro-rata charge on my bill?" | FAQ, guides |
| SIM / eSIM activation | "My eSIM won't activate after install." | Guides, tickets |
| Roaming setup | "How do I turn on roaming before I travel to Europe?" | Guides, FAQ |
| Voice-call issues | "Calls keep failing on Wi-Fi calling." | Tickets, guides |
| Account & app basics | "How do I change my plan in the app?" | FAQ, guides |
| Boundary / out-of-scope | "What's my current balance?" | _(Declined + routed — see §4.6)_ |

---

## 3. Scope

### 3.1 In scope (v1)

- Conversational, multi-turn chat assistant on web and the NovaCell mobile app.
- Retrieval-grounded answers over the three sources: public FAQ, resolved-ticket database, and PDF user guides.
- Source attribution — each answer can show the NovaCell source(s) it was built from.
- Confidence-based abstention — the assistant says "I'm not sure" rather than guessing.
- Graceful human escalation with conversation context handed off.
- The six Tier-1 themes listed in §1.1.
- A content-management surface for Support Ops to add/edit/retire content with no engineering release.
- Per-turn feedback capture (helpful / not helpful) and conversation analytics.
- Guardrails: refuses to invent facts, refuses personalised-account requests, stays on-topic and on-policy.

### 3.2 Explicitly out of scope (v1)

| Out of scope | Why / where it goes |
|---|---|
| Live billing / CRM access; personalised account data ("my balance", "my data left") | Fixed constraint. Requires authenticated account access — deferred to v2. |
| Transactional actions (SIM swap, plan change, payments, add-ons) | v1 informs and instructs; it does not execute account changes. |
| Authentication / identity verification | Not needed for general, non-personalised answers; arrives with v2 personalisation. |
| Voice / IVR channel | v1 is text chat only. Voice is a v2+ candidate. |
| Multilingual support | v1 launches in the primary market language; localisation is v2+. |
| Agent-assist co-pilot (suggesting answers to agents in real time) | Same retrieval core, different surface — a strong v2 candidate. |
| Proactive / outbound messaging | v1 is strictly customer-initiated. |
| Tier-2/Tier-3 or complex case handling | Routed to humans via escalation. |

> **Design note:** drawing the personalised-data boundary cleanly in v1 is what makes a safe v2 personalisation effort possible later. The assistant is built to recognise — not attempt — account-specific requests.

---

## 4. Functional Requirements

_Priority key: **P0** = required for v1 launch, **P1** = strongly desired for v1, **P2** = stretch. Requirements are grouped by capability._

### 4.1 Conversational interface

| ID | Requirement | Priority |
|---|---|---|
| FR-1.1 | Provide a chat UI on web and in the NovaCell app where users ask questions in natural language. | P0 |
| FR-1.2 | Support multi-turn conversations with context carried across turns within a session. | P0 |
| FR-1.3 | Offer a small set of suggested starter prompts mapped to the six Tier-1 themes. | P1 |
| FR-1.4 | Show a typing/loading state and stream the answer as it is generated. | P1 |
| FR-1.5 | Let the user clear the conversation and start over. | P1 |

### 4.2 Grounded answering (retrieval + generation)

| ID | Requirement | Priority |
|---|---|---|
| FR-2.1 | Retrieve relevant passages from the three indexed sources (FAQ, resolved tickets, PDF guides) for each query. | P0 |
| FR-2.2 | Generate answers grounded only in retrieved NovaCell content — never from the model's open-world knowledge. | P0 |
| FR-2.3 | Never state prices, policies, fees, or specific facts that are not present in retrieved sources. | P0 |
| FR-2.4 | Attribute each answer to its source(s) so the answer is auditable and citeable to the user. | P0 |
| FR-2.5 | Prefer the most authoritative/most recent source when sources disagree, and surface the chosen source. | P1 |
| FR-2.6 | Decline to answer when no sufficiently relevant source passage is retrieved (see 4.4). | P0 |

### 4.3 Knowledge sources & content management

| ID | Requirement | Priority |
|---|---|---|
| FR-3.1 | Ingest and index all three sources: FAQ entries, resolved tickets, and PDF user guides. | P0 |
| FR-3.2 | Provide Support Ops a console to add, edit, retire, and re-publish content without an engineering release. | P0 |
| FR-3.3 | Re-index changed content automatically; publish-to-live propagation within a defined SLA (see §5). | P0 |
| FR-3.4 | Let Support Ops mark a source as authoritative or deprecated to influence retrieval/ranking. | P1 |
| FR-3.5 | Maintain version history of content changes for audit and rollback. | P1 |
| FR-3.6 | Flag low-quality or contradictory source content surfaced by analytics for Ops review. | P2 |

### 4.4 Confidence & abstention

| ID | Requirement | Priority |
|---|---|---|
| FR-4.1 | Compute a confidence/groundedness signal for every candidate answer. | P0 |
| FR-4.2 | When confidence is below threshold, abstain: clearly say it is unsure rather than guess. | P0 |
| FR-4.3 | On abstention, offer next steps: rephrase, related verified topics, or escalate to a human. | P0 |
| FR-4.4 | Make the confidence threshold configurable by Ops/PM without a code release. | P1 |

### 4.5 Escalation & human handoff

| ID | Requirement | Priority |
|---|---|---|
| FR-5.1 | Offer escalation to a human whenever the assistant abstains, the user requests it, or scope limits are hit. | P0 |
| FR-5.2 | Trigger escalation proactively after repeated failed attempts or detected user frustration. | P0 |
| FR-5.3 | Hand off with full context: transcript, detected topic, and what was already tried. | P0 |
| FR-5.4 | Route to the existing support channel (live chat / ticket / callback) per Support Ops configuration. | P0 |
| FR-5.5 | Set expectations on the handoff (e.g., availability hours, expected wait) where known. | P1 |

### 4.6 Boundary handling (no personalised data in v1)

| ID | Requirement | Priority |
|---|---|---|
| FR-6.1 | Detect requests for personalised/account-specific data (balance, usage, specific charges, plan details). | P0 |
| FR-6.2 | Politely decline such requests, explain the v1 limitation, and offer the general answer plus a route to self-service or a human. | P0 |
| FR-6.3 | Never ask for, store, or echo account credentials, full card numbers, or other sensitive PII. | P0 |
| FR-6.4 | Where a general explanation exists (e.g., "what pro-rata charges are"), give it while declining the personal specifics. | P1 |

### 4.7 Safety, feedback & observability

| ID | Requirement | Priority |
|---|---|---|
| FR-7.1 | Apply guardrails against off-topic, unsafe, abusive, or out-of-policy outputs. | P0 |
| FR-7.2 | Resist prompt-injection and attempts to make the assistant ignore grounding rules. | P0 |
| FR-7.3 | Capture per-answer feedback (helpful / not helpful) and an optional comment. | P0 |
| FR-7.4 | Log questions, retrieved sources, answers, confidence, abstentions, and escalations for analytics and audit. | P0 |
| FR-7.5 | Provide an Ops dashboard of top questions, deflection, abstention, escalation, and content gaps. | P1 |

---

## 5. Non-Functional Requirements

### 5.1 Accuracy & groundedness

- **Hallucination ceiling:** ≤ 1% of answered (non-abstained) responses contain an ungrounded or fabricated claim, measured by sampled human audit. This is the hardest constraint in the product.
- **Groundedness:** ≥ 95% of answered responses are fully supported by the cited source(s) on audit.
- **Calibrated abstention:** the assistant should abstain rather than answer wrongly; false-confidence is treated as more harmful than over-abstention in v1.

### 5.2 Latency & availability

- First token within ~2 seconds; full typical answer within ~6 seconds (p95).
- 99.5% monthly availability for the assistant service.
- Graceful degradation: if retrieval or generation fails, fall back to escalation rather than an unsupported answer.

### 5.3 Privacy & security

- No live billing/CRM access in v1; no personalised account data is read or stored.
- Do not solicit or retain sensitive PII; redact such input from logs.
- Conversation logs retained only as long as needed for analytics/quality, per a defined retention policy, with appropriate access controls and data-residency compliance.
- Comply with applicable privacy regulation; provide a clear notice that the user is talking to an AI assistant.

### 5.4 Cost

- Target a per-resolved-conversation cost materially below the blended cost of a Tier-1 agent contact (target: an order of magnitude lower).
- Track cost-per-conversation and cost-per-resolution as first-class operational metrics.
- Use retrieval and response sizing (and model selection) to keep unit cost within budget without breaching latency/accuracy targets.

### 5.5 Scalability, accessibility & maintainability

- Handle expected peak concurrency for a ~4M-subscriber base, including campaign/outage spikes, with autoscaling.
- Meet WCAG 2.1 AA accessibility for the chat surface.
- Content freshness: published content changes are live to customers within a defined SLA (target ≤ 15 minutes; see FR-3.3).

### 5.6 NFR summary

| Attribute | Target (v1) | How verified |
|---|---|---|
| Hallucination rate | ≤ 1% of answered responses | Sampled human audit |
| Groundedness | ≥ 95% fully source-supported | Sampled human audit |
| Latency (full answer) | ≤ 6s p95; first token ~2s | APM / latency monitoring |
| Availability | 99.5% monthly | Uptime monitoring |
| Content freshness | ≤ 15 min publish-to-live | Pipeline telemetry |
| Unit cost | ≪ Tier-1 agent contact cost | Cost analytics |
| Accessibility | WCAG 2.1 AA | Accessibility audit |

---

## 6. Success Metrics

### 6.1 North-star and guardrail

**North star:** Tier-1 self-serve containment rate — the share of Tier-1 sessions resolved by the assistant without human escalation. **Guardrail:** this is only counted as success when the hallucination ceiling (§5.1) holds. Deflection without trust is a failure, not a win.

### 6.2 v1 metrics & targets

| Metric | Definition | v1 target |
|---|---|---|
| Containment / deflection | Tier-1 sessions resolved without escalation | ≥ 40% (then improve) |
| Self-reported resolution | User confirms the answer solved their issue | ≥ 70% of answered |
| CSAT (bot sessions) | Post-chat satisfaction rating | ≥ 4.0 / 5.0 |
| Hallucination rate | Ungrounded claims in answered responses (audited) | ≤ 1% (hard ceiling) |
| Abstention rate | Share of queries where the bot says "not sure" | Monitored; not too high/low |
| Escalation rate | Sessions handed to a human | Healthy band; falling over time |
| Coverage | In-scope queries answered vs abstained | ≥ 75% of in-scope |
| Latency (p95) | Time to full answer | ≤ 6 seconds |
| Cost per resolution | Fully-loaded cost / resolved session | ≪ agent contact cost |

**How we'll prove v1 worked:** a containment rate at or above target with the hallucination ceiling intact, CSAT at or above 4.0, and a measurable reduction in Tier-1 contacts reaching agents — validated against a pre-launch baseline and, ideally, a controlled rollout (e.g., percentage-of-traffic or A/B).

### 6.3 Counter-metrics (watch for harm)

- **Repeat-contact rate:** did users come back or call anyway after a "resolved" bot session?
- **Escalation quality:** are handoffs arriving with usable context, or are agents re-asking everything?
- **Over-abstention:** is the bot punting on questions it should be able to answer (a coverage/content gap)?

---

## 7. Risks, Assumptions & Open Questions

### 7.1 Risks & mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Hallucination / ungrounded answers | Erodes trust; wrong info on prices/policy | Strict grounding, source attribution, abstention, sampled audits, hard ceiling metric |
| Stale or contradictory source content | Confident-but-wrong answers | Ops content console, freshness SLA, authoritative-source ranking, contradiction flags |
| Over-escalation | Limited cost/CSAT benefit | Tune confidence threshold; close content gaps surfaced by analytics |
| Under-escalation | Users stuck with a bot that can't help | Frustration/repeat-failure triggers; always-available "talk to a human" |
| Personalised-data leakage attempts | Privacy/compliance exposure | Boundary detection (FR-6), no CRM access, PII redaction, no credential capture |
| Prompt injection / jailbreak | Bypasses grounding or policy | Input/output guardrails, retrieval-only answering, adversarial testing |
| Low adoption | Benefits don't materialise | Discoverable entry points, starter prompts, fast/accurate first impressions |
| Coverage gaps in sources | Bot can't answer common asks | Gap analytics feed Ops content roadmap |

### 7.2 Assumptions

- The three sources collectively contain answers to the majority of Tier-1 questions.
- Source content is, or can be made, accurate and non-contradictory by Support Ops.
- Most Tier-1 questions can be answered without authenticated, personalised account data.
- An existing human support channel exists to receive escalations.
- Customers are willing to self-serve via chat when answers are fast and trustworthy.

### 7.3 Open questions

- What exact confidence threshold balances coverage against the hallucination ceiling at launch?
- Which existing channel(s) receive escalations, and during what hours?
- What is the agreed conversation-log retention period and data-residency requirement?
- Do we launch to 100% of traffic or a controlled rollout (A/B) to establish baseline lift?
- How are the resolved-ticket sources curated to avoid surfacing one-off or incorrect past resolutions?
- What is the precise list of "personalised data" intents the boundary detector must catch?

---

## 8. Future Iterations (v2+)

v1 deliberately establishes a safe, grounded foundation. The natural extensions build on the same retrieval core:

| Theme | Description | Horizon |
|---|---|---|
| Personalised answers | Authenticated access to billing/CRM so the assistant can answer "my balance / my usage / this charge." Requires identity verification. | v2 |
| Transactional actions | Execute account changes — SIM swap, plan change, add-ons, payments — within the chat, with confirmation. | v2 / v3 |
| Agent-assist co-pilot | Same grounded retrieval surfaced to agents to speed up Tier-1/Tier-2 handling. | v2 |
| Multilingual | Localise into additional market languages. | v2 |
| Voice / IVR | Bring grounded answering to the voice channel. | v3 |
| Proactive support | Outbound nudges (e.g., roaming setup reminders before detected travel; outage notices). | v3 |
| Smarter knowledge ops | Auto-suggested content from unanswered questions; automated gap detection and drafting. | v2+ |

---

## 9. Chat Interface Specification (Front End)

This section specifies the customer-facing chat surface that satisfies the conversational requirements in §4.1 and renders the outcomes the backend already produces — grounded answer, abstention, boundary decline, and escalation. It is deliberately thin: the front end is a **presentation layer over the existing HTTP/SSE API** (`/starters`, `/chat`, `/chat/stream`, `/feedback`, `/sessions/{id}/clear`); all grounding, confidence, and routing logic stays server-side. The surface ships in two places with one shared codebase: the **web** widget and an embedded **WebView** inside the NovaCell mobile app (FR-1.1).

### 9.1 User-interface elements

| # | Element | Purpose | Backs |
|---|---|---|---|
| UI-1 | **Launcher / entry point** | A persistent, discoverable "Ask NovaCell" button (corner-docked on web; entry tile in-app) that opens the chat panel. | Adoption (§7.1) |
| UI-2 | **AI-disclosure banner** | A clear, always-visible-on-open notice that the user is talking to an AI assistant, with a link to the privacy notice. | §5.3 |
| UI-3 | **Conversation transcript** | Scrollable message list with visually distinct user vs. assistant bubbles, timestamps, and stable ordering across turns. | FR-1.2 |
| UI-4 | **Streaming answer + typing indicator** | A "thinking" state on send, then the answer rendered token-by-token as it streams in. | FR-1.4 |
| UI-5 | **Starter-prompt chips** | Up to six tappable suggested prompts mapped to the Tier-1 themes, shown on an empty conversation and after a clear. Loaded from `/starters`. | FR-1.3 |
| UI-6 | **Composer** | Multi-line text input with a send control, character limit, disabled/blocked send while a response is streaming, and Enter-to-send (Shift+Enter for newline). | FR-1.1 |
| UI-7 | **Source attribution** | Each answered response shows the NovaCell source(s) it was built from (e.g. "FAQ-9", guide section), expandable to view the cited snippet. | FR-2.4 |
| UI-8 | **Confidence / abstention state** | When the assistant abstains, a clearly differentiated message (not styled as a confident answer) plus next-step affordances: rephrase, suggested verified topics, or talk to a human. | FR-4.2, FR-4.3 |
| UI-9 | **Boundary message** | For personalised-account requests, a distinct, non-error message that declines the specifics, offers the general explanation where one exists, and routes onward. | FR-6.2, FR-6.4 |
| UI-10 | **Escalation panel** | A "Talk to a human" affordance always reachable from the panel, plus the system-offered handoff card showing the route (live chat / ticket / callback) and expectations (hours, wait) where known. | FR-5.1, FR-5.5 |
| UI-11 | **Per-message feedback** | Thumbs up / down on each answered response with an optional free-text comment, posting to `/feedback`. | FR-7.3 |
| UI-12 | **Clear / new conversation** | A control to reset the conversation and start over, calling `/sessions/{id}/clear`. | FR-1.5 |
| UI-13 | **Error / degraded state** | If retrieval or generation fails or the API is unreachable, a graceful message that falls back to the escalation path rather than showing a broken or empty answer. | §5.2 |
| UI-14 | **Accessibility scaffolding** | Semantic roles, ARIA live region for streamed tokens, full keyboard operability, visible focus, and contrast meeting WCAG 2.1 AA. | §5.5/§5.6 |

### 9.2 Actions the user can and cannot take

**Can do (in scope for the chat surface):**

- Open and close the chat panel from the launcher, and resume the in-session conversation while it remains open.
- Type and send a plain-language question, or tap a starter-prompt chip to send it.
- Read answers as they stream, scroll back through the full session transcript, and stop/await a streaming response.
- Expand an answer's cited source(s) to see what it was grounded in (FR-2.4).
- Rate any answer helpful / not-helpful and add an optional comment (FR-7.3).
- Request a human at any time, and accept the offered escalation hand-off (FR-5.1).
- Follow abstention next-steps — rephrase, or pick a suggested verified topic (FR-4.3).
- Clear the conversation and start fresh (FR-1.5).

**Cannot do (out of scope / intentionally blocked at the UI):**

- Cannot obtain personalised or account-specific data (balance, usage, specific charges, plan details) — such asks are declined and routed, not answered (FR-6.1/6.2). The UI must not present input that implies this is supported.
- Cannot perform transactional actions (SIM swap, plan change, payments, add-ons) — v1 informs and instructs only; no action buttons that mutate an account (§3.2).
- Cannot log in / authenticate or link an account — there is no identity flow in v1 (§3.2).
- Cannot upload files, images, or attachments — text input only.
- Cannot edit, rewrite, or fabricate the assistant's cited sources, or otherwise override grounding from the client.
- Cannot send a new message while one is still streaming (composer send is disabled until the turn completes) — prevents interleaved/garbled turns.
- Cannot switch language in v1 (single market language; localisation is v2+, §3.2).
- Cannot retrieve a prior conversation after a clear or after the session ends — there is no persistent customer-facing history in v1.

### 9.3 Front-end tech stack

Chosen to pair cleanly with the existing FastAPI + SSE backend, to ship one codebase to both web and the in-app WebView, and to meet the streaming and accessibility NFRs.

| Layer | Choice | Rationale |
|---|---|---|
| **Language** | TypeScript | Type-safety across the API contract; shared types with request/response shapes. |
| **Framework** | React 18 (with Vite) | Mature, accessible component ecosystem; concurrent rendering suits token streaming; Vite gives fast builds and a small bundle for an embeddable widget. |
| **Styling** | Tailwind CSS + a headless accessible primitive library (e.g. Radix UI) | Rapid, consistent styling with accessible, unstyled primitives (dialog, focus management) to hit WCAG 2.1 AA without re-implementing a11y. |
| **State / data** | React Query (server state) + lightweight local state (Zustand or React context) | Manages `/starters`, `/feedback`, `/clear` requests, retries, and degraded-state handling; keeps transcript state simple and local. |
| **Streaming transport** | `fetch` + `ReadableStream` reading the SSE body of `POST /chat/stream` | The stream endpoint is a **POST** (carrying the message + session), so the native `EventSource` API (GET-only) is not used; the app parses the `meta` → `token*` → `done` SSE frames from the fetch stream. Non-streaming `/chat` is the fallback. |
| **Packaging / embedding** | Self-contained widget bundle for web; same build embedded in the app **WebView** | One codebase, two surfaces (FR-1.1); the widget mounts into a host page without leaking global styles. |
| **Accessibility** | WCAG 2.1 AA; ARIA live region for streamed tokens; automated checks via `axe-core` in CI | Direct §5.5/§5.6 requirement; streamed content must be announced without spamming screen readers. |
| **Testing** | Vitest + React Testing Library (unit/interaction); Playwright (end-to-end, incl. streaming and escalation paths) | Mirrors the backend's offline-testable philosophy; e2e covers the abstain/boundary/escalation states that are easy to regress. |
| **Tooling** | ESLint + Prettier; bundle served as static assets behind the existing API/CDN | Consistent quality gates; no separate runtime — static front end talks to the FastAPI service. |

> **Design note:** the front end holds no business logic that affects grounding or scope. Confidence, abstention, boundary detection, and escalation routing are decided server-side and merely *rendered* here. This keeps the hard guarantees (§5.1) enforceable in one place and lets the UI evolve without weakening them.

---

## Appendix A — Escalation Triggers

The assistant escalates to a human when any of the following occur:

- The assistant abstains (confidence below threshold) and no verified answer is available.
- The user explicitly asks to speak with a human.
- The request requires personalised account data or a transaction (out of v1 scope).
- Two or more consecutive failed attempts on the same issue, or detected user frustration.
- The topic is identified as Tier-2/Tier-3 or safety-sensitive.

On escalation, the assistant passes the transcript, detected topic, and steps already attempted to the receiving channel, and sets expectations on availability where known.

---

## Appendix B — Example Boundary Dialogue

**User:** "Why is my bill higher this month and what's my balance?"

**Assistant:** "I can't see your personal account details here, so I can't tell you your exact balance. I can explain the kinds of charges that often make a bill change — for example, pro-rata charges after a mid-cycle plan change, one-off add-ons, or out-of-bundle usage. Would you like that explanation, or shall I connect you to someone who can look at your specific account?"

_This illustrates FR-6: decline the personalised specifics, offer the grounded general explanation, and route to a human — without ever inventing the customer's numbers._
