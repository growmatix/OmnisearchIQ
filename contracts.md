# Growmatix Backend Contracts

## Scope
Add backend for two mocked features:
1. **Contact / Lead form** — currently saves to localStorage (`Contact.jsx`).
2. **Matix AI chat widget** — currently canned replies (`ChatWidget.jsx`).

Model: `gpt-5.4` (OpenAI via emergentintegrations, EMERGENT_LLM_KEY). Non-streaming for widget simplicity.

## API Contracts (all prefixed `/api`)

### Leads
- `POST /api/leads`
  - body: `{ name, email, company?, service?, message? }`
  - returns: `{ id, name, email, company, service, message, created_at }`
  - validation: name & email required.
- `GET /api/leads` -> `[Lead]` (newest first) — simple internal listing.

### Chat (Matix AI)
- `POST /api/chat`
  - body: `{ session_id, message }`
  - returns: `{ session_id, reply, created_at }`
  - Persists user + assistant messages to Mongo, maintains multi-turn memory per session_id.
- `GET /api/chat/{session_id}` -> `{ session_id, messages: [{role, text, at}] }`

## Data (MongoDB collections)
- `leads`: id, name, email, company, service, message, created_at
- `chat_messages`: id, session_id, role ('user'|'bot'), text, at

## Frontend integration changes
- `mock/mock.js`: keep `AI_CANNED` only as offline fallback.
- `Contact.jsx`: replace localStorage save with `POST ${API}/leads`; keep toast + demo note removed.
- `ChatWidget.jsx`: generate a persistent `session_id` (localStorage), call `POST ${API}/chat`; fall back to canned reply on error.
- API base: `` `${process.env.REACT_APP_BACKEND_URL}/api` ``.

## LLM system prompt
Matix = friendly Growmatix sales assistant. Knows services (SEO/AEO/GEO, OTT/CTV, Meta ads, AI workflows/automation), pushes free AI audit, gives contact info, concise (<=90 words), no markdown headers.
