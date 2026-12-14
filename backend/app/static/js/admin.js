// Admin pages ke helpers (api.js ke baad load hota hai)
const $ = (id) => document.getElementById(id);

function h(tag, text, cls) {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;   // textContent => HTML injection nahi hoti
  if (cls) e.className = cls;
  return e;
}

function fmt(v) {
  return "Rs. " + Number(v).toLocaleString("en-IN", { minimumFractionDigits: 2 });
}

function say(id, text, ok) {
  const m = $(id);
  m.textContent = text;
  m.className = "msg " + (ok ? "ok" : "error");
}

// JSON ya khaali (204) dono response sambhalta hai
async function call(path, method, body) {
  const opt = { method: method || "GET" };
  if (body !== undefined) opt.body = JSON.stringify(body);
  const res = await apiFetch(path, opt);
  let data = null;
  try { data = await res.json(); } catch (e) {}
  return { ok: res.ok, status: res.status, data: data };
}

async function openReceipt(billId) {
  const w = window.open("", "_blank");
  const res = await apiFetch("/bills/" + billId + "/receipt");
  if (!res.ok) { if (w) w.close(); alert("Receipt nahi mili"); return; }
  w.location = URL.createObjectURL(await res.blob());
}

// Har admin page isse shuru hota hai: nav, logout, aur sirf admin ko entry
async function adminInit() {
  document.querySelectorAll("a[data-nav]").forEach((a) => {
    if (a.getAttribute("href") === location.pathname) a.classList.add("active");
  });
  $("logoutBtn").addEventListener("click", logout);
  const res = await apiFetch("/auth/me");
  if (!res.ok) { window.location.href = "/login"; return null; }
  const me = await res.json();
  if (me.role !== "admin") { window.location.href = "/app"; return null; }
  $("who").textContent = me.name + " (admin)";
  return me;
}
