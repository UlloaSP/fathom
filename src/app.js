/* La aplicación del track: mapa, ejercicios, índice de la API y editor integrado.
 * main.js la arranca con los datos de /api/track y la configuración del servidor. */

export function startApp(DATA, SERVER) {
  const EX = DATA.exercises;
  const STATUS = DATA.progress.status;
  const ORDER = DATA.levels.flatMap(l => l.exercises);
  const MARK = { completado: "●", disponible: "○", bloqueado: "·" };
  const STATUS_LABEL = { completado: "Completado", disponible: "Disponible", bloqueado: "Faltan requisitos" };
  const main = document.getElementById("main");
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch { /* sin almacenamiento */ } },
  };

  /* ---------- Tema ---------- */
  const savedTheme = store.get("clingo-track-theme");
  if (savedTheme) document.documentElement.dataset.theme = savedTheme;

  /* ---------- Mapa lateral ---------- */
  function renderRail(current) {
    const nav = document.getElementById("rail-nav");
    const done = Object.values(STATUS).filter(s => s === "completado").length;
    nav.innerHTML = `
      <a class="rail-link" href="#/" ${current === "home" ? 'aria-current="page"' : ""}>Inicio <span style="color:var(--muted)">(${done}/${ORDER.length})</span></a>
      <a class="rail-link" href="#/api" ${current === "api" ? 'aria-current="page"' : ""}>Índice de la API</a>
      ${DATA.levels.map(l => `
        <div class="rail-level">
          <h2>${l.number}. ${esc(l.title)}</h2>
          <ol>${l.exercises.map(slug => {
            const st = STATUS[slug];
            const cur = slug === current ? 'aria-current="page"' : "";
            return `<li class="rail-ex"><a href="#/e/${slug}" ${cur} title="${esc(EX[slug].title)}: ${STATUS_LABEL[st]}">
              <span class="mark ${st}" aria-hidden="true">${MARK[st]}</span>
              <span class="${st === "bloqueado" ? "locked-name" : ""}">${EX[slug].atom}</span></a></li>`;
          }).join("")}</ol>
        </div>`).join("")}
      <button class="theme-btn" id="theme-btn" type="button">Cambiar a tema ${isDark() ? "claro" : "oscuro"}</button>`;
    document.getElementById("theme-btn").addEventListener("click", () => {
      const next = isDark() ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      store.set("clingo-track-theme", next);
      renderRail(current);
    });
  }
  function isDark() {
    const t = document.documentElement.dataset.theme;
    return t ? t === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  }
  const rail = document.getElementById("rail");
  const toggle = document.getElementById("rail-toggle");
  toggle.addEventListener("click", () => {
    const open = rail.classList.toggle("open");
    toggle.setAttribute("aria-expanded", String(open));
  });

  /* ---------- Portada ---------- */
  function nextSlug() { return ORDER.find(s => STATUS[s] === "disponible"); }

  function renderHome() {
    const p = DATA.progress;
    const next = nextSlug();
    const answerAtoms = p.answer.map((a, i) => {
      const pred = a.slice(0, a.indexOf("("));
      const atom = a.slice(a.indexOf("(") + 1, -1);
      const slug = ORDER.find(s => EX[s].atom === atom);
      return `<a class="atom atom-in ${pred}" href="#/e/${slug}" style="animation-delay:${180 + i * 45}ms" title="${esc(EX[slug].title)}">${esc(a)}</a>`;
    }).join("");
    const endDelay = 180 + p.answer.length * 45 + 120;
    const totalWords = ORDER.reduce((n, s) => n + (EX[s].words || 0), 0);
    const totalTests = ORDER.reduce((n, s) => n + (EX[s].nTests || 0), 0);
    main.innerHTML = `
      <header class="home-head">
        <h1>La API de Python de clingo, a fondo</h1>
        <p>${ORDER.length} ejercicios en ${DATA.levels.length} niveles, del primer <code>Control</code> a un propagador escrito por ti.
        Cada uno trae una explicación larga de cómo funciona por dentro, una plantilla y tests que ejecutas en tu máquina.</p>
      </header>

      <div class="solver" role="group" aria-label="Tu progreso calculado por clingo">
        <section>
          <h2>progreso.lp</h2>
          <p class="solver-comment">% ${p.n_exercises} hechos ejercicio/1 y ${p.n_requires} requiere/2, leídos de config.json</p>
          ${DATA.hero.facts}
          <div class="gap"></div>
          ${DATA.hero.rules}
        </section>
        <section aria-live="off">
          <h2>salida de clingo ${esc(DATA.version)}</h2>
          <div class="out">
            <span class="line dim">Solving...</span>
            <span class="line">Answer: 1</span>
            <div class="atoms">${answerAtoms}</div>
            <span class="line sat atom-in" style="animation-delay:${endDelay}ms">SATISFIABLE</span>
          </div>
        </section>
      </div>
      <p class="solver-note">No es una ilustración: el servidor del track resuelve este programa con clingo cada vez que pasas los tests de un ejercicio, y los átomos de la salida son tu estado real. Pulsa cualquiera para abrir su ejercicio.</p>

      ${next ? `<a class="cta" href="#/e/${next}">Continuar con ${esc(EX[next].title)} <small>${EX[next].atom}</small></a>`
             : `<p class="cta" style="background:var(--true)">Track completado</p>`}

      <ol class="steps" aria-label="Cómo se trabaja cada ejercicio">
        <li><h3>Lee la introducción</h3><p>Es el deep dive: qué hace cada llamada, qué pasa por dentro y dónde están las trampas. En total, unas ${Math.round(totalWords / 1000)} mil palabras.</p></li>
        <li><h3>Escribe tu solución</h3><p>En el editor de esta web o en tu editor de siempre. Los dos escriben en el mismo fichero de <code>exercises/&lt;ejercicio&gt;/</code>, que ya trae las firmas.</p></li>
        <li><h3>Ejecuta los tests</h3><p>Con el botón del editor, con <kbd>Ctrl</kbd> <kbd>Enter</kbd> o con <code>python track.py test &lt;ejercicio&gt;</code>. Son ${totalTests} en todo el track, agrupados por tarea. Al pasar todos, se desbloquea la solución de referencia.</p></li>
      </ol>

      <section class="levels" aria-labelledby="levels-h">
        <h2 id="levels-h">Niveles</h2>
        ${DATA.levels.map(l => {
          const done = l.exercises.filter(s => STATUS[s] === "completado").length;
          return `<article class="level">
            <div class="level-n" aria-hidden="true">${l.number}</div>
            <div>
              <h3>${esc(l.title)}</h3>
              <p>${esc(l.summary)}</p>
              <div class="chips">${l.exercises.map(s => `<a class="chip ${STATUS[s]}" href="#/e/${s}" title="${esc(EX[s].title)}: ${STATUS_LABEL[STATUS[s]]}"><span aria-hidden="true">${MARK[STATUS[s]]}</span>${EX[s].atom}</a>`).join("")}</div>
            </div>
            <div class="level-count">${done} de ${l.exercises.length}</div>
          </article>`;
        }).join("")}
      </section>`;
  }

  /* ---------- Ejercicio ---------- */
  const TABS = [
    ["intro", "Introducción"], ["instructions", "Instrucciones"], ["hints", "Pistas"],
    ["stub", "Plantilla"], ["tests", "Tests"], ["solution", "Solución"],
  ];

  function renderExercise(slug, tab) {
    const ex = EX[slug];
    if (!ex) { renderMissing(); return; }
    if (!TABS.some(t => t[0] === tab)) tab = "intro";
    const st = STATUS[slug];
    const level = DATA.levels.find(l => l.exercises.includes(slug));
    const idx = ORDER.indexOf(slug);
    const prev = ORDER[idx - 1], next = ORDER[idx + 1];
    const minutes = Math.max(1, Math.round((ex.words || 0) / 200));
    const diff = Array.from({ length: 5 }, (_, i) => `<i class="${i < (ex.difficulty || 1) ? "on" : ""}"></i>`).join("");
    const path = `exercises/${slug}/${ex.module}.py`;
    main.innerHTML = `
      <header class="ex-head">
        <p class="crumb"><a href="#/">Inicio</a> / Nivel ${level.number}: ${esc(level.title)}</p>
        <h1>${esc(ex.title)}</h1>
        <p class="blurb">${esc(ex.blurb)}</p>
        <ul class="facts">
          <li class="status ${st}"><span aria-hidden="true">${MARK[st]}</span>${STATUS_LABEL[st]}${ex.completedOn ? ` el ${esc(ex.completedOn)}` : ""}</li>
          <li>Dificultad <strong>${ex.difficulty || 1} de 5</strong><span class="diff" aria-hidden="true">${diff}</span></li>
          <li><strong>${ex.nTests}</strong> tests</li>
          <li>Lectura de <strong>${minutes} min</strong></li>
        </ul>
      </header>
      <div class="solve-row">
        <a class="cta" href="#/e/${slug}/editor">Resolver en el editor</a>
        <span>o en tu editor de siempre, con estos dos datos:</span>
      </div>
      <div class="run">
        <div class="cmd"><span>Prueba</span><code>python track.py test ${slug}</code><button class="copy" type="button" data-copy="python track.py test ${slug}">Copiar</button></div>
        <div class="cmd"><span>Edita</span><code>${path}</code><button class="copy" type="button" data-copy="${path}">Copiar</button></div>
      </div>
      ${ex.prerequisites.length ? `<p class="prereq">Conviene haber hecho antes: ${ex.prerequisites.map(p => `<a href="#/e/${p}">${esc(EX[p]?.title || p)}</a>`).join(", ")}.</p>` : ""}
      <section class="concepts" aria-labelledby="concepts-h">
        <h2 id="concepts-h">Partes de la API que practicas</h2>
        <ul>${ex.concepts.map(c => `<li><code>${esc(c)}</code></li>`).join("")}</ul>
      </section>
      <div class="tabs" role="tablist" aria-label="Secciones del ejercicio">
        ${TABS.map(([id, label]) => `<button class="tab" role="tab" id="tab-${id}" aria-controls="panel" aria-selected="${id === tab}" tabindex="${id === tab ? 0 : -1}" data-tab="${id}">${label}${id === "solution" && st !== "completado" ? '<span class="lock" aria-label="bloqueada">(bloqueada)</span>' : ""}</button>`).join("")}
      </div>
      <div id="panel" role="tabpanel" aria-labelledby="tab-${tab}"></div>
      <nav class="pager" aria-label="Ejercicios vecinos">
        ${prev ? `<a href="#/e/${prev}"><span>Anterior</span><b>${esc(EX[prev].title)}</b></a>` : ""}
        ${next ? `<a class="next" href="#/e/${next}"><span>Siguiente</span><b>${esc(EX[next].title)}</b></a>` : ""}
      </nav>`;
    renderPanel(slug, tab);

    const tabs = [...main.querySelectorAll(".tab")];
    tabs.forEach((b, i) => {
      b.addEventListener("click", () => go(`#/e/${slug}/${b.dataset.tab}`, true));
      b.addEventListener("keydown", e => {
        const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
        if (!d) return;
        const t = tabs[(i + d + tabs.length) % tabs.length];
        t.focus(); t.click();
      });
    });
    main.querySelectorAll(".copy").forEach(b => b.addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(b.dataset.copy); b.textContent = "Copiado"; }
      catch { b.textContent = "Selecciona y copia"; }
      setTimeout(() => (b.textContent = "Copiar"), 1600);
    }));
  }

  function renderPanel(slug, tab) {
    const ex = EX[slug];
    const panel = document.getElementById("panel");
    panel.setAttribute("aria-labelledby", `tab-${tab}`);
    main.querySelectorAll(".tab").forEach(b => {
      const on = b.dataset.tab === tab;
      b.setAttribute("aria-selected", String(on));
      b.tabIndex = on ? 0 : -1;
    });
    if (ex.missing) { panel.innerHTML = `<p class="empty">Este ejercicio todavía no existe en disco.</p>`; return; }
    if (tab === "intro") {
      panel.innerHTML = `<div class="reading"><article class="prose">${ex.intro}</article>
        ${ex.toc.length > 2 ? `<nav class="toc" aria-label="En esta introducción"><h2>En esta introducción</h2><ol>${ex.toc.map(t => `<li><a href="#${t.id}" data-anchor="${t.id}">${esc(t.name)}</a></li>`).join("")}</ol></nav>` : ""}</div>`;
      wireToc(panel);
    } else if (tab === "instructions") {
      panel.innerHTML = `<div class="reading"><article class="prose">${ex.instructions}</article></div>`;
    } else if (tab === "hints") {
      panel.innerHTML = `<div class="reading"><article class="prose" id="hints">${ex.hints}</article></div>`;
      foldHints(panel.querySelector("#hints"));
    } else if (tab === "stub") {
      panel.innerHTML = `<div class="reading wide"><div class="prose"><p>Así empieza <code>exercises/${slug}/${ex.module}.py</code>. Escribe tu solución en el <a href="#/e/${slug}/editor">editor</a> o en tu editor de siempre.</p></div>${ex.stub}</div>`;
    } else if (tab === "tests") {
      panel.innerHTML = `<div class="reading wide"><div class="prose"><p>Los tests son la especificación exacta. Si las instrucciones te dejan una duda, la respuesta está aquí. Cada test indica con <code>@pytest.mark.task</code> la tarea que comprueba.</p></div>${ex.tests}</div>`;
    } else if (tab === "solution") {
      const revealed = STATUS[slug] === "completado" || store.get(`reveal:${slug}`) === "1";
      if (revealed) {
        panel.innerHTML = `<div class="reading wide"><div class="prose"><p>Una forma de resolverlo, no la única. Compárala con la tuya: fíjate sobre todo en qué se copia dentro de los callbacks y qué se deja a clingo.</p></div>${ex.exemplar}</div>`;
      } else {
        panel.innerHTML = `<div class="locked-box"><p>La solución de referencia se desbloquea cuando pasan todos los tests de este ejercicio. Verla antes resta mucho a lo que aprendes peleándote con él.</p>
          <button class="ghost" type="button" id="reveal">Mostrarla de todos modos</button></div>`;
        panel.querySelector("#reveal").addEventListener("click", () => { store.set(`reveal:${slug}`, "1"); renderPanel(slug, "solution"); });
      }
    }
  }

  function foldHints(root) {
    const kids = [...root.children];
    const out = document.createDocumentFragment();
    let current = null;
    for (const el of kids) {
      if (el.tagName === "H2") {
        current = document.createElement("details");
        current.className = "hint";
        const s = document.createElement("summary");
        s.textContent = el.textContent;
        const body = document.createElement("div");
        body.className = "hint-body";
        current.append(s, body);
        out.append(current);
      } else if (current) {
        current.querySelector(".hint-body").append(el);
      } else {
        out.append(el);
      }
    }
    root.replaceChildren(out);
  }

  function wireToc(panel) {
    const links = [...panel.querySelectorAll(".toc a")];
    links.forEach(a => a.addEventListener("click", e => {
      e.preventDefault();
      const t = document.getElementById(a.dataset.anchor);
      if (t) { t.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); t.setAttribute("tabindex", "-1"); t.focus({ preventScroll: true }); }
    }));
    if (!links.length || !("IntersectionObserver" in window)) return;
    const heads = links.map(a => document.getElementById(a.dataset.anchor)).filter(Boolean);
    const io = new IntersectionObserver(entries => {
      entries.forEach(en => {
        if (en.isIntersecting) links.forEach(a => a.classList.toggle("here", a.dataset.anchor === en.target.id));
      });
    }, { rootMargin: "0px 0px -75% 0px" });
    heads.forEach(h => io.observe(h));
  }

  /* ---------- Índice de la API ---------- */
  function renderApi() {
    // Las clases van primero, en orden alfabético; después, los grupos que no son clases.
    const SPECIAL = ["clingo.ast", "Funciones del módulo clingo", "Lenguaje de entrada", "Opciones de línea de comandos", "Conceptos y mensajes"];
    const groupOf = c => {
      if (/^--/.test(c)) return SPECIAL[3];
      if (/^[#@&]/.test(c)) return SPECIAL[2];
      if (/^clingo\.ast\./.test(c)) return SPECIAL[0];
      if (/^clingo\.[a-z]/.test(c)) return SPECIAL[1];
      const m = c.match(/^(?:clingo\.)?([A-Z]\w*)/);
      return m ? m[1] : SPECIAL[4];
    };
    const groups = {};
    for (const slug of ORDER) {
      for (const c of EX[slug].concepts || []) {
        const key = groupOf(c);
        (groups[key] ||= {});
        (groups[key][c] ||= []).push(slug);
      }
    }
    const keys = Object.keys(groups).filter(k => !SPECIAL.includes(k)).sort((a, b) => a.localeCompare(b))
      .concat(SPECIAL.filter(k => groups[k]));
    const total = keys.reduce((n, k) => n + Object.keys(groups[k]).length, 0);
    main.innerHTML = `
      <header class="api-head">
        <h1>Índice de la API</h1>
        <p>Las ${total} entradas que cubre el track, agrupadas por clase, con el ejercicio donde se practica cada una. Al final, las funciones sueltas, el lenguaje de entrada, las opciones de clingo y los conceptos generales.</p>
        <div class="api-filter"><label class="visually-hidden" for="api-q">Filtrar</label>
          <input id="api-q" type="search" placeholder="Filtra, por ejemplo: assign_external" autocomplete="off"></div>
      </header>
      <div class="api-groups" id="api-groups"></div>`;
    const box = document.getElementById("api-groups");
    const draw = q => {
      q = q.trim().toLowerCase();
      const html = keys.map(k => {
        const items = Object.entries(groups[k]).filter(([c]) => !q || c.toLowerCase().includes(q));
        if (!items.length) return "";
        return `<section class="api-group"><h2 class="${SPECIAL.includes(k) && k !== "clingo.ast" ? "prose-h" : ""}">${esc(k)}</h2><ul>${items.sort((a, b) => a[0].localeCompare(b[0])).map(([c, slugs]) =>
          `<li><code>${esc(c)}</code><span>${slugs.map(s => `<a href="#/e/${s}">${EX[s].atom}</a>`).join(", ")}</span></li>`).join("")}</ul></section>`;
      }).join("");
      box.innerHTML = html || `<p class="empty">Ninguna parte de la API coincide con «${esc(q)}».</p>`;
    };
    draw("");
    document.getElementById("api-q").addEventListener("input", e => draw(e.target.value));
  }

  /* ---------- Editor integrado ---------- */
  const READ_TABS = [["instructions", "Instrucciones"], ["intro", "Introducción"], ["hints", "Pistas"], ["tests", "Tests"]];
  let ws = null; // espacio de trabajo abierto: { slug, cm, textarea, data, dirty, running, ... }
  let cmPromise = null;

  async function api(path, body) {
    const res = await fetch(path, {
      method: body === undefined ? "GET" : "POST",
      headers: { "X-Track-Token": SERVER.token, "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    let data = null;
    try { data = await res.json(); } catch { /* sin cuerpo */ }
    if (!res.ok) throw new Error(data?.error || `El servidor respondió ${res.status}.`);
    return data;
  }

  function loadCodeMirror() {
    if (!cmPromise) {
      cmPromise = import("./codemirror.js")
        .then(m => { window.CodeMirror = m.default; return true; })
        .catch(() => false); // sin CodeMirror, el editor cae a un textarea
    }
    return cmPromise;
  }

  function renderWorkspace(slug) {
    const ex = EX[slug];
    if (!ex || ex.missing) { renderMissing(); return; }
    main.innerHTML = `
      <div class="ws" id="ws">
        <header class="ws-bar">
          <a class="ws-back" href="#/e/${slug}">${esc(ex.title)}</a>
          <code class="ws-file" title="Lo que escribes se guarda en este fichero">exercises/${slug}/${ex.module}.py</code>
          <span class="ws-save" id="ws-save" role="status" aria-live="polite">Cargando…</span>
          <span class="ws-actions">
            <button class="ghost small" type="button" id="ws-reset" disabled>Restablecer plantilla</button>
            <button class="run-btn" type="button" id="ws-run" disabled><span>Ejecutar tests</span> <kbd>Ctrl</kbd><kbd>Enter</kbd></button>
          </span>
        </header>
        <div class="ws-split" id="ws-split">
          <section class="ws-read" aria-label="Enunciado">
            <div class="ws-tabs" role="tablist" aria-label="Enunciado">${READ_TABS.map(([id, label], i) =>
              `<button class="tab" role="tab" type="button" data-rtab="${id}" aria-selected="${i === 0}" tabindex="${i === 0 ? 0 : -1}">${label}</button>`).join("")}</div>
            <div class="ws-read-body" id="ws-read-body" tabindex="0" role="tabpanel"></div>
          </section>
          <div class="splitter v" role="separator" aria-orientation="vertical" aria-label="Ancho del enunciado" tabindex="0" data-split="cols"></div>
          <section class="ws-code" aria-label="Tu solución">
            <div class="ws-editor" id="ws-editor" aria-describedby="ws-editor-help"></div>
            <p class="visually-hidden" id="ws-editor-help">Tab inserta cuatro espacios. Pulsa Escape y después Tab para salir del editor. Control más Enter ejecuta los tests.</p>
            <div class="splitter h" role="separator" aria-orientation="horizontal" aria-label="Alto de los resultados" tabindex="0" data-split="rows"></div>
            <section class="ws-results" id="ws-results" aria-label="Resultados de los tests" aria-live="polite">
              <p class="res-idle">Pulsa <strong>Ejecutar tests</strong> o <kbd>Ctrl</kbd> <kbd>Enter</kbd> para comprobar tu solución. Lo que escribes se guarda solo, en el fichero del ejercicio.</p>
            </section>
          </section>
        </div>
      </div>`;

    const st = ws = { slug, cm: null, textarea: null, data: null, dirty: false, running: false, saveTimer: null, saving: Promise.resolve() };
    renderReadTab(slug, "instructions");
    const tabs = [...main.querySelectorAll("[data-rtab]")];
    tabs.forEach((b, i) => {
      b.addEventListener("click", () => renderReadTab(slug, b.dataset.rtab));
      b.addEventListener("keydown", e => {
        const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
        if (!d) return;
        const t = tabs[(i + d + tabs.length) % tabs.length];
        t.focus(); t.click();
      });
    });
    initSplitters();
    document.getElementById("ws-run").addEventListener("click", runTests);
    document.getElementById("ws-reset").addEventListener("click", resetCode);

    Promise.all([api(`/api/exercises/${slug}`), loadCodeMirror()]).then(([data, hasCm]) => {
      if (ws !== st) return;
      st.data = data;
      mountEditor(st, data.code, hasCm);
      setSave(st, "Guardado");
      document.getElementById("ws-run").disabled = false;
      document.getElementById("ws-reset").disabled = false;
    }).catch(err => {
      if (ws !== st) return;
      setSave(st, "Sin conexión con el servidor", "error");
      document.getElementById("ws-results").innerHTML = resHead("fail", "No se pudo abrir el ejercicio.",
        `${esc(err.message)} Comprueba que el servidor del track (<code>npm start</code> o <code>npm run dev</code>) sigue abierto y recarga la página.`);
    });
  }

  function renderReadTab(slug, tab) {
    const ex = EX[slug];
    const body = document.getElementById("ws-read-body");
    main.querySelectorAll("[data-rtab]").forEach(b => {
      const on = b.dataset.rtab === tab;
      b.setAttribute("aria-selected", String(on));
      b.tabIndex = on ? 0 : -1;
    });
    if (tab === "instructions") body.innerHTML = `<article class="prose">${ex.instructions}</article>`;
    else if (tab === "intro") body.innerHTML = `<article class="prose">${ex.intro}</article>`;
    else if (tab === "hints") { body.innerHTML = `<article class="prose" id="hints">${ex.hints}</article>`; foldHints(body.querySelector("#hints")); }
    else body.innerHTML = `<div class="prose"><p>Estos son los tests que se ejecutan. Si una instrucción te deja dudas, la respuesta exacta está aquí.</p></div>${ex.tests}`;
    body.scrollTop = 0;
  }

  function mountEditor(st, code, hasCm) {
    const host = document.getElementById("ws-editor");
    if (hasCm) {
      st.cm = window.CodeMirror(host, {
        value: code, mode: "python", theme: "track", lineNumbers: true,
        indentUnit: 4, tabSize: 4, indentWithTabs: false, matchBrackets: true,
        autoCloseBrackets: true, styleActiveLine: true,
        extraKeys: {
          Tab: cm => cm.somethingSelected() ? cm.indentSelection("add") : cm.replaceSelection("    ", "end"),
          "Shift-Tab": cm => cm.indentSelection("subtract"),
          "Ctrl-/": "toggleComment", "Cmd-/": "toggleComment",
          Esc: cm => cm.getInputField().blur(),
        },
      });
      st.cm.setSize("100%", "100%");
      st.cm.getInputField().setAttribute("aria-label", `Código de ${EX[st.slug].module}.py`);
      st.cm.getInputField().setAttribute("aria-describedby", "ws-editor-help");
      st.cm.on("change", () => markDirty(st));
      setTimeout(() => { st.cm.refresh(); st.cm.focus(); }, 0);
    } else {
      const ta = document.createElement("textarea");
      ta.className = "ws-fallback"; ta.value = code; ta.spellcheck = false;
      ta.setAttribute("aria-label", `Código de ${EX[st.slug].module}.py`);
      ta.setAttribute("aria-describedby", "ws-editor-help");
      ta.addEventListener("input", () => markDirty(st));
      ta.addEventListener("keydown", e => {
        if (e.key === "Tab" && !e.shiftKey) {
          e.preventDefault();
          ta.setRangeText("    ", ta.selectionStart, ta.selectionEnd, "end");
          markDirty(st);
        } else if (e.key === "Escape") ta.blur();
      });
      host.append(ta);
      st.textarea = ta;
      ta.focus();
    }
  }

  const getCode = st => st.cm ? st.cm.getValue() : st.textarea ? st.textarea.value : "";
  function setCode(st, code) {
    if (st.cm) st.cm.setValue(code); else if (st.textarea) st.textarea.value = code;
  }

  function setSave(st, text, kind = "") {
    if (ws !== st) return;
    const el = document.getElementById("ws-save");
    if (!el) return;
    el.textContent = text;
    el.className = `ws-save ${kind}`;
  }
  function markDirty(st) {
    st.dirty = true;
    setSave(st, "Cambios sin guardar", "dirty");
    clearTimeout(st.saveTimer);
    st.saveTimer = setTimeout(() => saveNow(st), 1200);
  }
  function saveNow(st = ws) {
    if (!st || !st.data) return Promise.resolve();
    clearTimeout(st.saveTimer);
    if (!st.dirty) return st.saving;
    const code = getCode(st);
    st.dirty = false;
    setSave(st, "Guardando…");
    st.saving = api(`/api/exercises/${st.slug}/save`, { code })
      .then(() => { if (!st.dirty) setSave(st, "Guardado"); })
      .catch(err => { st.dirty = true; setSave(st, `No se pudo guardar: ${err.message}`, "error"); });
    return st.saving;
  }

  async function resetCode() {
    const st = ws;
    if (!st || !st.data) return;
    if (!confirm("¿Volver a la plantilla original? Tu versión actual se guarda como copia en un fichero .bak junto al ejercicio.")) return;
    clearTimeout(st.saveTimer);
    try {
      const r = await api(`/api/exercises/${st.slug}/reset`, {});
      setCode(st, r.code);
      st.dirty = false;
      setSave(st, "Plantilla restablecida");
    } catch (err) { setSave(st, `No se pudo restablecer: ${err.message}`, "error"); }
  }

  async function runTests() {
    const st = ws;
    if (!st || !st.data || st.running) return;
    st.running = true;
    clearTimeout(st.saveTimer);
    st.dirty = false;
    const btn = document.getElementById("ws-run");
    const label = btn.querySelector("span");
    const res = document.getElementById("ws-results");
    btn.disabled = true; label.textContent = "Ejecutando…";
    res.classList.add("busy");
    res.innerHTML = `<p class="res-idle">Ejecutando ${EX[st.slug].nTests} tests con clingo…</p>`;
    try {
      const report = await api(`/api/exercises/${st.slug}/run`, { code: getCode(st) });
      if (report.progressPayload) applyProgress(report.progressPayload);
      if (ws !== st) return;
      setSave(st, "Guardado");
      renderResults(st, report);
      res.scrollTop = 0;
    } catch (err) {
      if (ws === st) res.innerHTML = resHead("fail", "No se pudieron ejecutar los tests.",
        `${esc(err.message)} Comprueba que el servidor del track (<code>npm start</code> o <code>npm run dev</code>) sigue abierto en la terminal.`);
    } finally {
      st.running = false;
      if (ws === st) { btn.disabled = false; label.textContent = "Ejecutar tests"; res.classList.remove("busy"); }
    }
  }

  const resHead = (kind, title, text) => `<div class="res-head ${kind}"><strong>${title}</strong>${text ? `<p>${text}</p>` : ""}</div>`;
  // Las trazas traen rutas absolutas largas; desde exercises/ basta.
  const tidy = s => String(s || "").replace(/(?:[A-Za-z]:)?[\\/][^\s"'<>]*?[\\/](exercises[\\/])/g, "$1");
  function humanize(name) {
    const base = name.replace(/^test_?/, "").replace(/\[(.*)\]$/, " ($1)").replace(/_/g, " ").trim();
    return base.charAt(0).toUpperCase() + base.slice(1);
  }

  function renderResults(st, r) {
    const res = document.getElementById("ws-results");
    if (r.timeout) {
      res.innerHTML = resHead("fail", `Los tests tardaron más de ${SERVER.timeout} segundos y se cortaron.`,
        "Busca algo que no termina: un bucle sin salida, una enumeración sin límite sobre un problema enorme o, en los propagadores, un <code>decide</code> que devuelve siempre el mismo literal.");
      return;
    }
    if (r.collectionErrors && r.collectionErrors.length) {
      res.innerHTML = resHead("fail", "Tu código no se puede cargar.",
        "Python no ha podido importar el módulo, así que no se ha ejecutado ningún test. Este es el error:")
        + r.collectionErrors.map(c => `<pre class="trace">${esc(tidy(c.details))}</pre>`).join("");
      return;
    }
    if (r.crashed) {
      res.innerHTML = resHead("fail", `pytest se cerró de golpe (código ${esc(r.exitstatus)}).`,
        "Casi siempre es un fallo de segmentación dentro de clingo: un <code>Model</code>, un <code>TheoryAtom</code> o un <code>SolveHandle</code> usado fuera de su vida útil.")
        + (r.output ? `<pre class="trace">${esc(tidy(r.output))}</pre>` : "");
      return;
    }
    const tests = r.tests || [];
    const good = tests.filter(t => t.outcome === "passed").length;
    let html;
    if (r.passed) {
      const next = ORDER[ORDER.indexOf(st.slug) + 1];
      html = `<div class="res-head pass ${r.newlyCompleted ? "new" : ""}">
        <strong>${tests.length === 1 ? "El test pasa." : `Los ${tests.length} tests pasan.`}</strong>
        <p>${r.newlyCompleted ? "Ejercicio completado. Ya puedes comparar tu solución con la de referencia." : "Este ejercicio ya estaba completado."}</p>
        <p class="res-links"><a href="#/e/${st.slug}/solution">Ver la solución de referencia</a>${next ? `<a href="#/e/${next}">Siguiente: ${esc(EX[next].title)}</a>` : ""}</p>
      </div>`;
    } else {
      html = resHead("fail", `${good} de ${tests.length} tests pasan.`, "");
    }
    const byTask = {};
    tests.forEach(t => (byTask[t.task] ||= []).push(t));
    let opened = false;
    html += Object.keys(byTask).map(Number).sort((a, b) => a - b).map(n => {
      const list = byTask[n];
      const ok = list.filter(t => t.outcome === "passed").length;
      const title = st.data.tasks && st.data.tasks[n];
      const allOk = ok === list.length;
      const head = `<span>${n ? `Tarea ${n}` : "Otros tests"}${title ? `. ${esc(title).replace(/`([^`]+)`/g, "<code>$1</code>")}` : ""}</span><span class="res-count ${allOk ? "all" : ""}">${ok} de ${list.length}</span>`;
      // Las tareas que ya pasan se pliegan: lo que importa a la vista son los fallos.
      return `${allOk ? `<details class="res-task"><summary class="res-task-h">${head}</summary>` : `<section class="res-task"><h3 class="res-task-h">${head}</h3>`}
        <ul>${list.map(t => {
          const pass = t.outcome === "passed";
          const open = !pass && !opened;
          if (open) opened = true;
          const src = st.data.tests[t.name.replace(/\[.*$/, "")] || "";
          return `<li><details class="res-test ${pass ? "passed" : "failed"}" ${open ? "open" : ""}>
            <summary><span class="mark" aria-hidden="true">${pass ? "✓" : "✗"}</span><span class="visually-hidden">${pass ? "Pasa" : "Falla"}:</span> ${esc(humanize(t.name))}</summary>
            <div class="res-body">
              ${pass ? "" : `<h4>Qué falló</h4><pre class="trace msg">${esc(t.message || t.outcome)}</pre>`}
              ${src ? `<h4>Código del test</h4>${src}` : ""}
              ${t.stdout ? `<h4>Lo que imprimió tu código</h4><pre class="trace">${esc(t.stdout)}</pre>` : ""}
              ${!pass && t.details ? `<details class="res-trace"><summary>Traza completa</summary><pre class="trace">${esc(tidy(t.details))}</pre></details>` : ""}
            </div></details></li>`;
        }).join("")}</ul>${allOk ? "</details>" : "</section>"}`;
    }).join("");
    res.innerHTML = html;
  }

  function applyProgress(p) {
    Object.assign(STATUS, p.progress.status);
    DATA.progress = p.progress;
    DATA.hero = p.hero;
    for (const s of ORDER) EX[s].completedOn = p.completedOn[s] || null;
  }

  function initSplitters() {
    const box = document.getElementById("ws");
    for (const kind of ["cols", "rows"]) {
      const saved = store.get(`clingo-track-ws-${kind}`);
      if (saved) box.style.setProperty(kind === "cols" ? "--ws-left" : "--ws-res", saved);
    }
    box.querySelectorAll(".splitter").forEach(sp => {
      const kind = sp.dataset.split;
      const prop = kind === "cols" ? "--ws-left" : "--ws-res";
      const area = kind === "cols" ? document.getElementById("ws-split") : sp.parentElement;
      const apply = frac => {
        const v = `${(Math.min(0.75, Math.max(0.2, frac)) * 100).toFixed(1)}%`;
        box.style.setProperty(prop, v);
        store.set(`clingo-track-ws-${kind}`, v);
        if (ws && ws.cm) ws.cm.refresh();
      };
      sp.addEventListener("pointerdown", e => {
        e.preventDefault();
        sp.setPointerCapture(e.pointerId);
        sp.classList.add("dragging");
        const r = area.getBoundingClientRect();
        const move = ev => apply(kind === "cols" ? (ev.clientX - r.left) / r.width : (r.bottom - ev.clientY) / r.height);
        const up = () => { sp.removeEventListener("pointermove", move); sp.removeEventListener("pointerup", up); sp.classList.remove("dragging"); };
        sp.addEventListener("pointermove", move);
        sp.addEventListener("pointerup", up);
      });
      sp.addEventListener("keydown", e => {
        const cur = (parseFloat(getComputedStyle(box).getPropertyValue(prop)) || (kind === "cols" ? 42 : 38)) / 100;
        const d = kind === "cols" ? { ArrowLeft: -0.03, ArrowRight: 0.03 }[e.key] : { ArrowUp: 0.03, ArrowDown: -0.03 }[e.key];
        if (d) { e.preventDefault(); apply(cur + d); }
      });
    });
  }

  function leaveWorkspace() {
    const st = ws;
    ws = null;
    if (st) { st.dirty && st.data && saveNowDetached(st); }
    document.body.classList.remove("ws-mode");
  }
  function saveNowDetached(st) {
    clearTimeout(st.saveTimer);
    fetch(`/api/exercises/${st.slug}/save`, {
      method: "POST", keepalive: true,
      headers: { "X-Track-Token": SERVER.token, "Content-Type": "application/json" },
      body: JSON.stringify({ code: getCode(st) }),
    }).catch(() => { /* la página se está cerrando */ });
  }
  window.addEventListener("beforeunload", () => { if (ws && ws.dirty && ws.data) saveNowDetached(ws); });
  document.addEventListener("keydown", e => {
    if (!ws) return;
    const mod = e.ctrlKey || e.metaKey;
    if (mod && e.key === "Enter") { e.preventDefault(); runTests(); }
    else if (mod && (e.key === "s" || e.key === "S")) { e.preventDefault(); saveNow(); }
  });

  function renderMissing() {
    main.innerHTML = `<div class="prose"><h2>Esta página no existe</h2><p><a href="#/">Vuelve al inicio</a> o elige un ejercicio en el mapa.</p></div>`;
  }

  /* ---------- Rutas ---------- */
  let lastRoute = "";
  function go(hash, replace) {
    if (replace) { history.replaceState(null, "", hash); route(); } else location.hash = hash;
  }
  function route() {
    const h = location.hash || "#/";
    const m = h.match(/^#\/e\/([\w-]+)(?:\/(\w+))?/);
    const routeKey = m ? `e/${m[1]}` : h;
    const sameExercise = routeKey === lastRoute && m && m[2] !== "editor";
    if (sameExercise && document.getElementById("panel")) {
      renderPanel(m[1], m[2] || "intro");
      return;
    }
    if (!h.startsWith("#/")) return; // ancla interna del documento
    const inWorkspace = !!(m && m[2] === "editor");
    if (ws && !inWorkspace) leaveWorkspace();
    lastRoute = inWorkspace ? `w/${m[1]}` : routeKey;
    document.body.classList.toggle("ws-mode", inWorkspace);
    rail.classList.remove("open"); toggle.setAttribute("aria-expanded", "false");
    if (inWorkspace) { renderWorkspace(m[1]); document.title = `Editor: ${EX[m[1]]?.title || "Ejercicio"}`; window.scrollTo(0, 0); return; }
    if (m) { renderRail(m[1]); renderExercise(m[1], m[2] || "intro"); document.title = `${EX[m[1]]?.title || "Ejercicio"}: track de clingo`; }
    else if (h === "#/api") { renderRail("api"); renderApi(); document.title = "Índice de la API: track de clingo"; }
    else { renderRail("home"); renderHome(); document.title = "Track de clingo"; }
    window.scrollTo(0, 0);
    main.focus({ preventScroll: true });
  }
  window.addEventListener("hashchange", route);
  route();
}
