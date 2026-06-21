# Qode Backtesting Desk — Frontend

React (Vite) + Tailwind CSS frontend for the backtesting platform.

See the **root [README.md](../README.md)** for full setup instructions
(database, backend, data ingestion, and how this connects to the API).

## Quick start (after backend is running)

```bash
npm install
cp .env.example .env
npm run dev
```

Runs on `http://localhost:3000` by default and expects the backend API at
the URL set in `.env` (`VITE_API_BASE_URL`, defaults to `http://localhost:8000`).

## Structure

```
src/
├── components/    UI components (form builders, charts, tables)
├── lib/           api.js (backend client), format.js (number/date formatting)
├── App.jsx         page layout
└── main.jsx         entrypoint
```
