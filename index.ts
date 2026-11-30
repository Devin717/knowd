// Knowd — delete account
// Lets a signed-in person permanently delete their own account from inside the app.
//  1. Cancels any Stripe subscription on homes they own (so they're never billed again)
//  2. Hands each home they own to the next adult, or deletes the home if nobody else is in it
//  3. Deletes their login and everything tied to it
// Uses the STRIPE_SECRET_KEY secret you already added for the webhook.
// Keep "Verify JWT" ON for this function.

import Stripe from "npm:stripe@17.7.0";
import { createClient } from "npm:@supabase/supabase-js@2";

const stripe = new Stripe(Deno.env.get("STRIPE_SECRET_KEY")!);
const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });
const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const reply = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...CORS, "Content-Type": "application/json" } });

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  if (req.method !== "POST") return reply({ error: "Method not allowed" }, 405);

  // Who is asking?
  const token = (req.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
  const { data: auth, error: authErr } = await db.auth.getUser(token);
  if (authErr || !auth?.user) return reply({ error: "Please sign in again." }, 401);
  const uid = auth.user.id;

  let body: { confirm?: string } = {};
  try { body = await req.json(); } catch (_e) { /* empty */ }
  if (body.confirm !== "DELETE") return reply({ error: "Type DELETE to confirm." }, 400);

  // 1. Stop billing on every home they own
  try {
    const { data: owned } = await db.from("members").select("household_id").eq("user_id", uid).eq("role", "owner");
    const ids = (owned || []).map((r) => r.household_id);
    if (ids.length) {
      const { data: bills } = await db.from("billing").select("plan, stripe_subscription_id").in("household_id", ids);
      for (const b of bills || []) {
        if (!b.stripe_subscription_id || b.plan === "comp") continue;
        const sub = await stripe.subscriptions.retrieve(b.stripe_subscription_id);
        if (["canceled", "incomplete_expired"].includes(sub.status)) continue;
        // Clear the home link first so the webhook doesn't try to update a home that's about to be gone
        await stripe.subscriptions.update(sub.id, { metadata: { household_id: "" } });
        await stripe.subscriptions.cancel(sub.id);
      }
    }
  } catch (e) {
    console.error("stripe cancel failed", e);
    return reply({ error: "We couldn't cancel your subscription, so nothing was deleted. Try again in a minute." }, 500);
  }

  // 2. Hand off or delete their homes
  const { data: result, error: rpcErr } = await db.rpc("finish_account_deletion", { p_uid: uid });
  if (rpcErr) {
    console.error("finish_account_deletion failed", rpcErr);
    return reply({ error: "Something went wrong. Nothing was deleted. Try again." }, 500);
  }

  // 3. Delete the login (taps, messages and the rest are removed with it)
  const { error: delErr } = await db.auth.admin.deleteUser(uid);
  if (delErr) {
    console.error("deleteUser failed", delErr);
    return reply({ error: "Almost done, but we couldn't remove your login. Tap Delete again." }, 500);
  }
  return reply({ ok: true, ...(result as object) });
});
