// Tokens browser ki localStorage mein rakhte hain
function saveTokens(t) {
  localStorage.setItem("access_token", t.access_token);
  localStorage.setItem("refresh_token", t.refresh_token);
}

function clearTokens() {
  localStorage.removeItem("access_token");
  localStorage.removeItem("refresh_token");
}

// FastAPI ka error (string ya list) ko padhne layak text mein badalna
function errorText(data) {
  if (!data || !data.detail) return "Something went wrong";
  if (typeof data.detail === "string") return data.detail;
  return data.detail.map((d) => d.msg).join(", ");
}

// Access token expire ho jaye to refresh token se naya lena
async function refreshAccessToken() {
  const rt = localStorage.getItem("refresh_token");
  if (!rt) return false;
  const res = await fetch(window.API_BASE + "/auth/refresh", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: rt }),
  });
  if (!res.ok) {
    clearTokens();
    return false;
  }
  saveTokens(await res.json());
  return true;
}

// Har protected API call isi se hogi: token lagata hai, 401 par ek baar refresh try karta hai
async function apiFetch(path, options = {}, retry = true) {
  const headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
  const token = localStorage.getItem("access_token");
  if (token) headers["Authorization"] = "Bearer " + token;
  const res = await fetch(window.API_BASE + path, Object.assign({}, options, { headers }));
  if (res.status === 401 && retry && (await refreshAccessToken())) {
    return apiFetch(path, options, false);
  }
  return res;
}

async function logout() {
  const rt = localStorage.getItem("refresh_token");
  if (rt) {
    try {
      await fetch(window.API_BASE + "/auth/logout", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: rt }),
      });
    } catch (e) {}
  }
  clearTokens();
  window.location.href = "/login";
}

// Dark / light theme toggle
document.addEventListener("DOMContentLoaded", () => {
  const btn = document.getElementById("themeToggle");
  if (!btn) return;
  btn.addEventListener("click", () => {
    const root = document.documentElement;
    const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    localStorage.setItem("theme", next);
  });
});
