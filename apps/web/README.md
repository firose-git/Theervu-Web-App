# THEERVU Web

Frontend application for THEERVU. This app is intentionally separate from the FastAPI backend in `services/api`.

## Requirements
- Node.js 24
- npm

## Local development
1. Copy `.env.example` to `.env.local`.
2. Set `NEXT_PUBLIC_API_BASE_URL` to the local FastAPI `/api/v1` base URL.
3. Run `npm install`.
4. Run `npm run dev`.
5. Open `http://localhost:3000`.

## Quality checks
- `npm run lint`
- `npm run typecheck`
- `npm run build`

## Architecture boundaries
- `src/app`: routes and route layouts.
- `src/components`: shared visual components.
- `src/features`: feature-specific application logic.
- `src/lib/api`: browser-to-API client only.
- `src/messages`: Tamil and English message resources.
- `services/api`: backend implementation; do not move backend code into this app.

## Important implementation status
The current pass creates the frontend foundation and screen shells. Login, registration, admin authentication, case persistence, uploads, AI processing and live chatbot answers are NOT connected. Do not treat the visual forms as working authentication. Connect them only after matching the existing FastAPI schemas and security/session design.

Never place database passwords, service-role keys, signing secrets or private storage credentials in browser code or `NEXT_PUBLIC_*` variables.