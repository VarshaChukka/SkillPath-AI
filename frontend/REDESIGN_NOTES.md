# SkillPath AI frontend redesign

Replacement frontend only. Keep the existing backend, datasets, models and database. Back up the original frontend before merging. Copy the supplied frontend files over the existing frontend folder, retaining any local .env files. No new npm dependencies are required. Run `npm ci`, `npm test`, `npm run build`, then `npm run dev -- --host 127.0.0.1 --port 5173` with the backend running on port 8000. For production set VITE_API_URL to the backend origin.

All 12 pages have updated styling and/or markup. The landing preview is explicitly illustrative; authenticated dashboard data comes from the existing API. The graph uses native SVG with selection, search highlighting, zoom and scroll navigation. No backend changes are included. The existing API does not expose a reliable course completion list or dated progress history, so no persistent completion badges or historical trend charts are invented. Assessments still record scores, not automated quizzes.

Validation: 21 JS/JSX files parsed with TypeScript's syntax parser without syntax diagnostics. npm dependency installation did not complete in the execution environment; npm tests, Vite build and live browser integration remain unverified. Two UI tests were added but not executed. Run the above commands locally before deployment. Existing PostgreSQL and Docker blockers are unaffected.
