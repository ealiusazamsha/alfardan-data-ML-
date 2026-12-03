# Local React navigation preview
From repository root, start existing pilot in one PowerShell window:
```powershell
.\.venv\Scripts\python.exe -m uvicorn pilot.api:app --host 127.0.0.1 --port 8000
```
If port 8000 is already running this pilot, reuse it; verify /docs and /api/v1/automotive/quality first. In a second PowerShell window with Node.js 22 LTS (or a compatible supported release):
```powershell
cd frontend
npm install
npm test
npm run build
npm run dev
```
Open http://localhost:3000/#/S01 and http://localhost:3000/#/S06. All 40 hash routes are derived from ui_references/README.md. Hash routing avoids server rewrite requirements. Only S06 fetches actual pilot APIs via Vite proxy; 39 routes are explicit previews, not completed business screens. No real customer data, fake KPI fallback, paid dependency or enterprise database connection. React/TypeScript/Vite with CSS and SVG charts chosen for a small first increment; charting/UI/query libraries can be introduced after integration needs are clear. No authentication; bind locally only. Original image bytes were not in registry, so visual fidelity is provisional. Lockfile must be generated and committed after npm install; build/browser validation pending. This branch includes unverified migrations 004–007 inherited from database-hardening; the UI does not require running them.

## Relational automotive increment
Follow ../enterprise/README.md to start the separate enterprise API on 8002. S05–S10 now query that API through the Vite proxy. S06 also preserves the original pilot benchmark in an expandable panel. The other 34 routes remain navigation previews. The earlier single-screen status above describes the prior increment. No build or browser test yet verified.
