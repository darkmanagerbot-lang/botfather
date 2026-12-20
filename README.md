# VK FACTORY

VK FACTORY — VK community bot with a guided community-creation wizard. Temporary local database: SQLite.

## Included
- VK Long Poll bot (`vkbottle`) with DM menu.
- Step-by-step creation wizard: title, description, community type, confirmation.
- VK OAuth authorization hand-off.
- Community creation via `groups.create`.
- Description update via `groups.edit`.
- Result page with a link to the created community.
- “My communities” list stored in SQLite.

## Setup
1. Register a VK application suitable for the OAuth flow and configure its redirect URI.
2. Deploy this app on a public HTTPS host.
3. Set environment variables from `.env.example`.
4. Install dependencies: `pip install -r requirements.txt`.
5. Run: `python main.py`.

`VK_FACTORY_TOKEN` is the token of the FACTORY community, used only for the factory bot's Long Poll. The user's VK OAuth access token is exchanged server-side and used for the creation request; it is not sent to chat or saved in SQLite.

## Important limitations / production hardening
- VK OAuth application types and supported authorization flows vary. Verify the current VK ID/OAuth requirements for your registered app; the legacy `oauth.vk.com/authorize` code flow may not be enabled for every app.
- OAuth state is random and one-time in this sample, but stored in process memory. Use DB-backed state with expiry for multiple workers/restarts.
- Do not deploy multiple web workers with in-memory state.
- The callback currently displays the result in the browser. Sending the result back into VK chat requires storing a VK user token or using a separate notification mechanism; no user token is persisted here.
- The new community is created, but enabling its bot/Long Poll requires a community access token and separate community settings/authorization. This project does not pretend the community is already running as an automated bot.
- SQLite on ephemeral hosting can be lost on redeploy. Attach a persistent volume and point DB_PATH to it.
- Never ask users to paste passwords, SMS codes, or access tokens into chat.
