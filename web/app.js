(function () {
  "use strict";

  const workspace = document.getElementById("workspace");
  const title = document.getElementById("workspace-title");
  const pageTitle = document.getElementById("page-title");
  const panels = Array.from(document.querySelectorAll("[data-panel]"));
  const navItems = Array.from(document.querySelectorAll(".side-nav, .mobile-nav-item"));
  const token = new URLSearchParams(window.location.search).get("token") || "";
  let assistantName = "AVEN / LOCAL";
  let userName = "USER";
  let modeLabel = "VERIFIED MODE";
  const pageTitles = {
    home: "Genel bakış",
    netops: "Network",
    chat: "Oturum",
    doctor: "Diagnostics",
    android: "Device",
    plugins: "Modules",
    web: "Web reader",
    memory: "Memory",
    settings: "Settings",
  };

  function apiUrl(path) {
    const url = new URL(path, window.location.origin);
    if (url.origin !== window.location.origin || !url.pathname.startsWith("/api/")) {
      throw new Error("Aven API yalnızca aynı kaynaktan çağrılabilir.");
    }
    if (token) url.searchParams.set("token", token);
    return url.pathname + url.search;
  }

  async function request(path, options) {
    const headers = Object.assign({}, (options && options.headers) || {});
    if (token) headers["X-Aven-Token"] = token;
    const response = await fetch(apiUrl(path), Object.assign({}, options || {}, { headers }));
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "İstek başarısız.");
    return payload;
  }

  function setPanel(view, scroll = true) {
    workspace.classList.add("visible");
    panels.forEach((panel) => panel.classList.toggle("hidden", panel.dataset.panel !== view));
    const label = pageTitles[view] || "Çalışma alanı";
    title.textContent = label;
    pageTitle.textContent = label;
    navItems.forEach((item) => item.classList.toggle("active", item.dataset.view === view));
    if (view === "doctor") loadDoctor();
    if (view === "android") loadCapabilities();
    if (view === "plugins") loadPlugins();
    if (view === "memory") loadStatus();
    if (view === "chat") {
      loadConversation();
      document.getElementById("chat-input").focus();
    }
    if (scroll) workspace.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function addChatMessage(role, text) {
    const log = document.getElementById("chat-log");
    const item = document.createElement("div");
    item.className = "chat-message " + role;
    const label = document.createElement("span");
    label.textContent = role === "user" ? userName : assistantName + " / LOCAL";
    const body = document.createElement("p");
    body.textContent = text;
    item.append(label, body);
    log.appendChild(item);
    log.scrollTop = log.scrollHeight;
  }

  function setChatStatus(text, busy = false) {
    const target = document.getElementById("chat-status");
    target.textContent = text;
    target.classList.toggle("busy", busy);
  }

  let typingBubble = null;
  function showTyping() {
    if (typingBubble) return;
    const log = document.getElementById("chat-log");
    typingBubble = document.createElement("div");
    typingBubble.className = "chat-message assistant typing-message";
    typingBubble.innerHTML = "<span>" + assistantName + " / LOCAL</span><p><i></i><i></i><i></i></p>";
    log.appendChild(typingBubble);
    log.scrollTop = log.scrollHeight;
  }

  function hideTyping() {
    if (typingBubble) typingBubble.remove();
    typingBubble = null;
  }

  async function loadConversation() {
    try {
      const data = await request("/api/conversation?limit=12");
      const log = document.getElementById("chat-log");
      if (!data.turns || !data.turns.length) return;
      log.replaceChildren();
      data.turns.forEach((turn) => {
        addChatMessage(turn.role === "user" ? "user" : "assistant", turn.text);
      });
    } catch (error) {
      setChatStatus("Geçmiş yüklenemedi: " + error.message);
    }
  }

  function formatTime(timestamp) {
    return new Date(timestamp * 1000).toLocaleTimeString("tr-TR", {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    });
  }

  function renderModeLabel(value) {
    if (value) modeLabel = value;
    const target = document.getElementById("mode-state");
    if (!target) return;
    target.textContent = modeLabel;
    target.classList.toggle("rebuild-mode", modeLabel.toUpperCase() === "REBUILD MODE");
  }

  function renderActivity(events) {
    const target = document.getElementById("activity-log");
    target.replaceChildren();
    document.getElementById("activity-count").textContent = events.length + " son işlem";
    if (!events.length) {
      target.innerHTML = "<div class=\"empty-state\">Henüz işlem kaydı yok. Bir araç çalıştırdığında burada yöntem, yol, durum ve süre görünecek.</div>";
      document.getElementById("last-event").textContent = "Sunucu olayları burada görünür.";
      return;
    }
    const latest = events[events.length - 1];
    document.getElementById("last-event").textContent = latest.detail || latest.path;
    events.slice().reverse().forEach((event) => {
      const row = document.createElement("div");
      row.className = "activity-row";
      const time = document.createElement("span");
      time.className = "activity-time";
      time.textContent = formatTime(event.created_at);
      const method = document.createElement("span");
      method.className = "activity-method";
      method.textContent = event.method;
      const detail = document.createElement("span");
      detail.className = "activity-detail";
      detail.textContent = event.detail || event.path;
      detail.title = event.path;
      const status = document.createElement("span");
      status.className = "activity-status" + (event.status >= 400 ? " error" : "");
      status.textContent = event.status + " / " + event.duration_ms + "ms";
      row.append(time, method, detail, status);
      target.appendChild(row);
    });
  }

  async function loadActivity() {
    try {
      const data = await request("/api/activity?limit=30");
      renderActivity(data.events || []);
    } catch (error) {
      document.getElementById("last-event").textContent = "Etkinlik günlüğü okunamadı: " + error.message;
    }
  }

  async function loadStatus() {
    try {
      const data = await request("/api/status");
      const resources = data.resources || {};
      if (data.engine_name) {
        document.querySelector(".brand-word").textContent = data.engine_name.toUpperCase();
        document.title = data.engine_name + " / Local operator";
      }
      if (data.assistant_name) assistantName = data.assistant_name.toUpperCase();
      if (data.user_name) {
        userName = data.user_name;
        document.getElementById("profile-name").value = data.user_name === "yerel" ? "" : data.user_name;
      }
      renderModeLabel(data.mode_label);
      document.getElementById("version").textContent = "v" + data.version;
      document.getElementById("runtime").textContent = data.platform;
      document.getElementById("address").textContent = data.address;
      document.getElementById("connection-state").textContent = "Bağlı";
      document.getElementById("connection-dot").classList.remove("offline");
      document.getElementById("metric-cpu").textContent = resources.cpu || "bilinmiyor";
      document.getElementById("metric-memory").textContent = resources.memory || "bilinmiyor";
      document.getElementById("metric-engine").textContent = resources.backend || "local-python";
      document.getElementById("metric-records").textContent = String(data.memory_records || 0);
      document.getElementById("metric-learning").textContent =
        String(resources.learned_examples || 0) + " öğrenme örneği";
      const pool = resources.last_generation?.candidate_count || resources.candidate_pool || 0;
      document.getElementById("metric-candidates").textContent = pool ? pool + " aday / CPU" : "yerel cümle üretimi";
      const memory = document.getElementById("memory-result");
      if (memory) {
        memory.textContent = "Aven hafızası\n" + data.memory_records + " araştırma kaydı\n" +
          data.conversation_turns + " konuşma dönüşü\n\nSon konu: " + (data.topic || "yok");
      }
    } catch (error) {
      document.getElementById("connection-state").textContent = "Bağlantı yok";
      document.getElementById("connection-dot").classList.add("offline");
      document.getElementById("last-event").textContent = error.message;
    }
  }

  async function loadDoctor() {
    const target = document.getElementById("doctor-result");
    target.textContent = "Tanılama çalışıyor...";
    try { target.textContent = (await request("/api/doctor")).text; }
    catch (error) { target.textContent = error.message; }
    void loadActivity();
  }

  async function loadCapabilities() {
    const target = document.getElementById("android-result");
    target.textContent = "Cihaz yetenekleri okunuyor...";
    try { target.textContent = (await request("/api/capabilities")).text; }
    catch (error) { target.textContent = error.message; }
    void loadActivity();
  }

  async function loadPlugins() {
    const target = document.getElementById("plugin-list");
    target.textContent = "Modüller okunuyor...";
    try {
      const data = await request("/api/plugins");
      target.replaceChildren();
      if (!data.plugins.length) { target.textContent = "Kayıtlı yerel modül yok."; return; }
      data.plugins.forEach((plugin) => {
        const item = document.createElement("div");
        item.className = "plugin-item";
        item.innerHTML = "<div><b></b><small></small></div><span class=\"plugin-meta\"><i></i><em></em></span>";
        item.querySelector("b").textContent = plugin.name + " " + plugin.version;
        item.querySelector("small").textContent = plugin.description || "Aven manifesti";
        item.querySelector("i").textContent = plugin.capabilities.join(", ") || "izin yok";
        item.querySelector("em").textContent = plugin.source === "built-in" ? "YERLEŞİK" : "MANIFEST";
        target.appendChild(item);
      });
    } catch (error) { target.textContent = error.message; }
    void loadActivity();
  }

  document.querySelectorAll("[data-view]").forEach((element) => {
    element.addEventListener("click", () => setPanel(element.dataset.view));
  });
  document.getElementById("close-workspace").addEventListener("click", () => workspace.classList.remove("visible"));
  document.getElementById("refresh-status").addEventListener("click", () => { void loadStatus(); void loadActivity(); });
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
    try {
      target.textContent = (await request("/api/netops", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ request: command }) })).text;
    } catch (error) { target.textContent = error.message; }
    void loadActivity();
  });

  document.querySelectorAll("[data-suggestion]").forEach((button) => {
    button.addEventListener("click", () => {
      const input = document.getElementById("chat-input");
      input.value = button.dataset.suggestion || "";
      input.dispatchEvent(new Event("input"));
      input.focus();
    });
  });

  const chatInput = document.getElementById("chat-input");
  chatInput.addEventListener("input", () => {
    chatInput.style.height = "auto";
    chatInput.style.height = Math.min(chatInput.scrollHeight, 132) + "px";
  });
  chatInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      document.getElementById("chat-form").requestSubmit();
    }
  });

  document.getElementById("chat-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const input = document.getElementById("chat-input");
    const sendButton = document.querySelector("#chat-form button");
    const message = input.value.trim();
    if (!message) return;
    addChatMessage("user", message);
    input.value = "";
    input.style.height = "auto";
    input.disabled = true;
    sendButton.disabled = true;
    showTyping();
    setChatStatus("Yerel motor yanıt oluşturuyor...", true);
    try {
      const payload = await request("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message }),
      });
      hideTyping();
      if (payload.assistant_name) assistantName = payload.assistant_name.toUpperCase();
      if (payload.user_name) userName = payload.user_name;
      renderModeLabel(payload.mode_label);
      addChatMessage("assistant", payload.reply);
      if (payload.should_exit) {
        input.disabled = true;
        sendButton.disabled = true;
        input.placeholder = "Aven kapatıldı; Termux'ta yeniden başlatabilirsin.";
        setChatStatus("Oturum kapatıldı");
      } else {
        setChatStatus("Yanıt tamamlandı · yerel hafıza güncellendi");
      }
    }
    catch (error) {
      hideTyping();
      addChatMessage("assistant", "Bağlantı hatası: " + error.message);
      setChatStatus("Gönderilemedi · yeniden dene");
    }
    finally {
      if (!input.disabled) {
        input.disabled = false;
        sendButton.disabled = false;
        input.focus();
      }
    }
    loadStatus();
    loadActivity();
  });

  document.getElementById("web-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const url = document.getElementById("web-url").value.trim();
    const result = document.getElementById("web-result");
    result.textContent = "Sayfa okunuyor...";
    try { result.textContent = (await request("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ message: "/oku " + url }) })).reply; }
    catch (error) { result.textContent = error.message; }
    void loadActivity();
  });

  document.getElementById("profile-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const input = document.getElementById("profile-name");
    const status = document.getElementById("profile-status");
    const name = input.value.trim();
    if (!name) {
      status.textContent = "Kullanıcı adı boş bırakılamaz.";
      return;
    }
    status.textContent = "Kullanıcı adı kaydediliyor...";
    try {
      const payload = await request("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: "/ad " + name }),
      });
      userName = payload.user_name || name;
      input.value = userName;
      status.textContent = "Kullanıcı adı kaydedildi.";
    } catch (error) {
      status.textContent = "Kullanıcı adı kaydedilemedi: " + error.message;
    }
  });

  void loadStatus();
  void loadActivity();
  window.setInterval(loadActivity, 2000);
})();
