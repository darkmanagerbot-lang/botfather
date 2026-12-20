# Temporary in-memory OAuth handoff. For production, replace with DB-backed,
# expiring one-time sessions; never use a predictable user ID as OAuth state.
PENDING = {}
