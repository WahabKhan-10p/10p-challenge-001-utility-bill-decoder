# HTTP headers and deployment hardening

## Target response headers (verify with ZAP and curl -I)
| Header | Value (adjust the CSP to what the UI really loads) |
|---|---|
| Strict-Transport-Security | `max-age=31536000; includeSubDomains` (HTTPS deployments only) |
| Content-Security-Policy | `default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'`. Streamlit needs WebSocket (`connect-src 'self' wss:`) and inline styles; test before tightening |
| X-Content-Type-Options | `nosniff` |
| X-Frame-Options | `DENY` (or rely on CSP frame-ancestors) |
| Referrer-Policy | `strict-origin-when-cross-origin` or `no-referrer` |
| Permissions-Policy | `camera=(self), microphone=(), geolocation=()` (camera only if photo capture is used) |
| Cross-Origin-Opener-Policy | `same-origin` |
| Cache-Control on API responses carrying bill data | `no-store` |
Also: remove `Server`/`X-Powered-By` banners; cookies `Secure; HttpOnly; SameSite=Lax/Strict`.

## Deployment checklist
- Debug/dev mode off; production build; error details hidden.
- Only the app port exposed; no directory listing; the cache, logs and `.env` live outside any served path.
- Secrets live in the platform's secret store, not baked into images.
- HTTPS enforced (redirect HTTP → HTTPS).
- If the host can't set headers (e.g. a bare Streamlit Community Cloud deployment), document it as a known limitation, or front it with a proxy that can (Caddy example):
  ```
  example.com {
    reverse_proxy localhost:8501
    header {
      Strict-Transport-Security "max-age=31536000; includeSubDomains"
      X-Content-Type-Options nosniff
      X-Frame-Options DENY
      Referrer-Policy strict-origin-when-cross-origin
      -Server
    }
  }
  ```
- The public demo uses a **separate API key with a low spend limit** set in the provider console.
