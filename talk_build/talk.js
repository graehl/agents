// Three views of one talk. The reading page is the document; the slides and the
// click-by-click list are copies of its pictures, so each picture is stored once.
// The address says what is shown: ?view=slides#beat-id.3 is that beat's third note.
(() => {
  const { title, subtitle, beats, light, css } = JSON.parse(
    document.getElementById("talk-data").textContent,
  );
  const byId = new Map(beats.map((b) => [b.id, b]));
  const $ = (id) => document.getElementById(id);
  const params = new URLSearchParams(location.search);
  // reveal's speaker window shows this page in frames, marked ?receiver.
  const receiver = params.has("receiver");
  const at = { beat: "", click: 0 }; // "" is the opening slide

  const make = (tag, props = {}, ...children) => {
    const node = Object.assign(document.createElement(tag), props);
    node.append(...children);
    return node;
  };
  const beatLink = (beat) => {
    const a = make("a", { href: `#${beat.id}`, innerHTML: beat.title });
    a.dataset.beat = beat.id;
    return a;
  };
  const line = (className, words, links) =>
    make("p", { className }, words, ...links.flatMap((a, i) => (i ? [" · ", a] : [a])));

  // A detour sits inside its parent's section, so only the first list is the beat's own.
  const notesOf = (beat) => [...$(beat.id).querySelector(".notes").children];

  // A target is one element, or every element that says it is part of it.
  const parts = (root, target) => root.querySelectorAll(`[id="${target}"], [data-part="${target}"]`);

  // ---- one slide ----------------------------------------------------------

  const sheet = new CSSStyleSheet();
  sheet.replaceSync(css);

  // A shadow root keeps a copy's ids and styles away from every other copy.
  const slide = (beat) => {
    const host = make("div", { className: "slide" });
    const root = host.attachShadow({ mode: "open" });
    root.adoptedStyleSheets = [sheet];
    if (!beat) {
      const opening = make("div", { className: "opening" }, make("h1", { textContent: title }));
      if (subtitle) opening.append(make("p", { textContent: subtitle }));
      root.append(opening);
      return { host, show() {}, fit() {} };
    }
    const picture = $(beat.id).querySelector(".picture").cloneNode(true);
    for (const e of picture.querySelectorAll(".dim")) e.classList.remove("dim");
    const body = make("div", { className: "beat" });
    if (beat.parent) body.append(line("detour", "Detail of: ", [beatLink(byId.get(beat.parent))]));
    body.append(make("h1", { innerHTML: beat.title }), picture);
    if (beat.downs.length) {
      const links = beat.downs.map((d) => beatLink(byId.get(d)));
      // Many titles would take the picture's room; the notes panel still lists them.
      if (links.length > 5) {
        links.forEach((link, i) => {
          link.title = link.textContent;
          link.setAttribute("aria-label", link.textContent);
          link.textContent = `${i + 1}`;
        });
      }
      body.append(line("details", "Details: ", links));
    }
    root.append(body);
    let fitted = false;
    return {
      host,
      show(click) {
        for (const [target, state] of Object.entries(beat.states[click]))
          for (const part of parts(root, target)) Object.assign(part.style, light[state]);
      },
      // Shrink a picture that is too tall for the slide, and let words that leave it half
      // empty grow. It can be measured only once shown.
      fit() {
        if (fitted || !host.offsetWidth) return;
        fitted = true;
        let scale = 1;
        const height = () => picture.getBoundingClientRect().height;
        const before = height();
        // Taller than the zoom explains means that a line has broken anew.
        const fits = () =>
          body.scrollHeight <= 1080 && picture.scrollWidth <= picture.clientWidth &&
          height() <= before * scale * 1.02;
        if (!picture.querySelector("figure"))
          while (scale < 1.35 && fits()) picture.style.zoom = scale += 0.05;
        if (scale > 1 && !fits()) picture.style.zoom = scale -= 0.05;
        while (body.scrollHeight > 1080 && scale > 0.5) {
          scale -= 0.04;
          picture.style.zoom = scale;
        }
        host.dataset.scale = scale.toFixed(2);
      },
    };
  };

  // ---- address ------------------------------------------------------------

  const parse = (hash) => {
    const [id, click] = hash.replace(/^#/, "").split(".");
    const beat = byId.get(id);
    return beat
      ? { beat: id, click: Math.min(Number(click) || 0, beat.notes) }
      : { beat: "", click: 0 };
  };
  let view = "";
  let step = "replaceState"; // following a link adds to the history; moving does not
  const record = () => {
    if (receiver) return;
    const query = params.toString().replace(/=(?=&|$)/g, "");
    const place = at.beat && at.beat + (view !== "read" && at.click ? `.${at.click}` : "");
    try {
      history[step](null, "", location.pathname + (query && `?${query}`) + (place && `#${place}`));
      step = "replaceState"; // one link, one entry, however many events it causes
    } catch {} // a page shown without an address of its own cannot record one
  };
  const setParam = (name, value) => {
    if (value === null) params.delete(name);
    else params.set(name, value);
    record();
  };

  // ---- slides -------------------------------------------------------------

  let deck;
  let slides; // [{beat, h, v, slide}]
  const left = new Map(); // the click at which a beat was left for its detour
  const here = () => slides.find((s) => (s.beat?.id ?? "") === at.beat);
  const go = (id, click = 0) => {
    const to = slides.find((s) => (s.beat?.id ?? "") === id);
    if (to.beat?.parent && at.beat === to.beat.parent) left.set(at.beat, at.click);
    deck.slide(to.h, to.v, click - 1);
  };
  const up = () => {
    const parent = here().beat?.parent;
    if (parent) go(parent, left.get(parent) ?? byId.get(parent).notes);
  };
  const down = () => {
    const { beat } = here();
    if (!beat) return;
    const family = beat.parent ? byId.get(beat.parent).downs : beat.downs;
    const next = family[family.indexOf(beat.id) + 1]; // a beat is before its first detour
    if (next) go(next);
  };
  // Forward stays on the main talk: a detour is entered on purpose, and ends where it began.
  const forward = () => {
    const { beat, h } = here();
    if (beat && at.click < beat.notes) return go(beat.id, at.click + 1);
    if (beat?.parent) return up();
    const next = slides.find((s) => s.h === h + 1 && !s.v);
    if (next) go(next.beat.id);
  };
  const back = () => {
    const { beat, h } = here();
    if (at.click > 0) return go(beat.id, at.click - 1);
    if (beat?.parent) return up();
    const last = slides.find((s) => s.h === h - 1 && !s.v);
    if (last) go(last.beat?.id ?? "", last.beat?.notes ?? 0);
  };

  const panel = () => {
    const { beat, h } = here();
    const body = $("ui-panel-body");
    body.replaceChildren(make("h2", { innerHTML: beat ? beat.title : "" }));
    if (!beat) body.firstChild.textContent = title;
    else {
      if (beat.parent)
        body.prepend(line("detour", "Detail of: ", [beatLink(byId.get(beat.parent))]));
      const notes = $(beat.id).querySelector(".notes").cloneNode(true);
      [...notes.children].forEach((li, i) => {
        li.className = i + 1 < at.click ? "said" : i + 1 === at.click ? "now" : "";
        li.addEventListener("click", () => go(beat.id, i + 1));
      });
      body.append(notes);
      if (beat.downs.length)
        body.append(
          make("h3", { textContent: "Details" }),
          make("ul", {}, ...beat.downs.map((d) => make("li", {}, beatLink(byId.get(d))))),
        );
      notes.querySelector(".now")?.scrollIntoView({ block: "nearest" });
    }
    const mains = slides.filter((s) => !s.v).length;
    $("ui-step").textContent = beat?.parent ? "detail" : `${h + 1} / ${mains}`;
    $("ui-back").disabled = !h && !at.click;
    $("ui-forward").disabled = !beat?.parent && h === mains - 1 && at.click === beat.notes;
  };
  const sync = () => {
    const { h, v, f } = deck.getIndices();
    const now = slides.find((s) => s.h === h && s.v === (v || 0));
    at.beat = now.beat?.id ?? "";
    at.click = now.beat ? (f ?? -1) + 1 : 0;
    now.slide.show(at.click);
    now.slide.fit();
    panel();
    record();
  };

  const buildSlides = async () => {
    slides = [];
    const section = (beat, h, v) => {
      const made = slide(beat);
      if (beat) made.show(0); // or the arriving slide fades from fully shown
      const node = make("section", {}, made.host);
      // reveal steps through these; the speaker window shows the notes inside them.
      const notes = beat ? notesOf(beat) : [];
      notes.forEach((li, i) => {
        const step = make("span", { className: "fragment" });
        step.dataset.fragmentIndex = i;
        step.append(make("aside", { className: "notes", innerHTML: li.innerHTML }));
        node.append(step);
      });
      slides.push({ beat, h, v, slide: made });
      return node;
    };
    const holder = document.querySelector("#ui-slides .slides");
    holder.append(section(null, 0, 0));
    beats.filter((b) => !b.parent).forEach((beat, i) => {
      const main = section(beat, i + 1, 0);
      const downs = beat.downs.map((d, j) => section(byId.get(d), i + 1, j + 1));
      holder.append(downs.length ? make("section", {}, main, ...downs) : main);
    });
    deck = new Reveal(document.querySelector("#ui-slides .reveal"), {
      embedded: true, width: 1920, height: 1080, margin: 0, minScale: 0.02, maxScale: 4,
      center: false, controls: false, progress: false, transition: "none",
      // A frame in the speaker window starts where its address says, since moving there
      // later would be reported to the main window as a step.
      hash: receiver, respondToHashChanges: false, scrollActivationWidth: null,
      touch: false, // its swipes would leave a detour sideways; see below
      backgroundTransition: "none", viewDistance: 2, plugins: [RevealNotes],
      keyboardCondition: () => view === "slides",
      keyboard: {
        32: (event) => (event.shiftKey ? back() : forward()), 34: forward, 39: forward, 78: null, 76: null,
        33: back, 37: back, 80: null, 72: null,
        40: down, 38: up, 74: null, 75: null,
        27: () => (document.body.classList.contains("bare") ? bare(false) : deck.toggleOverview()),
        83: present,
      },
    });
    await deck.initialize();
    let from;
    const surface = document.querySelector("#ui-slides .reveal");
    surface.addEventListener("touchstart", (e) => (from = e.touches.length === 1 && e.touches[0]), { passive: true });
    surface.addEventListener("touchend", (e) => {
      if (!from) return;
      const x = e.changedTouches[0].clientX - from.clientX;
      const y = e.changedTouches[0].clientY - from.clientY;
      if (Math.max(Math.abs(x), Math.abs(y)) < 40) return;
      if (Math.abs(x) > Math.abs(y)) (x < 0 ? forward : back)();
      else (y < 0 ? down : up)();
    });
    deck.next = forward; // the speaker window asks a frame for this, to show what comes next
    for (const name of ["slidechanged", "fragmentshown", "fragmenthidden"]) deck.on(name, sync);
    new ResizeObserver(() => deck.layout()).observe(document.querySelector("#ui-slides .reveal"));
  };

  // ---- presenting ---------------------------------------------------------

  // The speaker window's frame announces the start of its slide while it loads, which
  // would undo the clicks made here. Listen to that window only once it has settled.
  let settling = false;
  addEventListener("message", (event) => {
    if (!settling || typeof event.data !== "string") return;
    if (event.data.includes('"method":"setState"')) event.stopImmediatePropagation();
    if (event.data.includes('"type":"connected"')) setTimeout(() => (settling = false), 700);
  });

  let hiding;
  const hint = (text) => {
    $("ui-hint").textContent = text;
    $("ui-hint").hidden = false;
    clearTimeout(hiding);
    hiding = setTimeout(() => ($("ui-hint").hidden = true), 9000);
  };
  const bare = (on) => {
    document.body.classList.toggle("bare", on);
    $("ui-views").hidden = on || params.get("nav") === "off";
    $("ui-views-show").hidden = on || params.get("nav") !== "off";
    $("ui-exit").hidden = !on || receiver;
    document.body.classList.toggle("notes-off", on || params.get("notes") === "off");
    if (!on && document.fullscreenElement) document.exitFullscreen();
    deck?.layout();
  };
  async function present() {
    await show("slides");
    // An open speaker window is only brought forward, and has nothing to settle.
    const open = window.open;
    window.open = (...args) => ((settling = true), open.apply(window, args));
    try {
      deck.getPlugin("notes").open();
    } catch {
      settling = false;
      return hint(
        "This viewer does not allow a second window. Open the talk's file, or its page in the " +
          "project browser, in a browser tab of its own to present with notes on another screen.",
      );
    } finally {
      window.open = open;
    }
    bare(true);
    hint("Audience screen: move this window to the projector and press F. Your notes are in the other window.");
  }

  // ---- every click --------------------------------------------------------

  const buildClicks = () => {
    const resize = new ResizeObserver((entries) => {
      for (const { target } of entries)
        target.firstChild.style.transform = `scale(${target.clientWidth / 1920})`;
    });
    // Slides are made as they come near, so a long talk opens at once.
    const near = new IntersectionObserver(
      (entries) => {
        for (const { target, isIntersecting } of entries) {
          if (!isIntersecting) continue;
          near.unobserve(target);
          const made = slide(byId.get(target.dataset.beat));
          target.append(made.host);
          made.show(Number(target.dataset.click));
          made.fit();
          resize.observe(target);
        }
      },
      { rootMargin: "800px" },
    );
    const row = (id, click, said) => {
      const frame = make("div", { className: "frame", title: "Open this slide" });
      Object.assign(frame.dataset, { beat: id, click });
      frame.addEventListener("click", (event) => {
        if (event.composedPath()[0].closest?.("a")) return;
        Object.assign(at, { beat: id, click });
        show("slides");
      });
      near.observe(frame);
      return make("div", { className: "click" }, frame, make("div", { innerHTML: said }));
    };
    $("ui-clicks").append(row("", 0, "<em>Title slide</em>"));
    for (const beat of beats) {
      const head = make("h2", { innerHTML: beat.title, className: beat.parent ? "down" : "" });
      if (beat.parent) head.prepend(make("small", { textContent: "Detail: " }));
      head.dataset.at = beat.id;
      const notes = notesOf(beat);
      $("ui-clicks").append(
        head,
        row(beat.id, 0, "<em>Before the first note</em>"),
        ...notes.map((li, i) => row(beat.id, i + 1, li.innerHTML)),
      );
    }
  };

  // ---- reading ------------------------------------------------------------

  // A picture keeps the width it needs: words that would run under the notes, or
  // a drawing too small to read, put the notes below it instead of beside it.
  const READABLE = 560; // px; a chart's smallest words are then about 10 px
  const fit = new ResizeObserver((entries) => {
    for (const { target: pair } of entries) {
      const picture = pair.querySelector(".picture");
      if (!picture || !pair.clientWidth) continue; // in a closed detail
      pair.classList.remove("stack");
      const drawn = picture.querySelector("svg, img");
      const cramped = picture.scrollWidth > picture.clientWidth + 1 || (drawn && picture.clientWidth < READABLE);
      pair.classList.toggle("stack", Boolean(cramped));
    }
  });
  for (const pair of document.querySelectorAll("#ui-read .pair")) fit.observe(pair);

  // Point at (or tap) a note to dim everything it is not about. Nothing moves.
  for (const pair of document.querySelectorAll("#ui-read .pair")) {
    const notes = [...pair.querySelectorAll(".notes > li")];
    const targets = (note) => note.dataset.at.split(" ").filter(Boolean).flatMap((t) => [...parts(document, t)]);
    const all = [...new Set(notes.flatMap(targets))];
    let pinned = null;
    const point = (note) => {
      const lit = note ? targets(note) : [];
      for (const other of notes) other.classList.toggle("lit", other === note && lit.length > 0);
      for (const item of all) {
        const on = lit.some((x) => x === item || x.contains(item) || item.contains(x));
        item.classList.toggle("dim", lit.length > 0 && !on);
      }
    };
    for (const note of notes) {
      note.addEventListener("pointerenter", () => pinned || point(note));
      note.addEventListener("pointerleave", () => pinned || point(null));
      note.addEventListener("click", () => {
        pinned = pinned === note || !targets(note).length ? null : note;
        point(pinned);
      });
    }
  }
  const reveal = (id) => {
    const target = $(id);
    if (target?.tagName === "DETAILS") target.open = true;
    target?.scrollIntoView();
  };
  // The beat a scrolled view is at: the last one whose heading has passed the top.
  let settledAt; // where opening a view scrolled it to
  const scrolledTo = () => {
    if (Math.abs(scrollY - settledAt) < 8) return at;
    const marks =
      view === "read"
        ? beats.map((b) => [b.id, 0, $(b.id)])
        : [...document.querySelectorAll("#ui-clicks .frame")].map((f) => [
            f.dataset.beat, Number(f.dataset.click), f,
          ]);
    const passed = marks.filter(
      ([, , node]) => node.checkVisibility() && node.getBoundingClientRect().top < innerHeight / 3,
    );
    const [beat = "", click = 0] = passed.at(-1) ?? [];
    return { beat, click };
  };

  // ---- the views ----------------------------------------------------------

  const views = ["read", "slides", "clicks"];
  async function show(to) {
    view = to;
    for (const name of views) {
      $(`ui-${name}`).hidden = name !== to;
      document.querySelector(`#ui-views [data-view="${name}"]`).setAttribute("aria-pressed", name === to);
    }
    if (to !== "slides" && document.body.classList.contains("bare")) bare(false);
    if (to === "slides") {
      const { beat, click } = at; // building the player starts it at the opening slide
      if (!deck) await buildSlides();
      deck.layout();
      if (!receiver) go(beat, click);
      sync();
      scrollTo(0, 0);
    } else if (to === "clicks") {
      if (!$("ui-clicks").childElementCount) buildClicks();
      const row = document.querySelector(
        `#ui-clicks .frame[data-beat="${at.beat}"][data-click="${at.click}"]`,
      );
      if (at.beat) (at.click ? row : row.parentNode.previousSibling).scrollIntoView();
      else scrollTo(0, 0);
    } else if (at.beat) reveal(at.beat);
    else scrollTo(0, 0);
    settledAt = scrollY;
    setParam("view", to === "read" ? null : to);
  }

  for (const button of document.querySelectorAll("#ui-views [data-view]"))
    button.addEventListener("click", () => {
      if (button.dataset.view === view) return;
      if (view !== "slides") Object.assign(at, scrolledTo());
      show(button.dataset.view);
    });
  const nav = (on) => {
    setParam("nav", on ? null : "off");
    document.body.classList.toggle("nav-off", !on);
    bare(false);
  };
  document.querySelector("#ui-views .dismiss").addEventListener("click", () => nav(false));
  $("ui-views-show").addEventListener("click", () => nav(true));
  $("ui-present").addEventListener("click", () => {
    if (view !== "slides") Object.assign(at, scrolledTo());
    present();
  });
  $("ui-exit").addEventListener("click", () => bare(false));
  $("ui-back").addEventListener("click", back);
  $("ui-forward").addEventListener("click", forward);

  // A link to a beat opens it in the view it was followed in.
  document.addEventListener("click", (event) => {
    const a = event.composedPath()[0].closest?.('a[href^="#"]');
    if (!a || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const to = parse(a.getAttribute("href"));
    if (!to.beat) return;
    event.preventDefault();
    step = "pushState";
    if (view !== "slides") Object.assign(at, to);
    if (view === "slides") go(to.beat);
    else show(view);
    step = "replaceState";
  });
  document.addEventListener("keydown", (event) => {
    if (view !== "slides" || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.key !== "n" || document.body.classList.contains("bare")) return;
    setParam("notes", params.get("notes") === "off" ? null : "off");
    bare(false);
  });
  addEventListener("hashchange", () => {
    Object.assign(at, parse(location.hash));
    show(view);
  });
  // On paper nothing can be opened, so print every detail, in any browser.
  let closed = [];
  addEventListener("beforeprint", () => {
    closed = [...document.querySelectorAll("#ui-read details:not(.contents):not([open])")];
    for (const detail of closed) detail.open = true;
  });
  addEventListener("afterprint", () => {
    for (const detail of closed) detail.open = false;
  });
  let idle;
  document.addEventListener("pointermove", () => {
    document.body.classList.add("mouse-moving");
    clearTimeout(idle);
    idle = setTimeout(() => document.body.classList.remove("mouse-moving"), 1500);
  });

  Object.assign(at, parse(location.hash));
  document.body.classList.toggle("nav-off", params.get("nav") === "off");
  bare(receiver);
  const ready = show(receiver ? "slides" : views.includes(params.get("view")) ? params.get("view") : "read");
  window.talk = { ready, go, at }; // for `talk shots` and tests
})();
