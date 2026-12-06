import { json, getUser } from "../lib/db.mjs";

export default async (req) => {
  const user = await getUser(req);
  if (!user) return json({ detail: "Invalid token" }, 401);

  return json({
    username: user.username,
    invite_code: user.inviteCode,
    partner: user.partner,
  });
};

export const config = { path: "/api/me" };