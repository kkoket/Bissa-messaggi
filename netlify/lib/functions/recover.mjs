import { db, json } from "../lib/db.mjs";
import { phraseKey } from "../lib/phrase.mjs";

export default async (req) => {
  if (req.method !== "POST") return json({ detail: "Use POST" }, 405);

  let body;
  try {
    body = await req.json();
  } catch {
    return json({ detail: "Invalid request" }, 400);
  }

  const store = db();
  const owner = await store.get(phraseKey(body.phrase));
  if (!owner) return json({ detail: "Invalid recovery phrase" }, 401);

  const user = await store.get("users/" + owner, { type: "json" });
  if (!user) return json({ detail: "Invalid recovery phrase" }, 401);

  return json({
    username: user.username,
    token: user.token,
    invite_code: user.inviteCode,
  });
};

export const config = { path: "/api/recover" };