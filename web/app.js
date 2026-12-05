(function () {
  "use strict";

  const workspace = document.getElementById("workspace");
  const title = document.getElementById("workspace-title");
  const panels = Array.from(document.querySelectorAll("[data-panel]"));
  const navItems = Array.from(document.querySelectorAll(".nav-item"));
  const token = new URLSearchParams(window.location.search).get("token") || "";

  function apiUrl(path) {
    if (!token) return path;
    return path + (path.includes("?") ? "&" : "?") + "token=" + encodeURIComponent(token);
  }

  async function request(path, options) {
    const headers = Object.assign({}, (options && options.headers) || {});
    if (token) headers["X-Aven-Token"] = token;
    const response = await fetch(apiUrl(path), Object.assign({}, options || {}, { headers }));
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "İstek başarısız.");
    return payload;
  }

  function setPanel(view) {
    workspace.classList.add("visible");
    panels.forEach((panel) => panel.classList.toggle("hidden", panel.dataset.panel !== view));
    const labels = {
      home: "Hızlı işlemler", netops: "NetOps kontrolü", chat: "Aven ile sohbet",
      doctor: "Aven tanılama", android: "Android yetenekleri", plugins: "Web modülleri",
      web: "Web sayfası oku", memory: "Yerel hafıza", settings: "Ayarlar"
    };
    title.textContent = labels[view] || "Çalışma alanı";
    navItems.forEach((item) => item.classList.toggle("active", item.dataset.view === view));
    if (view === "doctor") loadDoctor();
    if (view === "android") loadCapabilities();
    if (view === "plugins") loadPlugins();
    if (view === "memory") loadStatus();
    if (view === "chat") document.getElementById("chat-input").focus();
    workspace.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function addChatMessage(role, text) {
    const log = document.getElementById("chat-log");
    const item = document.createElement("div");
    item.className = "chat-message " + role;
    const label = document.createElement("span");
    label.textContent = role === "user" ? "Sen" : "Aven";
    const body = document.createElement("p");
    body.textContent = text;
    item.append(label, body);
    log.appendChild(item);
    log.scrollTop = log.scrollHeight;
  }

  async function loadStatus() {
    try {
      const data = await request("/api/status");
      document.getElementById("version").textContent = "v" + data.version;
      document.getElementById("runtime").textContent = data.platform;
      document.getElementById("connection-state").textContent = "Aven çekirdeğine bağlı";
      document.getElementById("memory-summary").innerHTML = data.memory_records + " kayıt <b>›</b>";
      document.getElementById("memory-result").textContent =
        "Aven hafızası\n" + data.memory_records + " araştırma kaydı\n" +
        data.conversation_turns + " konuşma dönüşü\n\nSon konu: " + (data.topic || "yok");
    } catch (error) {
      document.getElementById("connection-state").textContent = error.message;
      document.getElementById("connection-dot").classList.add("offline");
    }
  }

  async function loadDoctor() {
    const target = document.getElementById("doctor-result");
    target.textContent = "Tanılama çalışıyor...";
    try { target.textContent = (await request("/api/doctor")).text; }
    catch (error) { target.textContent = error.message; }
  }

  async function loadCapabilities() {
    const target = document.getElementById("android-result");
    target.textContent = "Android yetenekleri okunuyor...";
    try { target.textContent = (await request("/api/capabilities")).text; }
    catch (error) { target.textContent = error.message; }
  }

  async function loadPlugins() {
    const target = document.getElementById("plugin-list");
    target.textContent = "Manifestler yükleniyor...";
    try {
      const data = await request("/api/plugins");
      target.replaceChildren();
      if (!data.plugins.length) { target.textContent = "Kayıtlı web modülü yok."; return; }
      data.plugins.forEach((plugin) => {
        const item = document.createElement("div");
        item.className = "plugin-item";
        item.innerHTML = "<div><b></b><small></small></div><span class=\"plugin-meta\"><i></i><em></em></span>";
        item.querySelector("b").textContent = plugin.name + " " + plugin.version;
        item.querySelector("small").textContent = plugin.description || "Aven manifesti";
        item.querySelector("i").textContent = plugin.capabilities.join(", ") || "izin yok";
        item.querySelector("em").textContent = plugin.source === "built-in" ? "Yerleşik" : "Manifest";
        target.appendChild(item);
      });
    } catch (error) { target.textContent = error.message; }
  }

  document.querySelectorAll("[data-view]").forEach((element) => {
    element.addEventListener("click", () => setPanel(element.dataset.view));
  });
  document.getElementById("close-workspace").addEventListener("click", () => workspace.classList.remove("visible"));
  document.getElementById("refresh-status").addEventListener("click", loadStatus);
  document.getElementById("open-console").addEventListener("click", () => setPanel("chat"));

  const netAction = document.getElementById("net-action");
  const netTarget = document.getElementById("net-target");
  const netPort = document.getElementById("net-port");
  const netPortLabel = document.getElementById("net-port-label");
  netAction.addEventListener("change", () => {
    const needsPort = netAction.value === "port";
    netPort.classList.toggle("hidden", !needsPort);
    netPortLabel.classList.toggle("hidden", !needsPort);
  });
  document.getElementById("netops-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    let command = netAction.value;
    if (command === "port") command += " " + netTarget.value + " " + netPort.value;
    else if (command !== "durum") command += " " + netTarget.value;
    const target = document.getElementById("net-result");
    target.textContent = "Kontrol çalışıyor...";
    try { target.textContent = (await request("/api/netops", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ request: command }) })).text; }
    catch (error) { target.textContent = error.message; }
  });

  document.getElementById("chat-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const input = document.getElementById("chat-input");
    const message = input.value.trim();
    if (!message) return;
    addChatMessage("user", message); input.value = "";
    try { addChatMessage("assistant", (await request("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ message }) })).reply); }
    catch (error) { addChatMessage("assistant", "Bağlantı hatası: " + error.message); }
  });

  document.getElementById("web-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const url = document.getElementById("web-url").value.trim();
    const result = document.getElementById("web-result");
    result.textContent = "Sayfa okunuyor...";
    try { result.textContent = (await request("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ message: "/oku " + url }) })).reply; }
    catch (error) { result.textContent = error.message; }
  });

  loadStatus();
})();
