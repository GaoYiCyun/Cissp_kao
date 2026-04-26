# Cloudflare Tunnel Deployment

This project can be published through a Cloudflare Tunnel without opening inbound ports.

## 1. Configure `.env`

Set at minimum:

- `SECRET_KEY`
- `ADMIN_PASSWORD_HASH`
- `ALLOWED_HOSTS=cissp.chapmankao.com,127.0.0.1,localhost`
- `ENFORCE_HTTPS=1`
- `TRUST_X_FORWARDED_FOR=1`
- `SESSION_COOKIE_SECURE=1`
- `WAITRESS_HOST=127.0.0.1`
- `WAITRESS_PORT=8000`
- `WAITRESS_TRUSTED_PROXY=127.0.0.1`
- `CLOUDFLARED_TUNNEL_TOKEN`

Optional, if your local DNS resolver is slow or blocked:

- `CLOUDFLARED_DNS_RESOLVER_ADDRS=1.1.1.1:53,1.0.0.1:53`
- `CLOUDFLARED_EDGE_IP_VERSION=4`

## 2. Start the local origin

```powershell
.\deploy\run_waitress.ps1
```

Or:

```powershell
.\.venv\Scripts\python.exe serve_waitress.py
```

The app should answer locally on `http://127.0.0.1:8000/healthz`.

## 3. Configure the Cloudflare Tunnel route

For hostname `cissp.chapmankao.com`, create a published application route with:

- `Path`: leave it blank
- `Service`: `http://localhost:8000`

Do not put `HTTP` into the `Path` field.

If the route is saved with `Path = HTTP`, Cloudflare will only forward requests whose URL path matches `/HTTP`. Requests like `/` or `/healthz` will miss the origin and fall through to the tunnel catch-all `http_status:404`.

## 4. Start the tunnel

```powershell
.\deploy\run_cloudflared_tunnel.ps1
```

Or run both processes together:

```powershell
.\deploy\start_tunnel_stack.ps1
```

## 5. Verify

Check both:

- Local: `http://127.0.0.1:8000/healthz`
- Public: `https://cissp.chapmankao.com/healthz`

Expected response:

```json
{"status":"ok"}
```

## Troubleshooting

- Public `404` with an empty body usually means the tunnel catch-all handled the request instead of your app. Re-check the hostname route and make sure the `Path` field is blank.
- Public `404` with the Flask security headers means the tunnel reached your app, but the requested URL does not exist in Flask.
- If `cloudflared` starts but the site still fails, confirm the tunnel token belongs to the same tunnel whose hostname route contains `cissp.chapmankao.com`.
- `WRN No ingress rules were defined...` is expected for a remotely-managed tunnel before Cloudflare pushes the route config. If you later see `Updated to new configuration ... service":"http://localhost:8000"`, the route has loaded correctly.
- `ERR Failed to initialize DNS local resolver ... lookup region1.v2.argotunnel.com: i/o timeout` means the host machine's DNS resolver did not answer in time. Add `CLOUDFLARED_DNS_RESOLVER_ADDRS=1.1.1.1:53,1.0.0.1:53` to `.env` and retry.
- This bundled `cloudflared version 2026.3.0` exposes `--dns-resolver-addrs` under `tunnel run`, not under the parent `tunnel` command. The launcher accounts for that automatically.
