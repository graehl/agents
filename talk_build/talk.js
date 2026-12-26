// Three views of one talk. The reading page is the document; the slides and the
// click-by-click list are copies of its pictures, so each picture is stored once.
// The address says what is shown: ?view=slides#beat-id.3 is that beat's third note.
(() => {
  const { title, subtitle, beats, evidence = [], light, css, minutes } = JSON.parse(
    document.getElementById("talk-data").textContent,
  );
  const byId = new Map(beats.map((b) => [b.id, b]));
  const evById = new Map(evidence.map((e) => [e.id, e]));
  let reviewOn = false;
  const $ = (id) => document.getElementById(id);
  const params = new URLSearchParams(location.search);
  const alone = params.has("bare"); // the slide and nothing else, for pictures of it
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

  // The notes of a beat, for the panel and the speaker's window: a click goes to one.
  const noteList = (beat) => {
    const list = $(beat.id).querySelector(".notes").cloneNode(true);
    [...list.children].forEach((li, i) => 
      li.addEventListener("click", (event) => event.target.closest("a") || go(beat.id, i + 1)),
    );
    return list;
  };
  const markNotes = (list, click) =>
    [...list.children].forEach((li, i) => {
      li.className = i + 1 < click ? "said" : i + 1 === click ? "now" : "later";
    });
  const detailList = (beat) =>
    beat.downs.length > 0 &&
    make(
      "div",
      { className: "downs" },
      make("h3", { textContent: "Details" }),
      make("ul", {}, ...beat.downs.map((d) => make("li", {}, beatLink(byId.get(d))))),
    );

  // A target is one element, or every element that says it is part of it.
  const parts = (root, target) => root.querySelectorAll(`[id="${target}"], [data-part~="${target}"]`);

  // ---- pictures that move ---------------------------------------------------

  // A picture is a function of its position among its drawings, so going back plays the
  // same move backwards, and a jump shows where the move would have ended.
  const NUMBER = /-?\d+(?:\.\d+)?/g;
  const mix = (from, to, part) => {
    if (from.replace(NUMBER, "#") !== to.replace(NUMBER, "#")) return part < 0.5 ? from : to;
    const ends = to.match(NUMBER) ?? [];
    let i = 0;
    return from.replace(NUMBER, (start) => {
      const end = ends[i++];
      return start === end ? start : `${+(+start + (end - start) * part).toFixed(2)}`;
    });
  };
  // A number that changes is never shown between its two values, which nobody measured. It
  // goes at `gone` and the new one comes at `back`, as parts of the move.
  const swap = (text, holder, from, to, part, gone = 0, back = 1) => {
    const FADE = 0.12;
    text.data = part < (gone + back) / 2 ? from : to;
    const seen = Math.max(1 - (part - gone) / FADE, 1 - (back - part) / FADE);
    holder.style.opacity = seen >= 1 ? "" : Math.max(0, seen);
  };
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  // Takes put, which shows any position, from where it is to another one: at once, or in time.
  const player = (put, position) => {
    let goal = position;
    let running = 0;
    const show = (next) => put((position = next));
    return (to, seconds, play, done = () => {}) => {
      if (to === goal && (play || position === goal)) return;
      cancelAnimationFrame(running);
      goal = to;
      const finish = () => (show(goal), done());
      if (!play || calm.matches || document.hidden) return finish();
      const from = position;
      const began = performance.now();
      const tick = (now) => {
        const part = Math.min(1, Math.max(0, now - began) / (seconds * 1000));
        if (part === 1) return finish();
        show(from + (goal - from) * (part * part * (3 - 2 * part)));
        running = requestAnimationFrame(tick);
      };
      show(from);
      running = requestAnimationFrame(tick);
    };
  };
  const mover = (svg, { stops, changes, smooth, seconds, stages }) => {
    const nodes = [svg, ...svg.querySelectorAll("*")];
    // Where words change, in an element or after it, there has to be a text to hold them.
    const texts = changes.map(([index, key]) => {
      if (key !== null && key !== "#tail") return;
      const [node, beside] = [nodes[index], key === null ? "firstChild" : "nextSibling"];
      if (node[beside]?.nodeType !== 3) node[key === null ? "prepend" : "after"]("");
      return node[beside];
    });
    const put = (position) => {
      const near = smooth ? Math.floor(position) : Math.round(position);
      const part = position - near;
      changes.forEach(([index, key, drawings], i) => {
        const [from, to] = [drawings[near], smooth && part ? drawings[near + 1] : drawings[near]];
        const seg = stages?.[i];
        const local = seg && part > 0 && part < 1
          ? Math.min(1, Math.max(0, (part - seg[0]) / Math.max(1e-4, seg[1] - seg[0])))
          : part;
        if (!texts[i]) nodes[index].setAttribute(key, from === to ? from : mix(from, to, local));
        else if (smooth) swap(texts[i], nodes[index], from, to, from === to ? 1 : local);
        else texts[i].data = from; // a scene says itself what is hidden
      });
    };
    const play = player(put, NaN); // a copy of a picture may be anywhere: the first call sets it all
    return (state, moving) => play(stops[state], seconds, moving);
  };

  // Zero-network FLIP morphing for .magic-move progressive code blocks.
  const magicMover = (el, host) => {
    const code = el?.querySelector("code");
    if (!code || !el.dataset.mm) return () => {};
    const steps = JSON.parse(el.dataset.mm);
    let current = -1;
    return (state, play) => {
      const idx = Math.max(0, Math.min(steps.length - 1, state ?? 0));
      if (idx === current) return;
      const animate = play && current >= 0 && !calm.matches && !document.hidden;
      const before = new Map();
      if (animate) {
        for (const tok of code.querySelectorAll("[data-tok]")) {
          before.set(tok.dataset.tok, tok.getBoundingClientRect());
        }
      }
      code.innerHTML = steps[idx];
      current = idx;
      if (!animate) return;
      const zoom =
        code.offsetWidth > 0
          ? code.getBoundingClientRect().width / code.offsetWidth
          : parseFloat(host?.dataset.scale || "1") || 1;
      for (const tok of code.querySelectorAll("[data-tok]")) {
        const prev = before.get(tok.dataset.tok);
        if (prev) {
          const now = tok.getBoundingClientRect();
          const dx = (prev.left - now.left) / zoom;
          const dy = (prev.top - now.top) / zoom;
          if (Math.abs(dx) > 0.5 || Math.abs(dy) > 0.5) {
            tok.animate(
              [{ transform: `translate(${dx}px, ${dy}px)` }, { transform: "none" }],
              { duration: 520, easing: "cubic-bezier(0.22, 1, 0.36, 1)" },
            );
          }
        } else {
          tok.animate([{ opacity: 0 }, { opacity: 1 }], {
            duration: 420,
            delay: 110,
            fill: "backwards",
          });
        }
      }
    };
  };

  // A row that comes from an earlier one: at 0 its marks and numbers lie on that one's,
  // at 1 they are its own. Its name only fades in, since the name is what is not the same.
  const ARRIVAL = 0.7; // seconds
  const words = (node) => {
    const walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) if (/\d/.test(walker.currentNode.data)) return walker.currentNode;
  };
  const arrival = (to, from) => {
    const puts = [];
    const change = (start, end, set) => start !== end && puts.push((part) => set(part === 1 ? end : mix(start, end, part)));
    if (to.tagName === "TR") {
      // The rows are measured, not the cells: inside a blurred row a cell's place counts from the row.
      [...to.cells].forEach((cell, i) => {
        const other = from.cells[i];
        if (!other || !words(cell) || !words(other) || cell.classList.contains("name")) return;
        puts.push((part) => (cell.style.transform = part === 1 ? "" : `translateY(${(from.offsetTop - to.offsetTop) * (1 - part)}px)`));
        const [was, is] = [other, cell].map((c) => c.querySelector(".bar"));
        if (was && is) change(was.style.width, is.style.width, (width) => (is.style.width = width));
        const text = words(cell);
        const holder = make("span");
        text.replaceWith(holder);
        holder.append(text);
        const [old, own] = [words(other).data, text.data];
        // Without a bar the number is what moves: the old one goes along, and turns into the new one there.
        if (is || old !== own) puts.push((part) => swap(text, holder, old, own, part, is ? 0 : 0.7));
      });
    } else {
      const isText = (e) => e.tagName === "text";
      const marks = (part) => [...part.querySelectorAll(":not(g)")].filter((e) => !e.closest(".name"));
      // Each series comes from its own mark, and the line between marks from the other line.
      const parts = (row) => {
        const own = [...row.querySelectorAll(":scope > [data-part]")];
        if (!own.length) return new Map([["", row]]);
        const counts = new Map();
        return new Map(
          own.map((e) => {
            const base = `${e.dataset.part}|${marks(e).some(isText)}`;
            const n = counts.get(base) ?? 0;
            counts.set(base, n + 1);
            return [`${base}|${n}`, e];
          }),
        );
      };
      const shape = (e) => e.tagName + (e.getAttribute("d") ?? "").replace(NUMBER, "");
      const middle = (shapes) => {
        const { x, y, width, height } = shapes.at(-1).getBBox();
        return [x + width / 2, y + height / 2];
      };
      const olds = parts(from);
      for (const [key, part] of parts(to)) {
        const old = olds.get(key);
        if (!old) {
          puts.push((at) => (part.style.opacity = at === 1 ? "" : at));
          continue;
        }
        const [was, is] = [marks(old), marks(part)];
        const alike = was.map(shape).join() === is.map(shape).join();
        const pairs = alike ? is.map((e, i) => [was[i], e]) : [[was.find(isText), is.find(isText)]];
        for (const [start, end] of pairs.filter(([a, b]) => a && b)) {
          for (const { name, value } of [...end.attributes])
            if (start.hasAttribute(name)) change(start.getAttribute(name), value, (text) => end.setAttribute(name, text));
          if (isText(end)) {
            const [before, after] = [start.textContent, end.textContent];
            puts.push((at) => swap(end.firstChild, end, before, after, at));
          }
        }
        // A mark of another shape, as each role has its own, cannot turn into this one, so
        // it sets out from the place of the other. The dot is drawn after its range.
        const [there, here] = [was, is].map((all) => all.filter((e) => !isText(e)));
        if (!alike && there.length && here.length)
          puts.push((at) => {
            const [a, b] = at === 1 ? [[0, 0], [0, 0]] : [middle(there), middle(here)];
            const way = a.map((start, i) => `${(start - b[i]) * (1 - at)}px`).join(" ");
            for (const e of here) e.style.translate = at === 1 ? "" : way;
          });
      }
    }
    for (const name of to.querySelectorAll(".name")) puts.push((part) => (name.style.opacity = part === 1 ? "" : part));
    return player((part) => puts.forEach((put) => put(part)), 1);
  };

  // ---- one slide ----------------------------------------------------------

  const sheet = new CSSStyleSheet();
  sheet.replaceSync(css);

  // A shadow root keeps a copy's ids and styles away from every other copy.
  const slide = (beat, { review = true } = {}) => {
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
    for (const e of picture.querySelectorAll(".dim, .marked")) e.classList.remove("dim", "marked");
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
    if (review) {
      if (reviewOn && !document.body.classList.contains("bare")) host.classList.add("review-mode");
      wireReview(root, host, beat.id);
    }
    const arrivals = new Map(
      Object.entries(beat.arrivals ?? {}).map(([to, from]) => [to, arrival(root.getElementById(to), root.getElementById(from))]),
    );
    const leaving = new Set(); // rows on their way back
    let last; // the click shown before this one
    const movers = Object.entries(beat.motions ?? {}).map(([id, motion]) => [id, mover(root.getElementById(id), motion)]);
    const magics = (beat.magic ?? []).map((id) => [
      id,
      magicMover(root.getElementById(id), host),
    ]);
    let fitted = false;
    return {
      host,
      show(click, moving = false) {
        const play = moving && Math.abs(click - last) <= 1; // only a step moves things, not a jump
        for (const [target, state] of Object.entries(beat.states[click])) {
          const look = () => {
            for (const part of parts(root, target)) {
              Object.assign(part.style, light[state], { transition: "" });
              part.classList.toggle("marked", state === "marked");
            }
          };
          const arrive = arrivals.get(target);
          const was = beat.states[last]?.[target];
          if (!arrive || (was !== "future" && state !== "future")) look();
          else if (!play || was === state) {
            leaving.delete(target);
            arrive(1, 0, false);
            look();
          } else if (state !== "future") {
            look();
            parts(root, target)[0].style.transition = "none"; // the copy is there at once, not out of a blur
            if (!leaving.delete(target)) arrive(0, 0, false);
            arrive(1, ARRIVAL, true);
          } else {
            leaving.add(target);
            arrive(0, ARRIVAL, true, () => {
              leaving.delete(target);
              look();
              arrive(1, 0, false);
            });
          }
        }
        last = click;
        for (const [id, move] of movers) move(beat.poses[click][id], play);
        for (const [id, move] of magics) move(beat.poses[click][id], play);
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
  let shown; // the one of them on screen
  const left = new Map(); // the click at which a beat was left for its detour
  const here = () => slides.find((s) => (s.beat?.id ?? "") === at.beat);
  const go = (id, click = 0) => {
    const to = slides.find((s) => (s.beat?.id ?? "") === id);
    if (to.beat?.parent && at.beat === to.beat.parent) left.set(at.beat, at.click);
    deck.slide(to.h, to.v, click - 1);
  };
  const above = (beat) => ({
    beat: beat.parent,
    click: left.get(beat.parent) ?? byId.get(beat.parent).notes,
  });
  const visit = (place) => place && go(place.beat, place.click);
  const up = () => {
    const { beat } = here();
    if (beat?.parent) visit(above(beat));
  };
  const down = () => {
    const { beat } = here();
    if (!beat) return;
    const family = beat.parent ? byId.get(beat.parent).downs : beat.downs;
    const next = family[family.indexOf(beat.id) + 1]; // a beat is before its first detour
    if (next) go(next);
  };
  // Forward stays on the main talk: a detour is entered on purpose, and ends where it began.
  const following = () => {
    const { beat, h } = here();
    if (beat && at.click < beat.notes) return { beat: beat.id, click: at.click + 1 };
    if (beat?.parent) return above(beat);
    const next = slides.find((s) => s.h === h + 1 && !s.v);
    return next ? { beat: next.beat.id, click: 0 } : null;
  };
  const forward = () => visit(following());
  // The next slide, whatever is left unsaid here, passing those the speaker is told to skip.
  const skip = () => {
    const { h } = here();
    const next = slides.find((s) => s.h > h && !s.v && !speaker?.isCut(s.beat));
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
      const notes = noteList(beat);
      markNotes(notes, at.click);
      body.append(notes);
      const details = detailList(beat);
      if (details) body.append(details);
      notes.querySelector(".now")?.scrollIntoView({ block: "nearest" });
    }
    const mains = slides.filter((s) => !s.v).length;
    $("ui-step").textContent = beat?.parent ? "detail" : `${h + 1} / ${mains}`;
    $("ui-back").disabled = !h && !at.click;
    $("ui-forward").disabled = !beat?.parent && h === mains - 1 && at.click === beat.notes;
  };
  let placed = false; // an address or another view leads here, which is no step
  const sync = () => {
    const { h, v, f } = deck.getIndices();
    const now = slides.find((s) => s.h === h && s.v === (v || 0));
    at.beat = now.beat?.id ?? "";
    at.click = now.beat ? (f ?? -1) + 1 : 0;
    now.slide.show(at.click, shown === now && !placed);
    shown = now;
    now.slide.fit();
    hideEvPop();
    panel();
    speaker?.update();
    record();
  };

  const moves = {
    32: (event) => (event.shiftKey ? back() : forward()), 34: forward,
    39: (event) => (event.shiftKey ? skip() : forward()),
    33: back, 37: back, 40: down, 38: up,
  };
  // The speaker's window has the keys that move, and B, but none that would change
  // what else the audience's window shows.
  const press = ({ keyCode, shiftKey }) => {
    if (keyCode === 66 || keyCode === 190) deck.togglePause();
    else if (moves[keyCode]) moves[keyCode]({ shiftKey });
    else return false;
    return true;
  };

  const buildSlides = async () => {
    slides = [];
    const section = (beat, h, v) => {
      const made = slide(beat);
      if (beat) made.show(0); // or the arriving slide fades from fully shown
      const node = make("section", {}, made.host);
      for (let i = 0; i < (beat?.notes ?? 0); i++) { // reveal steps through these
        const step = make("span", { className: "fragment" });
        step.dataset.fragmentIndex = i;
        node.append(step);
      }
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
      hash: false, respondToHashChanges: false, scrollActivationWidth: null,
      touch: false, // its swipes would leave a detour sideways; see below
      backgroundTransition: "none", viewDistance: 2,
      keyboardCondition: () => view === "slides",
      keyboard: {
        ...moves, 78: null, 76: null, 80: null, 72: null, 74: null, 75: null,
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
    for (const name of ["slidechanged", "fragmentshown", "fragmenthidden"]) deck.on(name, sync);
    for (const name of ["paused", "resumed"]) deck.on(name, () => speaker?.update());
    new ResizeObserver(() => deck.layout()).observe(document.querySelector("#ui-slides .reveal"));
  };

  // ---- presenting ---------------------------------------------------------

  let speaker = null;
  const delivery = { started: null, reached: new Map() };
  let hiding;
  const hint = (text) => {
    $("ui-hint").textContent = text;
    $("ui-hint").hidden = false;
    clearTimeout(hiding);
    hiding = setTimeout(() => ($("ui-hint").hidden = true), 9000);
  };
  const bare = (on) => {
    document.body.classList.toggle("bare", on);
    if (on) hideEvPop();
    applyReviewClasses();
    $("ui-views").hidden = on || params.get("nav") === "off";
    $("ui-views-show").hidden = on || params.get("nav") !== "off";
    $("ui-exit").hidden = !on || alone;
    document.body.classList.toggle("notes-off", on || params.get("notes") === "off");
    if (!on && document.fullscreenElement) document.exitFullscreen();
    deck?.layout();
  };
  async function present() {
    const open = speaker && !speaker.win.closed;
    // Before anything is awaited, or a browser may no longer count this as the click's.
    const win = open ? speaker.win : window.open("", "", "popup,width=1240,height=780");
    await show("slides");
    if (open) win.focus();
    else if (win)
      speaker = openSpeaker(win, {
        title, beats, css, at, delivery, leftAt: (id) => above(byId.get(id)).click, slide: (id) => slide(byId.get(id), { review: false }), beatLink, noteList, markNotes,
        detailList, following, go, press, followLink,
        isBlack: () => deck.isPaused(),
        minutes: () => Number(params.get("minutes")) || minutes,
        setMinutes: (value) => setParam("minutes", value === minutes ? null : value),
      });
    if (!win)
      return hint(
        "This viewer does not allow a second window. Open the talk's file, or its page in the " +
          "project browser, in a browser tab of its own to present with notes on another screen.",
      );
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
      if (priorityLabel(beat)) head.append(make("small", { textContent: ` (${priorityLabel(beat)})` }));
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
  const settle = (pair) => {
    const picture = pair.querySelector(".picture");
    if (!picture || !pair.clientWidth) return; // in a closed detail
    pair.classList.remove("stack");
    const drawn = picture.querySelector("svg, img");
    const cramped = picture.scrollWidth > picture.clientWidth + 1 || (drawn && picture.clientWidth < READABLE);
    pair.classList.toggle("stack", Boolean(cramped));
  };
  const pairs = [...document.querySelectorAll("#ui-read .pair")];
  const fit = new ResizeObserver((entries) => entries.forEach((entry) => settle(entry.target)));
  for (const pair of pairs) fit.observe(pair);

  // Point at (or tap, or step to) a note to dim everything it is not about.
  let pinned = null; // {note, clear, tapped}: a tapped note stays lit; a stepped one until the mouse points
  let place = null; // the note or detail last pointed at or stepped to, where the keys go on from
  let stepped = false; // a key moved the page under the mouse, which points at nothing by that
  const pin = (next) => {
    pinned?.clear();
    pinned = next;
  };
  const pointAt = new Map(); // each note's own way to be pinned
  for (const pair of pairs) {
    const notes = [...pair.querySelectorAll(".notes > li")];
    const named = (note) => note.dataset.at.split(" ").filter(Boolean);
    const targets = (note) => named(note).flatMap((t) => [...parts(document, t)]);
    const all = [...new Set(notes.flatMap(targets))];
    // A picture that moves shows what the note says, and stays there when the note is left.
    const beat = byId.get(pair.closest("details, section").id);
    const movers = Object.entries(beat.motions ?? {}).map(([id, motion]) => {
      const move = mover($(id), motion);
      const rest = () => move(motion.stops.length - 1, false);
      rest();
      addEventListener("beforeprint", rest);
      return [id, move];
    });
    const magics = (beat.magic ?? []).map((id) => {
      const el = $(id);
      const move = magicMover(el);
      const last = el?.dataset.mm ? JSON.parse(el.dataset.mm).length - 1 : 0;
      const rest = () => move(last, false);
      rest();
      addEventListener("beforeprint", rest);
      return [id, move];
    });
    const point = (note) => {
      if (note) {
        const step = beat.poses[notes.indexOf(note) + 1];
        for (const [id, move] of movers) move(step[id], true);
        for (const [id, move] of magics) move(step[id], true);
      }
      const lit = note ? targets(note) : [];
      for (const other of notes) other.classList.toggle("lit", other === note);
      for (const item of all) {
        const on = lit.some((x) => x === item || x.contains(item) || item.contains(x));
        item.classList.toggle("dim", lit.length > 0 && !on);
        // A cell says first its own name, then the column it is also part of.
        const own = "cell" in item.dataset && item.dataset.part.split(" ")[0];
        item.classList.toggle("marked", Boolean(own && note && named(note).includes(own)));
      }
    };
    for (const note of notes) {
      note.tabIndex = -1; // so that a screen reader follows the steps
      pointAt.set(note, (tapped) => {
        pin({ note, tapped, clear: () => point(null) });
        point(note);
        place = note;
      });
      const hover = () => {
        if (stepped || pinned?.tapped) return;
        pin(null);
        point(note);
        place = note;
      };
      note.addEventListener("pointerenter", hover);
      note.addEventListener("pointermove", (event) => {
        if (!stepped || !(event.movementX || event.movementY)) return;
        stepped = false; // the mouse itself moved, so it points again
        hover();
      });
      note.addEventListener("click", () => (pinned?.tapped && pinned.note === note ? pin(null) : pointAt.get(note)(true)));
    }
    // Not on leaving a note: the gap before the next one would light everything for a moment.
    pair.querySelector(".notes").addEventListener("pointerleave", () => pinned || stepped || point(null));
  }
  document.addEventListener("pointermove", (event) => {
    if (event.movementX || event.movementY) stepped = false;
  });
  document.addEventListener("wheel", () => (stepped = false), { passive: true });

  // The next of these on the page, from the place the reader is at. A place that was
  // scrolled away is forgotten: what is on screen then says where the reader is.
  const barBottom = () => Math.max(0, $("ui-views").getBoundingClientRect().bottom);
  const placeInView = () => {
    const at = place?.checkVisibility() && place.getBoundingClientRect();
    return at && at.bottom > barBottom() && at.top < innerHeight;
  };
  const nextOf = (nodes, by, reachable = (node) => node.checkVisibility()) => {
    const shown = nodes.filter(reachable);
    const top = barBottom();
    if (placeInView()) {
      const side = by > 0 ? Node.DOCUMENT_POSITION_FOLLOWING : Node.DOCUMENT_POSITION_PRECEDING;
      const beyond = shown.filter((node) => place.compareDocumentPosition(node) & side);
      return by > 0 ? beyond[0] : beyond.at(-1);
    }
    const below = (node) => node.getBoundingClientRect().top >= top;
    return by > 0 ? shown.find(below) : shown.findLast((node) => !below(node));
  };
  const stepNote = (by) => {
    // From inside an open detail the steps go through its slide's other details, opening
    // them, and leave at the slide's own notes or the next slide's. From outside, a closed
    // detail is passed over.
    const inside = placeInView() && place.closest("section.talk details[open]");
    const sibling = (note) => inside && note.closest("details")?.parentNode === inside.parentNode;
    const to = nextOf([...pointAt.keys()], by, (note) => note.checkVisibility() || sibling(note));
    if (!to) return;
    const detail = to.closest("details");
    if (detail && !detail.open) {
      detail.open = true;
      settle(detail.querySelector(".pair"));
    }
    stepped = true;
    pointAt.get(to)(false);
    to.focus({ preventScroll: true });
    const block = to.closest("details, section");
    const pair = to.closest(".pair").getBoundingClientRect();
    if (pair.bottom > innerHeight || block.getBoundingClientRect().top < barBottom()) block.scrollIntoView();
    to.scrollIntoView({ block: "nearest" }); // where picture and notes do not fit at once
  };
  const summaries = [...document.querySelectorAll("#ui-read summary")];
  const stepDetail = (by) => {
    const to = nextOf(summaries, by);
    if (!to) return false; // past the last one, Tab is the browser's again
    stepped = true;
    pin(null);
    to.focus({ preventScroll: true });
    to.scrollIntoView({ block: "nearest" });
    return true;
  };
  for (const summary of summaries) summary.addEventListener("focus", () => (place = summary));
  // An opened detail is brought into view, as much of it as fits.
  for (const detail of document.querySelectorAll("#ui-read details"))
    detail.querySelector("summary").addEventListener("click", () => {
      detail.addEventListener(
        "toggle",
        () => {
          if (!detail.open) return;
          const pair = detail.querySelector(".pair");
          if (pair) settle(pair);
          detail.scrollIntoView({ block: "nearest" });
        },
        { once: true },
      );
    });
  const reveal = (id) => {
    const target = $(id);
    if (target?.tagName === "DETAILS") target.open = true;
    target?.scrollIntoView();
  };
  // The beat a scrolled view is at: the last one whose heading has passed the top.
  let settledAt; // where opening a view scrolled it to
  const scrolledTo = () => {
    if (view === "evidence") return at;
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

  // ---- evidence view & review mode ----------------------------------------

  const hideEvPop = () => {
    const pop = $("ui-ev-pop");
    if (pop) pop.hidden = true;
  };
  const showEvPop = (entry, event, extraCount = 0) => {
    const pop = $("ui-ev-pop");
    if (!pop || !entry) return;
    const rows = [];
    if (entry.locators?.length)
      rows.push(make("div", { className: "ev-pop-row" }, make("strong", { textContent: "Ref: " }), entry.locators.join("; ")));
    if (entry.resolvedPath)
      rows.push(make("div", { className: "ev-pop-row" }, make("strong", { textContent: "Resolved: " }), entry.resolvedPath));
    if (entry.run)
      rows.push(make("div", { className: "ev-pop-row" }, make("strong", { textContent: "Run: " }), entry.run));
    if (entry.commit)
      rows.push(make("div", { className: "ev-pop-row" }, make("strong", { textContent: "Commit: " }), entry.commit));
    if (entry.command)
      rows.push(make("div", { className: "ev-pop-row" }, make("strong", { textContent: "Command: " }), entry.command));
    if (entry.detail)
      rows.push(make("div", { className: "ev-pop-row" }, make("strong", { textContent: entry.kind === "trim" ? "Trimmed: " : "Repro: " }), entry.detail.slice(0, 220)));
    const head = make(
      "div",
      { className: `ev-pop-head ev-${entry.status || "no-locator"}` },
      make("span", { className: "ev-pill", textContent: entry.status || "no-locator" }),
      make("span", { className: "ev-target", textContent: entry.target ? `#${entry.target}` : `#${entry.beat || entry.id}` }),
    );
    const hintText = extraCount > 0
      ? `Click to open in Evidence view (+${extraCount} more linked)`
      : "Click to open in Evidence view";
    pop.replaceChildren(
      head,
      entry.note ? make("div", { className: "ev-pop-claim", textContent: entry.note }) : "",
      ...rows,
      make("div", { className: "ev-pop-hint", textContent: hintText }),
    );
    pop.hidden = false;
    const x = Math.min(event.clientX + 14, innerWidth - pop.offsetWidth - 12);
    const y = Math.min(event.clientY + 14, innerHeight - pop.offsetHeight - 12);
    pop.style.left = `${Math.max(8, x)}px`;
    pop.style.top = `${Math.max(8, y)}px`;
  };

  function wireReview(root, leaveHost = root, slideBeatId = "") {
    if (!evidence.length) return;
    const addBacked = (el, id, first) => {
      const cur = (el.dataset.evBacked || "").split(" ").filter(Boolean);
      if (cur.includes(id)) return;
      if (first) cur.unshift(id);
      else cur.push(id);
      el.dataset.evBacked = cur.join(" ");
    };
    for (const entry of evidence) {
      if (slideBeatId && entry.beat && entry.beat !== slideBeatId) continue;
      let matched = false;
      if (entry.domTarget) {
        const sels = `[id='${CSS.escape(entry.domTarget)}'], [data-part~='${CSS.escape(entry.domTarget)}']`;
        for (const el of root.querySelectorAll(sels)) {
          addBacked(el, entry.id, true);
          matched = true;
        }
      }
      if (!matched && entry.beat) {
        const pic = slideBeatId
          ? root.querySelector(".picture")
          : root.querySelector(`[id='${CSS.escape(entry.beat)}'] .picture`);
        if (pic) addBacked(pic, entry.id, false);
      }
    }
    root.addEventListener("pointermove", (event) => {
      if (!reviewOn || document.body.classList.contains("bare")) return;
      const el = event.target?.closest?.("[data-ev-backed]");
      if (!el) return hideEvPop();
      const ids = el.dataset.evBacked.split(" ").filter(Boolean);
      showEvPop(evById.get(ids[0]), event, ids.length - 1);
    });
    leaveHost.addEventListener("pointerleave", hideEvPop);
    root.addEventListener("click", (event) => {
      if (!reviewOn || document.body.classList.contains("bare")) return;
      if (event.target?.closest?.("a")) return;
      if (window.getSelection()?.toString().trim()) return;
      const el = event.target?.closest?.("[data-ev-backed]");
      if (!el) return;
      event.preventDefault();
      event.stopPropagation();
      hideEvPop();
      if (view === "read") {
        const sec = el.closest("details, section.talk");
        if (sec?.id && byId.has(sec.id)) {
          at.beat = sec.id;
          at.click = 0;
        }
      }
      const primary = el.dataset.evBacked.split(" ").filter(Boolean)[0];
      jumpToEvidence(primary);
    });
  }

  const applyReviewClasses = () => {
    const active = reviewOn && !document.body.classList.contains("bare");
    document.body.classList.toggle("review-mode", active);
    if (slides) {
      for (const s of slides) s.slide.host.classList.toggle("review-mode", active);
    }
    for (const host of document.querySelectorAll("#ui-clicks .slide")) {
      host.classList.toggle("review-mode", active);
    }
  };

  const setReview = (on) => {
    reviewOn = Boolean(on) && evidence.length > 0;
    $("ui-review")?.setAttribute("aria-pressed", String(reviewOn));
    applyReviewClasses();
    if (!reviewOn) hideEvPop();
    setParam("review", reviewOn ? "on" : null);
  };

  if (!evidence.length && $("ui-review")) $("ui-review").hidden = true;
  window.addEventListener("scroll", hideEvPop, { passive: true });
  document.addEventListener("keydown", hideEvPop);

  const NEEDS_REPRO = new Set(["record-missing", "meta-md", "no-producer", "unresolved", "ambiguous"]);
  let evFilter = "all";
  let evQuery = "";
  const applyEvFilter = () => {
    const q = evQuery.trim().toLowerCase();
    let totalVisible = 0;
    for (const group of document.querySelectorAll("#ui-evidence .ev-group")) {
      let visible = 0;
      for (const card of group.querySelectorAll(".ev-card")) {
        const st = card.dataset.status;
        const okStatus =
          evFilter === "all" ||
          (evFilter === "needs-repro" ? NEEDS_REPRO.has(st) : st === evFilter);
        const okText = !q || card.textContent.toLowerCase().includes(q);
        card.hidden = !(okStatus && okText);
        if (!card.hidden) visible++;
      }
      group.hidden = visible === 0;
      totalVisible += visible;
    }
    const empty = $("ui-evidence").querySelector(".ev-filter-empty");
    if (empty) empty.hidden = totalVisible > 0;
  };

  const makeEvCard = (item) => {
    const st = item.status || "no-locator";
    const card = make("article", { className: `ev-card ev-${st}` });
    if (item.id) card.id = `ev-card-${item.id}`;
    card.dataset.status = st;
    const headline =
      item.note ||
      item.claim ||
      (item.locators?.length ? item.locators.join("; ") : item.raw || "(no locator)");
    const top = make(
      "div",
      { className: "ev-card-top" },
      make("span", { className: "ev-pill", textContent: st === "hypothesis" ? "[?] hypothesis" : st }),
      item.target ? make("span", { className: "ev-target", textContent: `#${item.target}` }) : "",
      make("span", { className: "ev-claim", textContent: headline }),
    );
    const meta = make("dl", { className: "ev-meta" });
    const addMeta = (label, node) => {
      if (!node) return;
      meta.append(make("dt", { textContent: label }), make("dd", {}, node));
    };
    if (item.locators?.length) {
      const dd = make("span");
      item.locators.forEach((r, i) => {
        if (i) dd.append("; ");
        dd.append(make("code", { textContent: r }));
      });
      addMeta("Locators", dd);
    }
    if (item.resolvedPath) addMeta("Resolved", make("code", { textContent: item.resolvedPath }));
    if (item.run) addMeta("Run", make("code", { textContent: item.run }));
    if (item.commit) addMeta("Commit", make("code", { textContent: item.commit }));
    if (item.command) addMeta("Command", make("code", { textContent: item.command }));
    if (item.detail) addMeta(item.kind === "trim" ? "Trimmed detail" : "Reproduction", item.detail);
    card.append(top);
    if (meta.childElementCount) card.append(meta);
    return card;
  };

  const buildEvidence = () => {
    const holder = $("ui-evidence");
    holder.replaceChildren();
    const search = make("input", {
      type: "search",
      placeholder: "Filter refs, runs, commits, repro, trims…",
      ariaLabel: "Filter evidence",
    });
    search.addEventListener("input", () => {
      evQuery = search.value;
      applyEvFilter();
    });
    const chips = make("div", { className: "ev-chips" });
    for (const [val, lbl] of [
      ["all", "All"],
      ["run-record", "Run record"],
      ["needs-repro", "Needs repro"],
      ["repro", "Repro rider"],
      ["trim", "Trimmed"],
      ["tbd", "TBD"],
      ["hypothesis", "[?] Hypothesis"],
    ]) {
      const btn = make("button", { type: "button", textContent: lbl });
      btn.setAttribute("aria-pressed", String(val === "all"));
      btn.addEventListener("click", () => {
        evFilter = val;
        for (const b of chips.children) b.setAttribute("aria-pressed", String(b === btn));
        applyEvFilter();
      });
      chips.append(btn);
    }
    holder.append(
      make("header", {}, make("h1", { textContent: `Evidence — ${title}` })),
      make("div", { className: "ev-bar" }, search, chips),
    );

    const assigned = new Set();
    const inferBeat = (entry) => {
      if (entry.beat && byId.has(entry.beat)) return entry.beat;
      if (entry.domTarget) {
        const el = document.querySelector(`#ui-read [id='${CSS.escape(entry.domTarget)}'], #ui-read [data-ev='${CSS.escape(entry.id)}']`);
        const sec = el?.closest("details, section.talk");
        if (sec?.id && byId.has(sec.id)) return sec.id;
      }
      return "";
    };
    const byBeat = new Map();
    for (const entry of evidence) {
      const bid = inferBeat(entry);
      if (bid) {
        assigned.add(entry.id);
        if (!byBeat.has(bid)) byBeat.set(bid, []);
        byBeat.get(bid).push(entry);
      }
    }

    let totalCards = 0;
    for (const beat of beats) {
      const items = [
        ...(byBeat.get(beat.id) ?? []),
        ...(beat.tbds ?? []).map((t) => ({ status: "tbd", claim: t })),
        ...(beat.hyps ?? []).map((h) => ({ status: "hypothesis", claim: h })),
      ];
      if (!items.length) continue;
      totalCards += items.length;
      const head = make("div", { className: "ev-group-head" });
      const h2 = make("h2", { innerHTML: beat.title });
      if (beat.parent) h2.prepend(make("small", { textContent: "Detail: " }));
      const toSlide = make("button", { type: "button", textContent: "→ Slide" });
      toSlide.addEventListener("click", () => {
        Object.assign(at, { beat: beat.id, click: beat.notes });
        show("slides");
      });
      const toRead = make("button", { type: "button", textContent: "→ Reading" });
      toRead.addEventListener("click", () => {
        Object.assign(at, { beat: beat.id, click: 0 });
        show("read");
      });
      head.append(h2, make("div", { className: "ev-jumps" }, toSlide, toRead));
      const group = make("section", { className: "ev-group" }, head);
      for (const item of items) group.append(makeEvCard(item));
      holder.append(group);
    }

    const orphan = evidence.filter((e) => !assigned.has(e.id));
    if (orphan.length) {
      totalCards += orphan.length;
      const group = make(
        "section",
        { className: "ev-group" },
        make("div", { className: "ev-group-head" }, make("h2", { textContent: "Deck-wide evidence" })),
        ...orphan.map((e) => makeEvCard(e)),
      );
      holder.append(group);
    }
    if (!totalCards) {
      holder.append(
        make("p", {
          className: "ev-empty",
          textContent: "No talk.evidence.yaml entries, TBDs, or [?] hypotheses in this deck yet.",
        }),
      );
    } else {
      holder.append(
        make("p", {
          className: "ev-empty ev-filter-empty",
          textContent: "No matching items.",
          hidden: true,
        }),
      );
    }
  };

  async function jumpToEvidence(entryId) {
    await show("evidence");
    const card = $(`ev-card-${entryId}`);
    if (!card) return;
    if (card.hidden) {
      evFilter = "all";
      evQuery = "";
      const inp = $("ui-evidence").querySelector('input[type="search"]');
      if (inp) inp.value = "";
      for (const b of $("ui-evidence").querySelectorAll(".ev-chips button"))
        b.setAttribute("aria-pressed", String(b.textContent === "All"));
      applyEvFilter();
    }
    card.scrollIntoView({ block: "center" });
    card.classList.remove("ev-flash");
    void card.offsetWidth;
    card.classList.add("ev-flash");
    setTimeout(() => card.classList.remove("ev-flash"), 1600);
  }

  wireReview($("ui-read"));

  // ---- the views ----------------------------------------------------------

  const views = ["read", "slides", "clicks", "evidence"];
  async function show(to) {
    view = to;
    hideEvPop();
    for (const name of views) {
      $(`ui-${name}`).hidden = name !== to;
      document.querySelector(`#ui-views [data-view="${name}"]`).setAttribute("aria-pressed", name === to);
    }
    if (to !== "slides" && document.body.classList.contains("bare")) bare(false);
    if (to === "slides") {
      const { beat, click } = at; // building the player starts it at the opening slide
      if (!deck) await buildSlides();
      deck.layout();
      placed = true;
      go(beat, click);
      sync();
      placed = false;
      scrollTo(0, 0);
    } else if (to === "clicks") {
      if (!$("ui-clicks").childElementCount) buildClicks();
      const row = document.querySelector(
        `#ui-clicks .frame[data-beat="${at.beat}"][data-click="${at.click}"]`,
      );
      if (at.beat) (at.click ? row : row.parentNode.previousSibling).scrollIntoView();
      else scrollTo(0, 0);
    } else if (to === "evidence") {
      if (!$("ui-evidence").childElementCount) buildEvidence();
      scrollTo(0, 0);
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
  $("ui-review")?.addEventListener("click", () => setReview(!reviewOn));
  $("ui-present").addEventListener("click", () => {
    if (view !== "slides") Object.assign(at, scrolledTo());
    present();
  });
  $("ui-exit").addEventListener("click", () => bare(false));
  $("ui-back").addEventListener("click", back);
  $("ui-forward").addEventListener("click", forward);

  // The bar is for the mouse: taking the keyboard's place would leave the arrows and
  // Space with a button instead of the talk. Keep .title selectable so users can copy it.
  $("ui-views").addEventListener("mousedown", (event) => {
    if (!event.target.closest(".title")) event.preventDefault();
  });

  // A link to a beat opens it in the view it was followed in.
  function followLink(event) {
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
  }
  document.addEventListener("click", followLink);
  document.addEventListener("keydown", (event) => {
    if (view !== "read" || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.key === "Tab") {
      // Someone tabbing through the bar or the links goes on as in any page.
      const from = document.activeElement;
      if (!from.matches("body, #ui-read .notes > li, #ui-read summary")) return;
      if (from.parentNode.open && from.parentNode.querySelector("a")) return; // its links come next
      if (!stepDetail(event.shiftKey ? -1 : 1)) return;
    } else if (event.shiftKey) return;
    else if (event.key === "ArrowRight") stepNote(1);
    else if (event.key === "ArrowLeft") stepNote(-1);
    else if (event.key === "Escape") pin(null);
    else return (stepped = false); // it may scroll, and the mouse then points again
    event.preventDefault();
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

  // The browser's own tooltip is slow, small and never shown by a finger.
  for (const words of document.querySelectorAll("#ui-read [data-tip]")) {
    words.removeAttribute("title");
    words.ariaDescription = words.dataset.tip;
  }
  watchTips(document);

  Object.assign(at, parse(location.hash));
  document.body.classList.toggle("nav-off", params.get("nav") === "off");
  bare(alone);
  if (params.get("review") === "on") setReview(true);
  const ready = show(views.includes(params.get("view")) ? params.get("view") : "read");
  window.talk = { ready, go, at, show, setReview, speaker: () => speaker }; // for `talk shots` and tests
})();
