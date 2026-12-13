/* =============================================================
   Royal AI — tarayıcı sohbeti
   Yerel llama-server'a (OpenAI uyumlu /v1/chat/completions) bağlanır.
   Model ve mesajlar kullanıcının bilgisayarından çıkmaz.
   ============================================================= */

const LS = {
  endpoint: "royalai.endpoint",
  key: "royalai.key",
  chats: "royalai.chats",
  active: "royalai.active",
};

const els = {
  list: document.getElementById("chat-list"),
  messages: document.getElementById("messages"),
  scroll: document.getElementById("chat-scroll"),
  welcome: document.getElementById("welcome"),
  input: document.getElementById("input"),
  send: document.getElementById("btn-send"),
  newBtn: document.getElementById("btn-new"),
  title: document.getElementById("chat-title"),
  chipModel: document.getElementById("chip-model"),
  chipDevice: document.getElementById("chip-device"),
  status: document.getElementById("status"),
  statusTitle: document.getElementById("status-title"),
  statusSub: document.getElementById("status-sub"),
  banner: document.getElementById("banner"),
  dialog: document.getElementById("connect-dialog"),
  endpoint: document.getElementById("endpoint"),
  apiKey: document.getElementById("api-key"),
  err: document.getElementById("connect-err"),
  menu: document.getElementById("btn-menu"),
  side: document.getElementById("side"),
  suggest: document.getElementById("suggest"),
};

/* ------------------------------------------------------------ durum */
const state = {
  chats: [],
  activeId: null,
  connected: false,
  streaming: false,
  abort: null,
  model: "",
};

/* ------------------------------------------------------- depolama */
const loadChats = () => {
  try {
    state.chats = JSON.parse(localStorage.getItem(LS.chats) || "[]");
  } catch {
    state.chats = [];
  }
  state.activeId = localStorage.getItem(LS.active);
  if (!state.chats.find((c) => c.id === state.activeId)) state.activeId = state.chats[0]?.id ?? null;
};

const saveChats = () => {
  localStorage.setItem(LS.chats, JSON.stringify(state.chats));
  if (state.activeId) localStorage.setItem(LS.active, state.activeId);
};

const newId = () => Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4);

const activeChat = () => state.chats.find((c) => c.id === state.activeId) || null;

const createChat = () => {
  const chat = { id: newId(), title: "Yeni sohbet", messages: [], created: Date.now() };
  state.chats.unshift(chat);
  state.activeId = chat.id;
  saveChats();
  renderList();
  renderChat();
  return chat;
};

/* --------------------------------------------------- markdown/md */
const escapeHtml = (s) =>
  s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

function inlineMd(text) {
  return text
    .replace(/`([^`\n]+)`/g, (_, code) => `<code>${escapeHtml(code)}</code>`)
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/(^|[\s(])\*([^*\n]+)\*/g, "$1<em>$2</em>")
    .replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
}

function renderMarkdown(src) {
  const blocks = [];
  let text = src.replace(/```(\w+)?\n?([\s\S]*?)```/g, (_, lang, code) => {
    const idx = blocks.length;
    blocks.push({ lang: (lang || "kod").toLowerCase(), code: code.replace(/\n$/, "") });
    return `\u0000BLOCK${idx}\u0000`;
  });

  const lines = text.split("\n");
  const out = [];
  let listType = null;
  let para = [];

  const flushPara = () => {
    if (para.length) {
      out.push(`<p>${inlineMd(para.join(" "))}</p>`);
      para = [];
    }
  };
  const closeList = () => {
    if (listType) {
      out.push(`</${listType}>`);
      listType = null;
    }
  };

  for (const raw of lines) {
    const line = raw.replace(/\s+$/, "");
    const blockMatch = line.match(/^\u0000BLOCK(\d+)\u0000$/);
    if (blockMatch) {
      flushPara();
      closeList();
      const b = blocks[Number(blockMatch[1])];
      out.push(
        `<div class="code-block"><div class="code-bar"><span>${escapeHtml(b.lang)}</span>` +
          `<button type="button" class="copy-code">Kopyala</button></div>` +
          `<pre><code>${escapeHtml(b.code)}</code></pre></div>`
      );
      continue;
    }
    if (!line.trim()) {
      flushPara();
      closeList();
      continue;
    }
    const h = line.match(/^(#{1,4})\s+(.*)$/);
    if (h) {
      flushPara();
      closeList();
      const level = Math.min(h[1].length + 2, 4);
      out.push(`<h${level}>${inlineMd(h[2])}</h${level}>`);
      continue;
    }
    const ul = line.match(/^\s*[-*+]\s+(.*)$/);
    const ol = line.match(/^\s*\d+[.)]\s+(.*)$/);
    if (ul || ol) {
      flushPara();
      const type = ul ? "ul" : "ol";
      if (listType !== type) {
        closeList();
        out.push(`<${type}>`);
        listType = type;
      }
      out.push(`<li>${inlineMd((ul || ol)[1])}</li>`);
      continue;
    }
    if (line.startsWith(">")) {
      flushPara();
      closeList();
      out.push(`<blockquote>${inlineMd(line.replace(/^>\s?/, ""))}</blockquote>`);
      continue;
    }
    para.push(line.trim());
  }
  flushPara();
  closeList();
  return out.join("");
}

/* ------------------------------------------------------- görünüm */
function renderList() {
  els.list.innerHTML = "";
  for (const chat of state.chats) {
    const row = document.createElement("div");
    row.className = "chat-item" + (chat.id === state.activeId ? " active" : "");
    row.innerHTML = `<span>${escapeHtml(chat.title)}</span><button class="del" title="Sil">×</button>`;
    row.addEventListener("click", (e) => {
      if (e.target.classList.contains("del")) {
        state.chats = state.chats.filter((c) => c.id !== chat.id);
        if (state.activeId === chat.id) state.activeId = state.chats[0]?.id ?? null;
        saveChats();
        renderList();
        renderChat();
        return;
      }
      state.activeId = chat.id;
      saveChats();
      renderList();
      renderChat();
      closeSide();
    });
    els.list.appendChild(row);
  }
}

function renderChat() {
  const chat = activeChat();
  els.messages.innerHTML = "";
  els.title.textContent = chat?.title || "Yeni sohbet";
  const hasMessages = !!chat?.messages.length;
  els.welcome.classList.toggle("hidden", hasMessages);
  if (chat) for (const msg of chat.messages) appendMessage(msg.role, msg.content);
  scrollBottom();
}

function appendMessage(role, content) {
  const wrap = document.createElement("div");
  wrap.className = `msg ${role}`;
  const label = role === "user" ? "SEN" : "ROYAL AI";
  wrap.innerHTML = `<div class="msg-head">${label}<button class="copy" type="button">Kopyala</button></div><div class="msg-body"></div>`;
  const body = wrap.querySelector(".msg-body");
  body.innerHTML = role === "user" ? `<p>${escapeHtml(content).replace(/\n/g, "<br>")}</p>` : renderMarkdown(content);

  wrap.querySelector(".copy").addEventListener("click", (e) => {
    navigator.clipboard.writeText(content).then(() => {
      e.target.textContent = "Kopyalandı";
      setTimeout(() => (e.target.textContent = "Kopyala"), 1400);
    });
  });
  wrap.querySelectorAll(".copy-code").forEach((btn) => {
    btn.addEventListener("click", () => {
      const code = btn.closest(".code-block").querySelector("code").textContent;
      navigator.clipboard.writeText(code).then(() => {
        btn.textContent = "Kopyalandı";
        setTimeout(() => (btn.textContent = "Kopyala"), 1400);
      });
    });
  });

  els.messages.appendChild(wrap);
  return wrap;
}

function scrollBottom() {
  els.scroll.scrollTop = els.scroll.scrollHeight;
}

function setStreaming(on) {
  state.streaming = on;
  els.send.classList.toggle("stop", on);
  els.send.innerHTML = on
    ? '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="6" width="12" height="12" rx="2"/></svg>'
    : '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><path d="M12 19V5M5 12l7-7 7 7"/></svg>';
}

/* ------------------------------------------------------ bağlantı */
function setConnected(ok, model = "") {
  state.connected = ok;
  state.model = model;
  els.status.classList.toggle("ok", ok);
  els.statusTitle.textContent = ok ? "Model hazır" : "Bağlantı yok";
  els.statusSub.textContent = ok ? model || "yerel motor" : "Uygulamayı aç";
  els.banner.hidden = ok;
  els.chipModel.textContent = ok ? model || "yerel model" : "model";
  els.chipDevice.textContent = ok ? "yerel" : "bağlı değil";
}

const baseUrl = () => {
  let url = (localStorage.getItem(LS.endpoint) || "").trim().replace(/\/+$/, "");
  if (!url) return "";
  if (!/^https?:\/\//i.test(url)) url = "http://" + url;
  return url;
};

function headers() {
  const key = localStorage.getItem(LS.key) || "";
  const h = { "Content-Type": "application/json" };
  if (key) h["Authorization"] = "Bearer " + key;
  return h;
}

const CANDIDATES = ["http://127.0.0.1:8080", "http://127.0.0.1:8081", "http://localhost:8080"];

async function probe(url, timeoutMs = 1800) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const res = await fetch(`${url}/v1/models`, { headers: headers(), signal: ctrl.signal });
    if (!res.ok) return null;
    const data = await res.json();
    return data?.data?.[0]?.id || "yerel model";
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

async function autoConnect() {
  const saved = baseUrl();
  if (saved) {
    const model = await probe(saved);
    if (model) return setConnected(true, model);
  }
  for (const url of CANDIDATES) {
    const model = await probe(url);
    if (model) {
      localStorage.setItem(LS.endpoint, url);
      return setConnected(true, model);
    }
  }
  setConnected(false);
}

/* --------------------------------------------------------- sohbet */
async function send() {
  if (state.streaming) {
    state.abort?.abort();
    return;
  }
  const text = els.input.value.trim();
  if (!text) return;

  if (!state.connected) {
    const model = await probe(baseUrl() || CANDIDATES[0]);
    if (!model) return openConnect();
    setConnected(true, model);
  }

  let chat = activeChat() || createChat();
  if (!chat.messages.length) chat.title = text.slice(0, 42) + (text.length > 42 ? "…" : "");

  chat.messages.push({ role: "user", content: text });
  saveChats();
  renderList();
  els.welcome.classList.add("hidden");
  appendMessage("user", text);

  els.input.value = "";
  autosize();
  scrollBottom();

  const bubble = appendMessage("assistant", "");
  const body = bubble.querySelector(".msg-body");
  body.innerHTML = '<span class="typing"><i></i><i></i><i></i></span>';

  setStreaming(true);
  const ctrl = new AbortController();
  state.abort = ctrl;

  let answer = "";
  let started = false;

  try {
    const res = await fetch(`${baseUrl()}/v1/chat/completions`, {
      method: "POST",
      headers: headers(),
      signal: ctrl.signal,
      body: JSON.stringify({
        messages: [
          {
            role: "system",
            content:
              "Sen Royal AI'sin; Onlyany_ tarafından yaratılmış, kullanıcının kendi bilgisayarında " +
              "çevrimdışı çalışan bir yapay zekâ asistanısın. 'Seni kim yaptı' sorusunda " +
              "'Beni Onlyany_ yarattı' de. Türkçe, doğal ve yardımcı bir dille cevap ver.",
          },
          ...chat.messages.slice(-20),
        ],
        stream: true,
        temperature: 0.7,
      }),
    });

    if (!res.ok || !res.body) throw new Error(`HTTP ${res.status}`);

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";
      for (const line of lines) {
        const trimmed = line.trim();
        if (!trimmed.startsWith("data:")) continue;
        const payload = trimmed.slice(5).trim();
        if (payload === "[DONE]") continue;
        try {
          const json = JSON.parse(payload);
          const delta = json.choices?.[0]?.delta?.content;
          if (delta) {
            answer += delta;
            if (!started) {
              started = true;
              body.innerHTML = "";
            }
            body.innerHTML = renderMarkdown(answer) + '<span class="caret"></span>';
            scrollBottom();
          }
        } catch {
          /* parça henüz tamamlanmadı */
        }
      }
    }

    if (!answer) answer = "Yanıt alınamadı. Model yüklü mü?";
    body.innerHTML = renderMarkdown(answer);
    chat.messages.push({ role: "assistant", content: answer });
    saveChats();
  } catch (err) {
    const aborted = err?.name === "AbortError";
    body.innerHTML = aborted
      ? `<p>${answer ? renderMarkdown(answer) : "Durduruldu."}</p>`
      : `<p style="color:#ff8a8a">Bağlantı hatası: ${escapeHtml(String(err.message || err))}</p>`;
    if (answer) {
      chat.messages.push({ role: "assistant", content: answer });
      saveChats();
    }
    if (!aborted) setConnected(false);
  } finally {
    setStreaming(false);
    state.abort = null;
    scrollBottom();
    attachCodeCopy();
  }
}

function attachCodeCopy() {
  els.messages.querySelectorAll(".copy-code").forEach((btn) => {
    if (btn.dataset.bound) return;
    btn.dataset.bound = "1";
    btn.addEventListener("click", () => {
      const code = btn.closest(".code-block").querySelector("code").textContent;
      navigator.clipboard.writeText(code).then(() => {
        btn.textContent = "Kopyalandı";
        setTimeout(() => (btn.textContent = "Kopyala"), 1400);
      });
    });
  });
}

/* --------------------------------------------------------- girişim */
function autosize() {
  els.input.style.height = "auto";
  els.input.style.height = Math.min(els.input.scrollHeight, 190) + "px";
}

function openConnect() {
  els.endpoint.value = baseUrl() || "http://127.0.0.1:8080";
  els.apiKey.value = localStorage.getItem(LS.key) || "";
  els.err.hidden = true;
  els.dialog.showModal();
}

async function submitConnect() {
  const url = els.endpoint.value.trim();
  if (!url) {
    els.err.textContent = "Adres gerekli.";
    els.err.hidden = false;
    return;
  }
  localStorage.setItem(LS.endpoint, url);
  localStorage.setItem(LS.key, els.apiKey.value.trim());
  const model = await probe(baseUrl(), 3500);
  if (!model) {
    els.err.textContent = "Sunucuya ulaşılamadı. Uygulamayı açtın mı? Adres doğru mu?";
    els.err.hidden = false;
    return;
  }
  setConnected(true, model);
  els.dialog.close();
}

/* ---------------------------------------------------------- olaylar */
els.send.addEventListener("click", send);
els.newBtn.addEventListener("click", () => {
  createChat();
  els.input.focus();
  closeSide();
});
els.input.addEventListener("input", autosize);
els.input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    send();
  }
});
els.suggest?.addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-prompt]");
  if (!btn) return;
  els.input.value = btn.dataset.prompt;
  autosize();
  els.input.focus();
});

document.getElementById("btn-connect").addEventListener("click", openConnect);
document.getElementById("btn-connect-2").addEventListener("click", openConnect);

els.dialog.addEventListener("close", () => {
  if (els.dialog.returnValue === "ok") submitConnect();
});

els.menu?.addEventListener("click", () => els.side.classList.toggle("open"));
const closeSide = () => els.side.classList.remove("open");

document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === "k") {
    e.preventDefault();
    createChat();
  }
  if (e.key === "Escape") closeSide();
});

/* ------------------------------------------------------------- başlat */
loadChats();
renderList();
renderChat();
autosize();
autoConnect();
setInterval(() => {
  if (!state.connected && !state.streaming) autoConnect();
}, 12000);
