import { db, json, newToken, newInviteCode } from "../lib/db.mjs";
import { newPhrase, phraseKey } from "../lib/phrase.mjs";

export default async (req) => {
  if (req.method !== "POST") return json({ detail: "Use POST" }, 405);

  let body;
  try {
    body = await req.json();
  } catch {
    return json({ detail: "Invalid request" }, 400);
  }

  const name = String(body.username ?? "").trim();
  if (!/^[A-Za-z0-9_.-]{3,30}$/.test(name)) {
    return json({ detail: "3 to 30 characters: letters, numbers, _ . -" }, 400);
  }

  const store = db();
  const key = "users/" + name.toLowerCase();

  if (await store.get(key)) {
    return json({ detail: "This username is already taken" }, 409);
  }

  const user = {
    username: name,
    token: newToken(),
    inviteCode: newInviteCode(),
    partner: null,
    convId: null,
  };
  const phrase = newPhrase();

  await store.setJSON(key, user);
  await store.set("tokens/" + user.token, name.toLowerCase());
  await store.set("codes/" + user.inviteCode, name.toLowerCase());
  await store.set(phraseKey(phrase), name.toLowerCase());

  return json({
    username: name,
    token: user.token,
    invite_code: user.inviteCode,
    recovery_phrase: phrase,
  });
};

export const config = { path: "/api/register" };