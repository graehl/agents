(() => {
  const dayMs = 864e5;
  const defaultCutoffDays = 7;
  const rowsBeforeMore = 4;
  let cutoffText = `${defaultCutoffDays}d`;
  let cutoff = Date.now() - defaultCutoffDays * dayMs;
  let expandAll = false;
  const plural = (count, noun) => `${count} ${noun}${count === 1 ? "" : "s"}`;
  const disclosure = (label, className, open = false) => {
    const d = document.createElement("details");
    d.className = className;
    d.open = open;
    const s = document.createElement("summary");
    s.textContent = label;
    d.append(s);
    return d;
  };
  const sessionLists = [...document.querySelectorAll(".session-list")].map(
    (node) => ({
      node,
      rows: [...node.querySelectorAll("[data-session-activity]")],
    }),
  );
  function renderSessions() {
    for (const { node, rows } of sessionLists) {
      const recent = rows.filter(
        (r) => Number(r.dataset.sessionActivity) >= cutoff,
      );
      const older = rows.filter(
        (r) => Number(r.dataset.sessionActivity) < cutoff,
      );
      const limit = Number(node.dataset.previewLimit);
      const list = document.createElement("ul");
      list.append(...recent.slice(0, limit));
      node.replaceChildren(list);
      if (!recent.length) {
        const empty = document.createElement("p");
        empty.className = "dim";
        empty.textContent = "No sessions in this period.";
        node.append(empty);
      }
      for (const [remaining, noun] of [
        [recent.slice(limit), "more session"],
        [older, "older session"],
      ]) {
        if (!remaining.length) continue;
        const fold = disclosure(
          plural(remaining.length, noun),
          "more sessions",
          expandAll,
        );
        const list = document.createElement("ul");
        list.append(...remaining);
        fold.append(list);
        node.append(fold);
      }
    }
  }
  const main = document.querySelector("[data-program-browser]");
  if (!main) {
    renderSessions(); // a papers page: no controls, the default cutoff
    return;
  }
  const controls = document.querySelector(".browser-rail");
  const toc = document.getElementById("program-toc");
  const tree = toc.querySelector(".tree");
  const host = main.querySelector(".program-tree");
  const search = controls.querySelector("[name=search]");
  const since = controls.querySelector("[name=since]");
  const range = controls.querySelector("[type=range]");
  const status = controls.querySelector("[role=status]");
  const kindControls = document.querySelector(".kind-controls");
  const programs = [...host.querySelectorAll("details.program")].map(
    (node) => ({
      node,
      id: node.id,
      name: node.dataset.name,
      path: node.dataset.repoDir,
      parent: node.parentElement.closest("details.program")?.id || "",
      time: Number(node.dataset.activity),
      groups: [...node.querySelectorAll(":scope > .lists > details.kind")].map(
        (group) => ({
          node: group,
          kind: group.dataset.kind,
          rows: [...group.querySelectorAll("tr[data-path]")],
          body: group.querySelector(".kind-body"),
        }),
      ),
      hasSessions: !!node.querySelector(":scope > .body .recent-sessions"),
    }),
  );
  const byId = new Map(programs.map((p) => [p.id, p]));
  const children = new Map();
  for (const p of programs) {
    if (!children.has(p.parent)) children.set(p.parent, []);
    children.get(p.parent).push(p);
  }
  for (const p of [...programs].reverse()) {
    if (p.parent)
      byId.get(p.parent).time = Math.max(byId.get(p.parent).time, p.time);
  }
  for (const p of programs) {
    const when = p.node.querySelector(":scope > summary .when");
    if (when && p.time) {
      when.textContent = new Date(p.time).toISOString().slice(0, 10);
      when.title = "Latest activity, including child programs";
    }
    for (const link of p.node.querySelectorAll("[data-preview] a"))
      if (link.closest("[data-preview]").dataset.preview)
        link.removeAttribute("title");
  }
  let order = "newest",
    flat = false,
    query = "";
  let beforeSearch;
  const collapsedKinds = new Set();
  const hiddenKinds = new Set();
  // Each program's description, links, last change, handoff and count chips.
  const statusKind = "Status";
  // Registered sessions, per program and project-wide.
  const sessionsKind = "Sessions";
  const kinds = [
    statusKind,
    ...(sessionLists.length ? [sessionsKind] : []),
    ...[
      "Papers",
      "Talks",
      "Field surveys",
      "Sketches",
      "Handouts",
      "Documents",
      "Gaps",
      "Handoffs",
    ].filter((kind) =>
      programs.some((p) => p.groups.some((g) => g.kind === kind)),
    ),
  ];
  for (const kind of kinds) {
    const label = document.createElement("label");
    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.value = kind;
    checkbox.autocomplete = "off"; // the saved view restores it, not the browser
    checkbox.addEventListener("change", () => {
      if (checkbox.checked) {
        hiddenKinds.delete(kind);
        collapsedKinds.delete(kind);
      } else hiddenKinds.add(kind);
      expandAll = false;
      render();
    });
    label.addEventListener("contextmenu", (event) => {
      event.preventDefault();
      hiddenKinds.clear();
      for (const other of kinds) if (other !== kind) hiddenKinds.add(other);
      collapsedKinds.delete(kind);
      expandAll = false;
      render();
    });
    label.append(checkbox, kind);
    kindControls.append(label);
  }
  const compare = (a, b) =>
    order === "alpha"
      ? a.name.localeCompare(b.name)
      : b.time - a.time || a.name.localeCompare(b.name);
  const rowInfo = (row) => ({
    name: row.dataset.name,
    time: Number(row.dataset.activity),
  });
  const words = () => query.split(/\s+/);
  const match = (value) =>
    words().every((word) => value.toLocaleLowerCase().includes(word));
  function matchRow({ dataset }, kind) {
    const paths = [dataset.path, ...dataset.source.split("\n")]
      .filter(Boolean)
      .map((path) => path.toLocaleLowerCase());
    const text = [dataset.name, dataset.title, kind, ...paths]
      .join("\n")
      .toLocaleLowerCase();
    // A pasted absolute path or URL contains the row's path, not the reverse.
    return words().every(
      (word) =>
        text.includes(word) ||
        (word.includes("/") &&
          paths.some((path) => `/${word}`.includes(`/${path}`))),
    );
  }
  const ancestors = (p) => {
    const result = [];
    while (p.parent) {
      p = byId.get(p.parent);
      result.unshift(p);
    }
    return result;
  };
  const table = (rows) => {
    const t = document.createElement("table");
    t.className = "files";
    t.innerHTML = '<colgroup><col><col class="d"></colgroup><tbody></tbody>';
    t.tBodies[0].append(...rows);
    return t;
  };
  function renderGroup(group, programMatch) {
    if (hiddenKinds.has(group.kind)) {
      group.node.hidden = true;
      return 0;
    }
    const rows = group.rows.filter(
      (r) =>
        !query ||
        programMatch ||
        matchRow(r, group.kind),
    );
    rows.sort((a, b) => compare(rowInfo(a), rowInfo(b)));
    group.node.hidden = !!query && !rows.length;
    group.node.open = !!query || expandAll || !collapsedKinds.has(group.kind);
    const recent = rows.filter(
      (r) => query || Number(r.dataset.activity) >= cutoff,
    );
    const older = rows.filter(
      (r) => !query && Number(r.dataset.activity) < cutoff,
    );
    group.body.replaceChildren(
      table(query ? recent : recent.slice(0, rowsBeforeMore)),
    );
    if (!query && recent.length > rowsBeforeMore) {
      const more = disclosure(
        `${recent.length - rowsBeforeMore} more`,
        "more",
        expandAll,
      );
      more.append(table(recent.slice(rowsBeforeMore)));
      group.body.append(more);
    }
    if (older.length) {
      const more = disclosure(`${older.length} older`, "more", expandAll);
      more.append(table(older));
      group.body.append(more);
    }
    return rows.length;
  }
  function render() {
    if (query && !beforeSearch)
      beforeSearch = new Map(programs.map((p) => [p.id, p.node.open]));
    if (!query && beforeSearch) {
      for (const p of programs) p.node.open = beforeSearch.get(p.id);
      beforeSearch = undefined;
    }
    const showStatus = !hiddenKinds.has(statusKind);
    const showSessions = !hiddenKinds.has(sessionsKind);
    document.body.classList.toggle("status-hidden", !showStatus);
    document.body.classList.toggle("sessions-hidden", !showSessions);
    const visible = new Set();
    let fileCount = 0;
    for (const p of programs) {
      const ownMatch = match(
        `${p.name} ${p.path} ${ancestors(p)
          .map((a) => a.name)
          .join(" / ")}`,
      );
      const matchingRows = p.groups.reduce(
        (sum, g) => sum + renderGroup(g, ownMatch),
        0,
      );
      // Without its status, a program holding none of the shown kinds is empty.
      const filled = showStatus || (showSessions && p.hasSessions);
      if (matchingRows || (query ? ownMatch : filled)) visible.add(p.id);
      if (query) fileCount += matchingRows;
      p.node.querySelector(":scope > .breadcrumbs")?.remove();
      p.node.querySelector(":scope > .child-programs")?.remove();
      if (flat && p.parent) {
        const crumb = document.createElement("nav");
        crumb.className = "breadcrumbs";
        crumb.ariaLabel = "Parent programs";
        for (const a of ancestors(p)) {
          const link = document.createElement("a");
          link.href = `#${a.id}`;
          link.textContent = a.name;
          crumb.append(link, document.createTextNode(" / "));
        }
        crumb.append(document.createTextNode(p.name));
        p.node.querySelector("summary").after(crumb);
      }
      const lists = p.node.querySelector(":scope > .lists");
      const groups = [...p.groups].sort((a, b) =>
        compare(
          {
            name: a.kind,
            time: Math.max(0, ...a.rows.map((r) => Number(r.dataset.activity))),
          },
          {
            name: b.kind,
            time: Math.max(0, ...b.rows.map((r) => Number(r.dataset.activity))),
          },
        ),
      );
      if (lists) lists.append(...groups.map((g) => g.node));
    }
    if (!flat)
      for (const id of [...visible])
        for (const p of ancestors(byId.get(id))) visible.add(p.id);
    host.replaceChildren();
    tree.replaceChildren();
    function level(items, parent, nav) {
      const old = [],
        oldNav = [];
      for (const p of [...items].sort(compare)) {
        if (!visible.has(p.id)) continue;
        p.node.hidden = false;
        if (query || expandAll) p.node.open = true;
        const li = document.createElement("li"),
          a = document.createElement("a");
        a.href = `#${p.id}`;
        a.textContent = p.name;
        const date = document.createElement("span");
        date.className = "dim toc-date";
        date.textContent = p.time
          ? new Date(p.time).toISOString().slice(5, 10)
          : "undated";
        a.append(date);
        li.append(a);
        if (!flat && children.has(p.id)) {
          const nested = document.createElement("div");
          nested.className = "child-programs";
          const ul = document.createElement("ul");
          p.node.append(nested);
          li.append(ul);
          level(children.get(p.id), nested, ul);
        }
        if (!query && !expandAll && p.time < cutoff) {
          old.push(p.node);
          oldNav.push(li);
        } else {
          parent.append(p.node);
          nav.append(li);
        }
      }
      if (old.length) {
        const label = plural(old.length, "older program");
        const d = disclosure(label, "more older-programs");
        d.append(...old);
        parent.append(d);
        const li = document.createElement("li"),
          fold = disclosure(label, "more");
        const ul = document.createElement("ul");
        ul.append(...oldNav);
        fold.append(ul);
        li.append(fold);
        nav.append(li);
      }
    }
    level(flat ? programs : children.get("") || [], host, tree);
    if (!visible.size) host.textContent = "No matching programs or files.";
    status.textContent = query
      ? `${plural(visible.size, "program")} · ${plural(fileCount, "file")} · Esc to clear`
      : "";
    for (const checkbox of kindControls.querySelectorAll("input"))
      checkbox.checked = !hiddenKinds.has(checkbox.value);
    for (const b of controls.querySelectorAll("[data-order]"))
      b.ariaPressed = b.dataset.order === order;
    for (const b of controls.querySelectorAll("[data-grouping]"))
      b.ariaPressed = (b.dataset.grouping === "flat") === flat;
    controls.querySelector("[data-action=expand]").textContent = expandAll
      ? "Collapse all items"
      : "Expand all items";
    main.querySelector(".view-status").textContent =
      `${order === "newest" ? "Newest first" : "A–Z"} · ${flat ? "flat list" : "nested"} · ${query ? "search results" : expandAll ? "all items expanded" : "older items collapsed"}`;
    scheduleSave();
  }
  // Names a "N more" or "N older" fold apart from its count, which can change
  // between builds: the outline or listing, its program, its kind, its label.
  function foldKey(fold) {
    const outline = tree.contains(fold);
    const program = outline
      ? fold.closest("ul").closest("li")?.querySelector("a").hash
      : fold.parentElement.closest("details.program")?.id;
    const kind = fold.closest("details.kind")?.dataset.kind;
    const label = fold
      .querySelector("summary")
      .textContent.replace(/\d+ /, "")
      .replace(/s$/, "");
    return [outline ? "outline" : "listing", program, kind, label].join("|");
  }
  const folds = () => [...document.querySelectorAll("details.more")];
  // The view is kept in this history entry, so Back and reload return to it.
  let saveTimer;
  function saveView() {
    clearTimeout(saveTimer);
    saveTimer = undefined;
    const programView = {
      order,
      flat,
      query: search.value,
      since: cutoffText,
      expandAll,
      hiddenKinds: [...hiddenKinds],
      collapsedKinds: [...collapsedKinds],
      // The closed ones, so a program added since then opens as usual.
      closedPrograms: programs
        .filter((p) => !(beforeSearch ? beforeSearch.get(p.id) : p.node.open))
        .map((p) => p.id),
      openFolds: folds()
        .filter((d) => d.open)
        .map(foldKey),
    };
    history.replaceState({ ...history.state, programView }, "");
  }
  // Delayed because browsers limit how often a page may replace its state.
  function scheduleSave() {
    clearTimeout(saveTimer);
    saveTimer = setTimeout(saveView, 150);
  }
  function restoreView(view) {
    since.value = view.since;
    applyCutoff();
    ({ order, flat, expandAll } = view);
    for (const kind of view.hiddenKinds) hiddenKinds.add(kind);
    for (const kind of view.collapsedKinds) collapsedKinds.add(kind);
    const closed = new Set(view.closedPrograms);
    for (const p of programs) p.node.open = !closed.has(p.id);
    search.value = view.query;
    query = search.value.trim().toLocaleLowerCase();
    renderSessions();
    render();
    // Rendering opens everything after "Expand all items", and shuts new folds.
    if (!query) for (const p of programs) p.node.open = !closed.has(p.id);
    const openFolds = new Set(view.openFolds);
    for (const fold of folds()) fold.open = openFolds.has(foldKey(fold));
  }
  function parseCutoff(value) {
    const duration = value.trim().match(/^(\d+(?:\.\d+)?)([hdw]?)$/i);
    if (duration)
      return (
        Date.now() -
        Number(duration[1]) *
          { h: 36e5, d: dayMs, w: 7 * dayMs, "": dayMs }[
            duration[2].toLowerCase()
          ]
      );
    const parts = value.trim().match(/^(?:(\d{4})-)?(\d{2})-(\d{2})$/);
    if (!parts) return NaN;
    const iso = `${parts[1] || new Date().getUTCFullYear()}-${parts[2]}-${parts[3]}`;
    const date = new Date(iso + "T00:00:00Z");
    return Number.isFinite(+date) && date.toISOString().slice(0, 10) === iso
      ? +date
      : NaN;
  }
  // Help beside a control while it is hovered, focused, or holds a bad entry.
  const helps = [...controls.querySelectorAll(".with-help")].map((node) => ({
    node,
    panel: node.querySelector(".help-panel"),
    dismissed: false,
  }));
  function updateHelp() {
    const focused = helps.find((h) => h.node.matches(":focus-within"));
    const hovered = helps.find((h) => h.node.matches(":hover"));
    const shown =
      hovered || focused || helps.find((h) => h.node.querySelector(".invalid"));
    for (const h of helps) {
      h.panel.hidden = h !== shown || h.dismissed;
      if (h.panel.hidden) continue;
      const beside = h.node.getBoundingClientRect();
      const height = h.panel.offsetHeight;
      h.panel.style.left = `${beside.right + 12}px`;
      h.panel.style.top = `${Math.max(8, Math.min(beside.top, innerHeight - height - 8))}px`;
    }
  }
  for (const h of helps) {
    for (const type of ["pointerenter", "focusin"])
      h.node.addEventListener(type, () => {
        h.dismissed = false;
        updateHelp();
      });
    h.node.addEventListener("pointerleave", updateHelp);
    h.node.addEventListener("focusout", () => setTimeout(updateHelp));
  }
  document.addEventListener("scroll", updateHelp, true);
  window.addEventListener("resize", updateHelp);
  function applyCutoff() {
    const next = parseCutoff(since.value);
    const feedback = controls.querySelector(".cutoff");
    const valid = Number.isFinite(next) && next <= Date.now();
    since.setAttribute("aria-invalid", !valid);
    feedback.classList.toggle("invalid", !valid);
    if (!valid) {
      feedback.textContent = "Enter a duration or a valid past date.";
      updateHelp();
      return;
    }
    cutoff = next;
    cutoffText = since.value;
    expandAll = false;
    range.value = Math.max(1, Math.min(90, (Date.now() - cutoff) / dayMs));
    feedback.textContent = `Now: since ${new Date(cutoff).toISOString().slice(0, 16).replace("T", " ")} UTC`;
    renderSessions();
    render();
  }
  since.addEventListener("change", applyCutoff);
  since.addEventListener("keydown", (e) => {
    if (e.key === "Enter") applyCutoff();
  });
  range.addEventListener("input", () => {
    since.value = range.value + "d";
    applyCutoff();
  });
  search.addEventListener("input", () => {
    query = search.value.trim().toLocaleLowerCase();
    // The panel would cover the results.
    helps.find((h) => h.node.contains(search)).dismissed = true;
    updateHelp();
    render();
  });
  controls.addEventListener("click", (e) => {
    const button = e.target.closest("button");
    if (!button) return;
    if (button.dataset.order || button.dataset.grouping) {
      if (button.dataset.order) order = button.dataset.order;
      else flat = button.dataset.grouping === "flat";
      render();
    }
    if (button.dataset.action === "expand") {
      expandAll = !expandAll;
      collapsedKinds.clear();
      if (!expandAll) {
        query = search.value = "";
        beforeSearch = undefined;
        for (const p of programs) p.node.open = false;
        for (const kind of kinds) collapsedKinds.add(kind);
      }
      renderSessions();
      render();
    }
    if (button.dataset.action === "recent") {
      expandAll = false;
      renderSessions();
      render();
    }
  });
  function reveal(id) {
    const p = byId.get(id);
    if (!p) return;
    if (!host.contains(p.node)) {
      query = "";
      search.value = "";
      render();
    }
    if (!host.contains(p.node)) {
      hiddenKinds.delete(statusKind);
      render();
    }
    for (let node = p.node; node; node = node.parentElement)
      if (node.tagName === "DETAILS") node.open = true;
    p.node.scrollIntoView({ block: "start" });
  }
  document.addEventListener("click", (e) => {
    const subtree = e.target.closest("button[data-subtree]");
    if (subtree) {
      e.preventDefault();
      e.stopPropagation();
      const scope = subtree.closest(".program");
      const open = subtree.dataset.subtree === "open";
      for (const d of [scope, ...scope.querySelectorAll("details")])
        d.open = open;
      return;
    }
    const summary = e.target.closest("details.kind > summary");
    if (summary && !query) {
      e.preventDefault();
      const kind = summary.parentElement.dataset.kind;
      collapsedKinds.has(kind)
        ? collapsedKinds.delete(kind)
        : collapsedKinds.add(kind);
      expandAll = false;
      render();
      return;
    }
    const a = e.target.closest('a[href^="#program-"]');
    if (a && !e.ctrlKey && !e.metaKey && !e.shiftKey) {
      e.preventDefault();
      const id = a.hash.slice(1);
      history.replaceState(history.state, "", a.hash);
      reveal(id);
    }
  });
  document.addEventListener("keydown", (e) => {
    if (
      e.key === "/" &&
      !e.ctrlKey &&
      !e.metaKey &&
      !e.altKey &&
      !e.target.closest("input,textarea,[contenteditable]")
    ) {
      e.preventDefault();
      search.focus();
      search.select();
    }
    if (e.key === "Escape") {
      for (const h of helps) h.dismissed = true;
      updateHelp();
    }
    if (e.key === "Escape" && query) {
      query = "";
      search.value = "";
      render();
      search.focus();
    }
  });
  window.addEventListener("hashchange", () => {
    reveal(location.hash.slice(1));
    scheduleSave(); // following a hash link starts a history entry with no view
  });

  const preview = document.createElement("div");
  preview.className = "content-preview";
  preview.id = "content-preview";
  preview.role = "tooltip";
  preview.hidden = true;
  document.body.append(preview);
  let previewTimer, previewLink, hideTimer;
  function hidePreview() {
    clearTimeout(previewTimer);
    clearTimeout(hideTimer);
    preview.hidden = true;
    previewLink?.removeAttribute("aria-describedby");
    previewLink = undefined;
  }
  function showPreview(link) {
    hidePreview();
    const row = link.closest("[data-preview]");
    if (!row?.dataset.preview) return;
    previewTimer = setTimeout(() => {
      if (!link.isConnected) return;
      previewLink = link;
      const title = document.createElement("strong");
      title.textContent = link.textContent;
      const text = document.createElement("p");
      text.textContent = row.dataset.preview;
      preview.replaceChildren(title, text);
      preview.hidden = false;
      link.setAttribute("aria-describedby", preview.id);
      const rect = link.getBoundingClientRect(),
        tip = preview.getBoundingClientRect();
      preview.style.left =
        Math.max(8, Math.min(rect.left, innerWidth - tip.width - 8)) + "px";
      preview.style.top =
        Math.max(
          8,
          rect.bottom + tip.height + 12 < innerHeight
            ? rect.bottom + 8
            : rect.top - tip.height - 8,
        ) + "px";
    }, 250);
  }
  document.addEventListener("pointerover", (e) => {
    const a = e.target.closest("[data-preview] a");
    if (a && e.pointerType === "mouse") showPreview(a);
  });
  document.addEventListener("pointerout", (e) => {
    if (
      e.target.closest("[data-preview] a") &&
      !preview.contains(e.relatedTarget)
    )
      hideTimer = setTimeout(hidePreview, 180);
  });
  preview.addEventListener("pointerenter", () => clearTimeout(hideTimer));
  preview.addEventListener("pointerleave", hidePreview);
  document.addEventListener("focusin", (e) => {
    if (e.target.matches("[data-preview] a")) showPreview(e.target);
  });
  document.addEventListener("focusout", hidePreview);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") hidePreview();
  });
  document.addEventListener("scroll", hidePreview, true);
  window.addEventListener("resize", hidePreview);
  const savedView = history.state?.programView;
  if (savedView) restoreView(savedView);
  else {
    since.value = cutoffText;
    applyCutoff();
  }
  document.addEventListener("toggle", scheduleSave, true);
  window.addEventListener("pagehide", () => {
    if (saveTimer) saveView();
  });
  // A returning reader keeps the restored view and scroll position; revealing
  // the hash's program again could undo their filter.
  window.addEventListener("pageshow", (event) => {
    if (location.hash && !savedView && !event.persisted)
      requestAnimationFrame(() => reveal(location.hash.slice(1)));
  });
})();
