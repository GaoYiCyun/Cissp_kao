# Caddy + Waitress Deployment

This project can be deployed with a free stack:

- Cloudflare Free for DNS and proxying
- Caddy for reverse proxy and TLS
- Waitress for the Python WSGI server

## 1. Install dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 2. Configure `.env`

Start from `.env.example` and set at minimum:

- `SECRET_KEY`
- `ADMIN_PASSWORD_HASH`
- `ALLOWED_HOSTS`
- `ENFORCE_HTTPS=1`
- `SESSION_COOKIE_SECURE=1`
- `WAITRESS_HOST=127.0.0.1`
- `WAITRESS_PORT=8000`
- `WAITRESS_TRUSTED_PROXY=127.0.0.1`

Example:

```env
ALLOWED_HOSTS=your-domain.example,www.your-domain.example
ENFORCE_HTTPS=1
SESSION_COOKIE_SECURE=1
WAITRESS_HOST=127.0.0.1
WAITRESS_PORT=8000
WAITRESS_TRUSTED_PROXY=127.0.0.1
```

## 3. Run Waitress

```powershell
.\deploy\run_waitress.ps1
```

Or:

```powershell
.\.venv\Scripts\python.exe serve_waitress.py
```

## 4. Configure Caddy

Copy `deploy/Caddyfile.example` to your real Caddy config and replace:

- `{$SITE_ADDRESS}` with your domain
- `{$ACME_EMAIL}` with your email

Example:

```caddyfile
{
email you@example.com
}

your-domain.example, www.your-domain.example {
    encode zstd gzip
    reverse_proxy 127.0.0.1:8000
}
```

Run Caddy from this repo:

```powershell
.\deploy\run_caddy.ps1
```

Run both windows together:

```powershell
.\deploy\start_stack.ps1
```

## 5. Point DNS

Point your domain to the server IP.

If using Cloudflare:

- Create an `A` record for the server
- Turn proxying on for the public hostname
- Use Full (strict) SSL/TLS mode

## 6. Firewall

- Open inbound `80` and `443`
- Do not expose Waitress directly
- Keep `8000` bound to `127.0.0.1`

## 7. Health check

The app exposes:

```text
/healthz
```

Use it for reverse proxy or uptime checks.
