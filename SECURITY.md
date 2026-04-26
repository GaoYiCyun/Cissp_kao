# Security Policy

This project is intended to be published with secrets and local data excluded.

## Do not commit

- `.env`
- database files under `data/`
- translation caches and audit outputs under `data/`
- `instant_quiz_state/`
- build artifacts such as `build/`, `dist/`, `*.exe`, and `*.spec`
- tunnel tokens, API keys, or password hashes that are meant to stay local

## Runtime guidance

- Use a strong random `SECRET_KEY` in production.
- Prefer `ADMIN_PASSWORD_HASH` over plain `ADMIN_PASSWORD`.
- Keep `OPENAI_API_KEY` in your local environment or `.env`, never in source control.
- For public deployment, use a production WSGI server instead of the Flask development server.

## If something leaks

Rotate the exposed secret immediately, invalidate related sessions or tokens, and replace the leaked value in your local `.env`.

