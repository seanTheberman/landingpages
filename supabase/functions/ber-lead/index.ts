// Receives quote-form leads from the BER landing pages and emails them to The Berman.
// SMTP credentials come from the tenant_configurations row for theberman.eu (hello@theberman.eu).
// Deploy: supabase functions deploy ber-lead --no-verify-jwt --project-ref srvcwpnqjyhnhyeflraj --use-api
import { CustomSmtpClient } from "./smtp.ts";

const TENANT_DOMAIN = "theberman.eu";
const LEAD_TO = "hello@theberman.eu";

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
  "Access-Control-Allow-Headers": "content-type",
};
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...cors, "Content-Type": "application/json" } });
const clean = (v: unknown, max = 200) => String(v ?? "").replace(/[\r\n]+/g, " ").trim().slice(0, max);
const esc = (s: string) => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

async function smtpConfig() {
  const url = `${Deno.env.get("SUPABASE_URL")}/rest/v1/tenant_configurations` +
    `?domain=eq.${TENANT_DOMAIN}&select=smtp_hostname,smtp_port,smtp_username,smtp_password,smtp_from&limit=1`;
  const key = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
  const r = await fetch(url, { headers: { apikey: key, Authorization: `Bearer ${key}` } });
  const rows = await r.json();
  if (!r.ok || !rows[0]) throw new Error(`tenant config not found for ${TENANT_DOMAIN}`);
  return rows[0];
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response(null, { headers: cors });
  if (req.method !== "POST") return json({ error: "method not allowed" }, 405);

  let b: Record<string, unknown>;
  try { b = await req.json(); } catch { return json({ error: "invalid json" }, 400); }
  if (b.website) return json({ ok: true }); // honeypot: bots fill the hidden field

  const isPopup = b.popup === true;
  const lead: Record<string, string> = {
    Name: clean(b.name), Phone: clean(b.phone, 40), Eircode: clean(b.eircode, 10),
    "Property type": clean(b.propertyType), Bedrooms: clean(b.bedrooms), Reason: clean(b.reason),
    "Area clicked": clean(b.area), Page: clean(b.page), URL: clean(b.url, 300),
  };
  if (isPopup) {
    lead.Name = lead.Name || "Callback request (popup)";
    lead.Reason = lead.Reason || "Callback request";
  }
  if (!lead.Phone || (!isPopup && (!lead.Name || !lead.Eircode))) return json({ error: "missing fields" }, 400);

  const rows = Object.entries(lead).map(([k, v]) =>
    `<tr><td style="padding:6px 12px;color:#555">${k}</td><td style="padding:6px 12px"><b>${esc(v || "-")}</b></td></tr>`).join("");
  const html = `<div style="font-family:Arial,sans-serif"><h2>${isPopup ? "Callback request (popup)" : "New BER quote request"}: ${esc(lead.Page)}</h2>` +
    `<table style="border-collapse:collapse">${rows}</table>` +
    `<p><a href="tel:${esc(lead.Phone.replace(/[^+\d]/g, ""))}">Call ${esc(isPopup ? lead.Phone : lead.Name)}</a></p></div>`;

  const client = new CustomSmtpClient(TENANT_DOMAIN);
  try {
    const c = await smtpConfig();
    await client.connect(c.smtp_hostname, c.smtp_port || 587);
    await client.authenticate(c.smtp_username, c.smtp_password);
    await client.send(c.smtp_from || `The Berman <${c.smtp_username}>`, LEAD_TO,
      `${isPopup ? "Callback request" : "New BER lead"}: ${lead.Page}${lead.Eircode ? ` (${lead.Eircode})` : ""} ${isPopup ? lead.Phone : lead.Name}`, html);
  } catch (e) {
    console.error("[ber-lead] send failed", e);
    return json({ error: "email failed" }, 502);
  } finally {
    await client.close();
  }
  return json({ ok: true });
});
