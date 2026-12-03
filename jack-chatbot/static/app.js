(() => {
  const log = document.getElementById("log");
  const form = document.getElementById("composer");
  const input = document.getElementById("input");
  const sendBtn = form.querySelector(".send");
  const courseList = document.getElementById("courses");

  let sessionId = newId();
  let busy = false;

  function newId() {
    try {
      if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
    } catch (e) { /* fall through */ }
    return "s" + Math.random().toString(36).slice(2) + Date.now().toString(36);
  }

  // ---------- rendering ----------
  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  // turn urls in plain text into links without using innerHTML
  function linkify(parent, text) {
    const re = /(https?:\/\/[^\s]+|www\.[^\s]+)/g;
    let last = 0, m;
    while ((m = re.exec(text))) {
      let url = m[0], trailing = "";
      const punct = url.match(/[.,;:!?)]+$/);
      if (punct) { trailing = punct[0]; url = url.slice(0, -trailing.length); }
      parent.append(text.slice(last, m.index));
      const a = el("a", "", url);
      a.href = url.startsWith("http") ? url : "https://" + url;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      parent.append(a, trailing);
      last = m.index + m[0].length;
    }
    parent.append(text.slice(last));
  }

  function botRow() {
    const row = el("div", "row bot");
    row.append(el("span", "avatar", "J"));
    row.firstChild.setAttribute("aria-hidden", "true");
    const stack = el("div", "stack");
    row.append(stack);
    return { row, stack };
  }

  function bubble(text) {
    const b = el("div", "bubble");
    linkify(b, text);
    return b;
  }

  function card(msg) {
    const c = el("div", "card" + (msg.layout === "list" ? " list" : ""));
    c.append(el("div", "course", msg.title), el("div", "heading", msg.heading));
    if (msg.rows && msg.rows.length) {
      const dl = el("dl");
      msg.rows.forEach(([label, value]) => {
        const line = el("div", "line");
        line.append(el("dt", "", label), el("dd", "", value));
        dl.append(line);
      });
      c.append(dl);
    }
    if (msg.text) {
      const note = el("p", "note");
      linkify(note, msg.text);
      c.append(note);
    }
    return c;
  }

  function addUser(text) {
    const row = el("div", "row user");
    row.append(bubble(text));
    log.append(row);
    scrollDown();
  }

  function clearChips() {
    log.querySelectorAll(".chips").forEach((n) => n.remove());
  }

  function addBot(messages, quickReplies) {
    const { row, stack } = botRow();
    messages.forEach((m) => stack.append(m.type === "card" ? card(m) : bubble(m.text)));
    log.append(row);
    if (quickReplies && quickReplies.length) {
      const chips = el("div", "chips");
      quickReplies.forEach((label) => {
        const b = el("button", "chip", label);
        b.type = "button";
        b.addEventListener("click", () => send(label));
        chips.append(b);
      });
      log.append(chips);
    }
    scrollDown();
  }

  function scrollDown() { log.scrollTop = log.scrollHeight; }

  function showTyping() {
    const { row, stack } = botRow();
    const t = el("div", "bubble typing");
    t.append(el("i"), el("i"), el("i"));
    stack.append(t);
    row.dataset.typing = "1";
    log.append(row);
    scrollDown();
    return row;
  }

  function markActiveCourse(stream) {
    const ctx = document.getElementById("ctx");
    let label = "";
    courseList.querySelectorAll("button").forEach((b) => {
      const on = b.dataset.id === stream;
      b.setAttribute("aria-pressed", String(on));
      if (on) {
        label = b.dataset.code;
        const group = b.closest("details");
        if (group) group.open = true;
      }
    });
    ctx.textContent = label ? "Asking about " + label : "";
    ctx.hidden = !label;
  }

  // ---------- chat ----------
  async function send(text) {
    text = text.trim();
    if (!text || busy) return;
    busy = true;
    sendBtn.disabled = true;
    clearChips();
    addUser(text);
    input.value = "";
    const typing = showTyping();
    const started = Date.now();

    let data;
    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId, message: text }),
      });
      data = await res.json();
      if (!res.ok) throw new Error(data.error || "Request failed");
    } catch (err) {
      data = {
        messages: [{ type: "text", text: "I can't reach the server right now. Check that it is running and try again." }],
        quick_replies: [],
      };
    }

    // keep the typing dots up for a moment so the reply doesn't feel abrupt
    await new Promise((r) => setTimeout(r, Math.max(0, 450 - (Date.now() - started))));
    typing.remove();
    addBot(data.messages, data.quick_replies);
    if ("stream" in data) markActiveCourse(data.stream);
    busy = false;
    sendBtn.disabled = false;
    input.focus();
  }

  function welcome() {
    log.replaceChildren();
    addBot(
      [{ type: "text", text: "Hi, I'm Jack. I can tell you about the programs offered, admission, fees, placements, class timings, hostel, mess and fests. Pick a topic or type your question." }],
      ["Show all programs", "Class timings", "Hostel facilities", "Mess timings", "Which fests happen?"]
    );
    markActiveCourse(null);
  }

  // ---------- setup ----------
  form.addEventListener("submit", (e) => { e.preventDefault(); send(input.value); });

  document.querySelectorAll("[data-ask]").forEach((b) =>
    b.addEventListener("click", () => send(b.dataset.ask)));

  document.getElementById("reset").addEventListener("click", () => {
    sessionId = newId();
    welcome();
  });

  fetch("/api/info")
    .then((r) => r.json())
    .then((info) => {
      document.getElementById("college-name").textContent = info.college;
      document.title = "Jack, " + info.college + " help desk";
      info.courses.forEach((group, i) => {
        const details = el("details", "school");
        details.open = i === 0;
        details.append(el("summary", "", group.school));
        const ul = el("ul");
        group.courses.forEach((c) => {
          const li = el("li");
          const b = el("button");
          b.type = "button";
          b.dataset.id = c.id;
          b.dataset.code = c.code;
          b.setAttribute("aria-pressed", "false");
          b.append(el("span", "code", c.code), el("span", "full", c.name));
          b.addEventListener("click", () => send(c.code));
          li.append(b);
          ul.append(li);
        });
        details.append(ul);
        courseList.append(details);
      });
      welcome();
    })
    .catch(() => {
      addBot([{ type: "text", text: "I can't reach the server right now. Check that it is running and refresh the page." }], []);
    });
})();
