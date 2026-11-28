# Smart Inventory API

## Authentication

The API uses OAuth2 Bearer access tokens and rotating refresh tokens.

### Configure token lifetimes

Set these variables in the root `.env` file:

```env
SECRET_KEY=replace-with-a-long-random-secret
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=30
```

Keep `SECRET_KEY` private and use a strong random value in deployed environments.

### Register and log in

1. Register with `POST /auth/client/register` or `POST /auth/seller/register`.
   Seller registration is public, so anyone can create a seller account.
2. Log in using `POST /auth/login` with form fields `username` (email or phone)
   and `password`.
3. The response includes `access_token`, `refresh_token`, `token_type`, and
   `expires_in` (seconds). Send the access token on protected requests:

   ```http
   Authorization: Bearer <access_token>
   ```

### Renew and revoke a session

Access tokens expire after the configured number of minutes. API clients should
refresh before expiry (using `expires_in`) by calling `POST /auth/refresh`:

```json
{"refresh_token": "<current_refresh_token>"}
```

The response contains a new access token and a new refresh token. Replace both
tokens in the client; each refresh token can be used only once. Refreshing
extends the refresh-token expiry by the configured number of days. Reuse of an
old refresh token revokes the whole token family.

To log out, call `POST /auth/logout` with the current refresh-token JSON body.
This revokes that session's refresh tokens. An already-issued access token
remains usable until it expires.

Refresh tokens are random, stored in the database only as SHA-256 hashes, and
do not require Redis. The API does not refresh tokens automatically on behalf
of clients; clients must call `/auth/refresh`. Swagger UI's **Authorize** flow
does not automatically refresh expired tokens. Refresh and logout do not use
the Bearer access token; they require the refresh token in the request body.

### Route permissions

The root and `/auth/me` routes require a valid Bearer access token. Product,
category, and inventory write routes require a seller or admin account.
Clients may access `/auth/me` but cannot write inventory. Registration and
login are public; refresh and logout require a valid refresh token. Seller
registration is intentionally public, so anyone can create a seller account.
An admin account must be provisioned outside the public registration routes.

Login and registration currently have no built-in rate limiting. Deployments
should apply request limits at an API gateway or reverse proxy.