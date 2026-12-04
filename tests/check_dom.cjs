// Optional: npm install --no-save --package-lock=false jsdom@26.1.0
const { JSDOM } = require("jsdom");
const { readFileSync } = require("node:fs");
const { spawnSync } = require("node:child_process");
const assert = require("node:assert/strict");
const fixture = spawnSync(process.env.PYTHON || "python", ["tests/dom_fixture.py"], { encoding: "utf8" });
if (fixture.status !== 0) throw new Error(fixture.stderr);
const pages = JSON.parse(fixture.stdout);
const code = readFileSync("static/js/app.js", "utf8");
let checks = 0;
function equal(a, b) { assert.equal(a, b); checks++; }
function setup(html) {
  const dom = new JSDOM(html, { runScripts: "outside-only", url: "http://localhost/" });
  const { window: w } = dom;
  const requests = [], timers = new Map();
  let next = 0;
  w.setTimeout = fn => { timers.set(++next, fn); return next; };
  w.clearTimeout = id => timers.delete(id);
  w.fetch = (url, options) => new Promise(resolve => requests.push({ url, options, resolve }));
  w.confirm = () => false;
  w.eval(code);
  return { w, requests, timers, $: id => w.document.getElementById(id), dom };
}
function change(c, id, value, type = "change") {
  c.$(id).value = value;
  c.$(id).dispatchEvent(new c.w.Event(type, { bubbles: true }));
}
async function reply(c, index, body, ok = true) {
  c.requests[index].resolve({ ok, headers: { get: () => "application/json" }, json: async () => body });
  await new Promise(resolve => setImmediate(resolve));
}
const quote = (local = false) => ({ quote_token: "signed-fixture", quote: {
  resolved_address: "100 Example Street", resolved_origin: "Photographer studio",
  municipality: local ? "Montréal" : "Québec", distance_tenths: 1200,
  base_price_cents: 7500, travel_fee_cents: local ? 0 : 9000,
  price_cents: local ? 7500 : 16500, in_free_area: local,
} });
(async () => {
  const e = setup(pages.newEvent);
  equal(e.$("schedule-preview").textContent.includes("6 sessions"), true);
  change(e, "duration", "30", "input");
  equal(e.$("schedule-preview").textContent.includes("4 sessions"), true);
  change(e, "location-mode", "client");
  equal(e.$("fixed-location-fields").hidden, true);
  equal(e.$("mobile-location-fields").hidden, false);
  equal(e.$("mobile-location-fields").querySelector("input").required, true);
  e.dom.window.close();

  const f = setup(pages.fixed);
  equal(f.$("filter-message").textContent.includes("4 available"), true);
  const morning = f.w.document.querySelector('input[name="slot_id"]');
  morning.checked = true;
  morning.dispatchEvent(new f.w.Event("change", { bubbles: true }));
  equal(f.$("selected-time").textContent.includes("10:00"), true);
  change(f, "time-filter", "afternoon");
  equal(morning.checked, false);
  equal(f.$("filter-message").textContent.includes("2 available"), true);
  f.dom.window.close();

  for (const page of ["mobile", "review"]) {
    const c = setup(pages[page]);
    const form = c.w.document.querySelector("[data-travel-quote]").closest("form");
    const submit = form.querySelector('[type="submit"]');
    equal(submit.disabled, true);
    equal(c.w.document.querySelector('[name="distance_km"]'), null);
    change(c, "client-address", "100 Example Street", "input");
    equal(c.timers.size, 1);
    const idx = c.requests.length;
    c.$("calculate-travel").click();
    equal(c.$("booking-total").textContent, "Calculating…");
    await reply(c, idx, quote());
    equal(c.$("booking-total").textContent, "$165.00 CAD");
    equal(c.$("calculated-distance").textContent.includes("120.0 km"), true);
    equal(c.$("address-confirmed").required, true);
    const unconfirmed = new c.w.Event("submit", { cancelable: true });
    form.dispatchEvent(unconfirmed);
    equal(unconfirmed.defaultPrevented, true);
    c.$("address-confirmed").checked = true;
    const confirmed = new c.w.Event("submit", { cancelable: true });
    form.dispatchEvent(confirmed);
    equal(confirmed.defaultPrevented, false);
    change(c, "client-address", "200 Changed Address", "input");
    equal(c.$("travel-quote-token").value, "");
    equal(c.$("address-confirmed").checked, false);
    equal(submit.disabled, true);
    const old = c.requests.length;
    c.$("calculate-travel").click();
    change(c, "client-address", "300 Newest Address", "input");
    c.$("calculate-travel").click();
    await reply(c, old, quote());
    equal(c.$("travel-quote-token").value, "");
    await reply(c, old + 1, quote(true));
    equal(c.$("booking-total").textContent, "$75.00 CAD");
    equal(c.$("travel-fee-preview").textContent.includes("included"), true);
    change(c, "client-address", "400 Service failure", "input");
    const failure = c.requests.length;
    c.$("calculate-travel").click();
    await reply(c, failure, { error: "Service unavailable" }, false);
    equal(c.$("service-area-message").textContent, "Service unavailable");
    equal(submit.disabled, true);
    equal(c.$("travel-quote-token").value, "");
    c.dom.window.close();
  }
  const g = setup(pages.googleLogin);
  g.w.eval(readFileSync("static/js/google-signin.js", "utf8"));
  const googleForm = g.$("google-signin-form");
  let submissions = 0;
  googleForm.submit = () => { submissions++; };
  g.w.onMiniSessionGoogleSignIn(null);
  g.w.onMiniSessionGoogleSignIn({credential: ""});
  equal(submissions, 0);
  g.w.onMiniSessionGoogleSignIn({credential: "fictional-id-token"});
  equal(submissions, 1);
  equal(googleForm.method, "post");
  equal(new URL(googleForm.action).pathname, "/auth/google");
  equal(googleForm.elements.namedItem("credential").value, "fictional-id-token");
  equal(googleForm.elements.namedItem("csrf_token").value.length > 0, true);
  equal(g.w.location.href.includes("fictional-id-token"), false);
  g.dom.window.close();
  console.log(`${checks} DOM assertions passed against five rendered page states.`);
})().catch(error => { console.error(error); process.exitCode = 1; });
