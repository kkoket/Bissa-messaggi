export async function getUser(req) {
  const token = req.headers.get("x-token");
  if (!token) return null;

  const store = db();
  const username = await store.get("tokens/" + token);
  if (!username) return null;

  return await store.get("users/" + username, { type: "json" });
}