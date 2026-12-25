class IRCodeFinderPanel extends HTMLElement {
  set hass(hass) {
    this._hass = hass;
    if (!this._built) this._build();
  }
  _build() {
    this._built = true;
    this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `
      <style>
        :host { display:block; padding:16px; font-family:var(--paper-font-body1_-_font-family, sans-serif); color:var(--primary-text-color); }
        h1 { font-size:20px; margin:0 0 12px; }
        .row { display:flex; gap:8px; flex-wrap:wrap; align-items:center; margin-bottom:12px; }
        button, select, input { font-size:15px; padding:8px 12px; border-radius:8px; border:1px solid var(--divider-color,#ccc);
          background:var(--card-background-color,#fff); color:var(--primary-text-color); }
        button.primary { background:var(--primary-color,#03a9f4); color:#fff; border:none; }
        button:disabled { opacity:.5; }
        .card { border:1px solid var(--divider-color,#ddd); border-radius:12px; padding:16px; margin-bottom:12px;
          background:var(--card-background-color,#fff); }
        .muted { color:var(--secondary-text-color,#666); font-size:13px; }
        .cmds { display:flex; gap:6px; flex-wrap:wrap; margin-top:8px; }
        .cmds button { font-size:13px; padding:5px 9px; }
        #status { min-height:20px; margin:8px 0; }
        pre { white-space:pre-wrap; background:var(--secondary-background-color,#f5f5f5); padding:10px; border-radius:8px; }
      </style>
      <h1>IR Code Finder</h1>
      <div class="muted" id="remote"></div>
      <div class="row">
        <select id="category">
          <option value="light">light（照明）</option>
          <option value="climate">climate（エアコン）</option>
          <option value="fan">fan（扇風機）</option>
          <option value="media_player">media_player（テレビ等）</option>
        </select>
        <input id="filter" placeholder="メーカー・型番で絞り込み" size="24">
        <span class="muted" id="count"></span>
      </div>
      <div id="status"></div>
      <div class="card" id="detail" hidden></div>
      <div id="list"></div>`;
    const $ = (id) => this.shadowRoot.getElementById(id);
    this._$ = $;
    $("category").addEventListener("change", () => this._loadCodes());
    $("filter").addEventListener("input", () => this._renderList());
    this._meta = {};
    this._loadCodes();
  }
  async _api(path, options) {
    const resp = await this._hass.fetchWithAuth(path, options);
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.message || resp.status);
    return data;
  }
  _status(msg) { this._$("status").textContent = msg; }
  async _loadCodes() {
    const cat = this._$("category").value;
    this._status("候補コード一覧を取得中…");
    try {
      const info = await this._api("/api/ir_code_finder/categories");
      this._remoteEntity = info.remote_entity;
      this._$("remote").textContent = "送信先: " + (info.remote_entity || "未設定");
      const data = await this._api("/api/ir_code_finder/files/" + cat);
      this._codes = data.codes;
      this._status("");
      this._renderList();
      this._loadMeta(cat);
    } catch (e) { this._status("エラー: " + e.message); }
  }
  async _loadMeta(cat) {
    // Fetch manufacturer/model for each code in small batches for filtering.
    const codes = [...this._codes];
    for (let i = 0; i < codes.length; i += 8) {
      if (this._$("category").value !== cat) return;
      await Promise.all(codes.slice(i, i + 8).map(async (code) => {
        const key = cat + ":" + code;
        if (this._meta[key]) return;
        try { this._meta[key] = await this._api(`/api/ir_code_finder/file/${cat}/${code}`); }
        catch (e) { /* ignore */ }
      }));
      this._renderList();
    }
  }
  _renderList() {
    const cat = this._$("category").value;
    const q = this._$("filter").value.trim().toLowerCase();
    const list = this._$("list");
    list.innerHTML = "";
    let shown = 0;
    for (const code of this._codes || []) {
      const meta = this._meta[cat + ":" + code];
      const label = meta ? `${code} ${meta.manufacturer} ${(meta.models || []).join(", ")}` : code;
      if (q && !label.toLowerCase().includes(q)) continue;
      shown++;
      const div = document.createElement("div");
      div.className = "card";
      div.innerHTML = `<b>${label}</b>
        <div class="row" style="margin:8px 0 0">
          <button class="primary">テスト送信${meta && meta.test_command ? "（" + meta.test_command + "）" : ""}</button>
          <button>詳細</button>
        </div>`;
      const [testBtn, detailBtn] = div.querySelectorAll("button");
      testBtn.addEventListener("click", () => this._send(cat, code, meta && meta.test_command));
      detailBtn.addEventListener("click", () => this._detail(cat, code));
      list.appendChild(div);
    }
    this._$("count").textContent = shown + " 件";
  }
  async _detail(cat, code) {
   try {
    const meta = this._meta[cat + ":" + code] || await this._api(`/api/ir_code_finder/file/${cat}/${code}`);
    this._meta[cat + ":" + code] = meta;
    const d = this._$("detail");
    d.hidden = false;
    d.innerHTML = `<b>${code} ${meta.manufacturer}</b>
      <div class="muted">対応モデル: ${(meta.models || []).join(", ") || "-"} / ${meta.controller}</div>
      <div class="cmds"></div>
      <div class="row">
        <input id="device-name" placeholder="機器名" size="24">
        <button class="primary" id="register">このコードで登録</button>
      </div>
      <p class="muted">入力した機器名で、Broadlinkの学習コードとして登録します。SmartIR の設定に使う場合:</p>
      <pre>${cat}:\n  - platform: smartir\n    name: ${meta.manufacturer || cat}\n    device_code: ${code}\n    controller_data: ${this._remoteEntity || "remote.rm4_pro"}</pre>`;
    d.querySelector("#register").addEventListener("click", async () => {
      try {
        const r = await this._api("/api/ir_code_finder/register", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ category: cat, code, name: d.querySelector("#device-name").value.trim() }),
        });
        this._status("登録しました: " + r.registered.name + "（" + cat + " " + code + "）");
      } catch (e) { this._status("登録エラー: " + e.message); }
    });
    const cmds = d.querySelector(".cmds");
    for (const name of meta.command_names) {
      const b = document.createElement("button");
      b.textContent = name;
      b.addEventListener("click", () => this._send(cat, code, name));
      cmds.appendChild(b);
    }
    d.scrollIntoView({ behavior: "smooth" });
   } catch (e) { this._status("エラー: " + e.message); }
  }
  async _send(cat, code, command) {
    try {
      if (!command) {
        const meta = await this._api(`/api/ir_code_finder/file/${cat}/${code}`);
        command = meta.test_command;
      }
    } catch (e) { this._status("送信エラー: " + e.message); return; }
    this._status(`送信中: ${cat} ${code} ${command} … 照明・機器の反応を見てください`);
    try {
      await this._api("/api/ir_code_finder/send", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ category: cat, code, command }),
      });
      this._status(`送信しました: ${cat} ${code} ${command}。反応しましたか？`);
    } catch (e) { this._status("送信エラー: " + e.message); }
  }
}
customElements.define("ir-code-finder-panel", IRCodeFinderPanel);
