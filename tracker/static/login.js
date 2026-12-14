document.getElementById("login").onsubmit = async (e) => {
  e.preventDefault();
  const r = await fetch("/api/login", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ password: e.target.password.value }) });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) { document.getElementById("err").textContent = d.error || "Sign-in failed"; return; }
  const next = new URLSearchParams(location.search).get("next") || "/";
  location.href = next.startsWith("/") && !next.startsWith("//") ? next : "/";
};
