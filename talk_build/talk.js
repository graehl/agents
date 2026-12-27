// Three views of one talk. The reading page is the document; the slides and the
// click-by-click list are copies of its pictures, so each picture is stored once.
// The address says what is shown: ?view=slides#beat-id.3 is that beat's third note.
(() => {
  const { title, subtitle, slug = "talk", beats, evidence = [], light, css, minutes } = JSON.parse(
    document.getElementById("talk-data").textContent,
  );
  const byId = new Map(beats.map((b) => [b.id, b]));
  const evById = new Map(evidence.map((e) => [e.id, e]));
  let reviewOn = false;
  let tips = null;
  const SPOT_MODES = ["full", "soft", "off"];
  const SPOT_LABELS = { full: "Spotlight: Full", soft: "Spotlight: 50%", off: "Spotlight: Off" };
  let spotMode = "full";
  const effectiveSpot = () => (document.body.classList.contains("bare") ? "full" : spotMode);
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
      li.addEventListener("click", (event) => {
        if (event.target.closest("a")) return;
        if (view === "presenter") {
          hudPreview = null;
          Object.assign(at, { beat: beat.id, click: i + 1 });
          if (deck) go(beat.id, i + 1);
          updatePresenter();
          broadcastState();
        } else if (slides) {
          go(beat.id, i + 1);
        }
      }),
    );
    return list;
  };
  const markNotes = (list, click) =>
    [...list.children].forEach((li, i) => {
      li.className = i + 1 < click ? "said" : i + 1 === click ? "now" : "later";
    });
  const detailLink = (beat) => {
    const a = beatLink(beat);
    if (beat.label && beat.label !== beat.titleText) {
      a.replaceChildren(make("strong", { textContent: beat.label }), " — ", ...[...a.childNodes]);
    }
    return a;
  };
  const detailList = (beat) =>
    beat.downs.length > 0 &&
    make(
      "div",
      { className: "downs" },
      make("h3", { textContent: "Details" }),
      make("ul", {}, ...beat.downs.map((d) => make("li", {}, detailLink(byId.get(d))))),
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
      return { host, show() {}, relight() {}, fit() {} };
    }
    const picture = $(beat.id).querySelector(".picture").cloneNode(true);
    for (const e of picture.querySelectorAll(".dim, .marked")) e.classList.remove("dim", "marked");
    const body = make("div", { className: "beat" });
    if (beat.parent) body.append(line("detour", "Detail of: ", [beatLink(byId.get(beat.parent))]));
    body.append(make("h1", { innerHTML: beat.title }), picture);
    if (beat.downs.length) {
      const MAX_CHIPS = 4;
      const compact = beat.downs.length > 2;
      const shown = beat.downs.slice(0, MAX_CHIPS).map((d) => {
        const target = byId.get(d);
        const link = beatLink(target);
        const full = target.titleText || link.textContent;
        const text = target.label || (compact ? target.id : full);
        link.className = "detour-chip";
        link.dataset.tip = full;
        link.setAttribute("aria-label", text !== full ? `${text} — ${full}` : full);
        link.textContent = text;
        return link;
      });
      const extra = beat.downs.length - shown.length;
      if (extra > 0) {
        const more = make("button", {
          type: "button",
          className: "detour-more",
          textContent: `+${extra} more (/)`,
        });
        more.dataset.tip = "Open Q&A search palette to jump to any detail";
        more.addEventListener("click", (e) => {
          e.preventDefault();
          e.stopPropagation();
          if (document.body.classList.contains("bare")) return;
          tips?.hide();
          openPalette("");
        });
        shown.push(more);
      }
      body.append(line("details", "Details: ", shown));
    }
    root.append(body);
    tips?.watch(root);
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
    const lightOf = (state) => {
      const mode = review ? effectiveSpot() : "full";
      if (mode === "full") return light[state];
      if (mode === "off") return { filter: "none", opacity: "1" };
      // mode === "soft": blur off, dimming contrast halved toward 1.0
      if (state === "future") return { filter: "none", opacity: "0.59" };
      if (state === "past" || state === "dim") return { filter: "none", opacity: "0.84" };
      return light[state];
    };
    const relight = (noTransition = false) => {
      if (last === undefined || !beat.states[last]) return;
      for (const [target, state] of Object.entries(beat.states[last])) {
        for (const part of parts(root, target)) {
          Object.assign(part.style, lightOf(state), noTransition ? { transition: "none" } : { transition: "" });
          part.classList.toggle("marked", state === "marked");
        }
      }
    };
    host._relight = relight;
    return {
      host,
      relight,
      show(click, moving = false) {
        const play = moving && Math.abs(click - last) <= 1; // only a step moves things, not a jump
        for (const [target, state] of Object.entries(beat.states[click])) {
          const look = () => {
            for (const part of parts(root, target)) {
              Object.assign(part.style, lightOf(state), { transition: "" });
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
  // Linear depth-first walk through every leaf (main beats + attached details + clicks).
  const linearNext = () => {
    const idx = slides.findIndex((s) => (s.beat?.id ?? "") === at.beat);
    if (idx < 0) return;
    const cur = slides[idx];
    if (cur.beat && at.click < cur.beat.notes) return go(cur.beat.id, at.click + 1);
    const next = slides[idx + 1];
    if (next) go(next.beat?.id ?? "", 0);
  };
  const linearPrev = () => {
    const idx = slides.findIndex((s) => (s.beat?.id ?? "") === at.beat);
    if (idx < 0) return;
    const cur = slides[idx];
    if (at.click > 0) return go(cur.beat.id, at.click - 1);
    const prev = slides[idx - 1];
    if (prev) go(prev.beat?.id ?? "", prev.beat?.notes ?? 0);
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
  // The next/previous top-level slide, skipping clicks and cut beats.
  const skip = () => {
    const { h } = here();
    const next = slides.find((s) => s.h > h && !s.v && !speaker?.isCut(s.beat));
    if (next) go(next.beat.id);
  };
  const skipPrev = () => {
    const { h } = here();
    const prev = [...slides].reverse().find((s) => s.h < h && !s.v && !speaker?.isCut(s.beat));
    if (prev) go(prev.beat?.id ?? "", 0);
  };
  const popUp = () => {
    const { beat } = here();
    if (beat?.parent) return up();
    if (jumpStack.length) returnJump();
  };
  const back = () => {
    const { beat, h } = here();
    if (at.click > 0) return go(beat.id, at.click - 1);
    if (beat?.parent) return up();
    const last = slides.find((s) => s.h === h - 1 && !s.v);
    if (last) go(last.beat?.id ?? "", last.beat?.notes ?? 0);
  };

  let panelScrollLock = 0;
  let panelScrollRaf = 0;
  let panelScrollTail = 0;
  let panelHeight = 0;
  const panel = ({ fromScroll = false } = {}) => {
    const { beat, h } = here();
    const body = $("ui-panel-body");
    const beatKey = beat?.id ?? "";
    const sameBeat = body.dataset.beat === beatKey && body.querySelector(".notes");
    if (sameBeat && beat) {
      markNotes(body.querySelector(".notes"), at.click);
      if (!fromScroll) {
        panelScrollLock = performance.now() + 260;
        body.querySelector(".notes .now")?.scrollIntoView({ block: "nearest" });
      }
    } else {
      body.dataset.beat = beatKey;
      panelScrollLock = performance.now() + 260;
      body.scrollTop = 0;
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
    }
    panelHeight = body.clientHeight;
    const mains = slides.filter((s) => !s.v).length;
    $("ui-step").textContent = beat?.parent ? "detail" : `${h + 1} / ${mains}`;
    $("ui-back").disabled = !h && !at.click;
    $("ui-forward").disabled = !beat?.parent && h === mains - 1 && at.click === beat.notes;
  };
  let scrollDriven = false;
  const syncPanelScroll = () => {
    if (view !== "slides" || document.body.classList.contains("bare")) return;
    const body = $("ui-panel-body");
    if (body.clientHeight !== panelHeight) {
      panelHeight = body.clientHeight;
      return;
    }
    if (body.scrollHeight <= body.clientHeight + 4) return;
    const items = [...body.querySelectorAll(".notes > li")];
    if (!items.length || !at.beat) return;
    const box = body.getBoundingClientRect();
    let targetIdx = -1;
    for (let i = 0; i < items.length; i++) {
      const r = items[i].getBoundingClientRect();
      if (r.top < box.bottom - 4 && r.bottom > box.top + 4) {
        if (r.bottom <= box.bottom + 8 || targetIdx === -1) targetIdx = i;
      }
    }
    if (targetIdx < 0) return;
    const nextClick = targetIdx + 1;
    if (nextClick !== at.click) {
      scrollDriven = true;
      go(at.beat, nextClick);
      scrollDriven = false;
    }
  };
  new ResizeObserver(() => {
    panelHeight = $("ui-panel-body").clientHeight;
    panelScrollLock = performance.now() + 260;
  }).observe($("ui-panel-body"));
  $("ui-panel-body").addEventListener(
    "scroll",
    () => {
      if (view !== "slides" || document.body.classList.contains("bare")) return;
      if (performance.now() < panelScrollLock) return;
      cancelAnimationFrame(panelScrollRaf);
      panelScrollRaf = requestAnimationFrame(syncPanelScroll);
      clearTimeout(panelScrollTail);
      panelScrollTail = setTimeout(syncPanelScroll, 140);
    },
    { passive: true },
  );
  $("ui-panel-body").addEventListener(
    "scrollend",
    () => {
      if (view !== "slides" || document.body.classList.contains("bare")) return;
      if (performance.now() < panelScrollLock) return;
      syncPanelScroll();
    },
    { passive: true },
  );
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
    tips?.hide();
    panel({ fromScroll: scrollDriven });
    speaker?.update();
    updatePresenter?.();
    broadcastState();
    record();
  };

  const moves = {
    32: (event) => (event.shiftKey ? back() : forward()), 34: forward,
    39: (event) => (event.shiftKey ? skip() : forward()),
    33: back, 37: (event) => (event.shiftKey ? skipPrev() : back()),
    40: linearNext, 38: linearPrev,
    221: skip, 219: skipPrev, // ] / [
    8: popUp, 85: popUp, // Backspace / u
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
    if (on) {
      hideEvPop();
      tips?.hide();
      closePalette();
    }
    applyReviewClasses();
    updateReturnPill?.();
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
        title, beats, css, at, delivery, leftAt: (id) => above(byId.get(id)).click, slide: (id) => slide(byId.get(id), { review: false }), beatLink, detailLink, noteList, markNotes,
        detailList, following, go, press, followLink,
        isBlack: () => deck.isPaused(),
        minutes: () => Number(params.get("minutes")) || minutes,
        setMinutes: (value) => setParam("minutes", value === minutes ? null : value),
      });
    if (!win) {
      await show("presenter");
      return hint("This viewer blocked a second window — opened in-tab Presenter HUD (press P to toggle).");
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

  // Pick one consistent deck-wide 2-col split for Reading so the gutter stays
  // aligned as you scroll: minimize forced stacks, then slides whose notes exceed
  // one viewport, then total scroll height. Only genuine outliers fall back to .stack.
  const READABLE = 420; // px; keep 2-col side-by-side on desktop/split-screen, stack only when truly narrow
  const READ_SPLITS = [
    ["minmax(0, 11fr) minmax(0, 9fr)", "1.75rem"], // 55:45
    ["minmax(0, 12fr) minmax(0, 8fr)", "1.75rem"], // 60:40
    ["minmax(0, 13fr) minmax(0, 7fr)", "1.75rem"], // 65:35
    ["minmax(0, 14fr) minmax(0, 6fr)", "1.5rem"],  // 70:30
    ["minmax(0, 18fr) minmax(0, 7fr)", "1.4rem"],  // 72:28
  ];
  const pairs = [...document.querySelectorAll("#ui-read .pair")];
  const isCramped = (pair) => {
    const picture = pair.querySelector(".picture");
    if (!picture || !pair.clientWidth) return false;
    const drawn = picture.querySelector("svg, img");
    return (
      picture.scrollWidth > picture.clientWidth + 1 ||
      (drawn && picture.clientWidth < READABLE)
    );
  };
  let lastReadWidth = 0;
  const settle = (pair) => {
    if (!pair || !pair.clientWidth) return;
    pair.classList.remove("stack");
    pair.classList.toggle("stack", isCramped(pair));
  };
  const settleAll = () => {
    const readEl = $("ui-read");
    if (!readEl || !readEl.clientWidth) return;
    const visible = pairs.filter((p) => p.clientWidth > 0);
    if (!visible.length) return;
    lastReadWidth = readEl.clientWidth;
    for (const p of visible) p.classList.remove("stack");
    let best = READ_SPLITS[2];
    let bestKey = null;
    for (const cand of READ_SPLITS) {
      readEl.style.setProperty("--read-cols", cand[0]);
      readEl.style.setProperty("--read-gap", cand[1]);
      let cramped = 0;
      let tallNotes = 0;
      let totalH = 0;
      for (const p of visible) {
        if (isCramped(p)) cramped++;
        const pic = p.querySelector(".picture");
        const notes = p.querySelector(".notes");
        const ph = pic ? pic.scrollHeight : 0;
        const nh = notes ? notes.scrollHeight : 0;
        if (nh > innerHeight * 0.9 || nh > ph * 1.45 + 120) tallNotes++;
        totalH += Math.max(ph, nh);
      }
      const key = [cramped, tallNotes, Math.round(totalH)];
      if (
        !bestKey ||
        key[0] < bestKey[0] ||
        (key[0] === bestKey[0] && key[1] < bestKey[1]) ||
        (key[0] === bestKey[0] && key[1] === bestKey[1] && key[2] < bestKey[2])
      ) {
        bestKey = key;
        best = cand;
      }
    }
    readEl.style.setProperty("--read-cols", best[0]);
    readEl.style.setProperty("--read-gap", best[1]);
    for (const p of visible) p.classList.toggle("stack", isCramped(p));
  };
  const fit = new ResizeObserver(() => {
    const readEl = $("ui-read");
    if (readEl && readEl.clientWidth && readEl.clientWidth !== lastReadWidth) {
      settleAll();
    }
  });
  if ($("ui-read")) fit.observe($("ui-read"));
  for (const pair of pairs) {
    const detail = pair.closest("details");
    if (detail) {
      detail.addEventListener("toggle", () => {
        if (detail.open) requestAnimationFrame(() => settle(pair));
      });
    }
  }
  document.fonts?.ready?.then(() => requestAnimationFrame(settleAll));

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
      if (note && beat.poses) {
        const step = beat.poses[notes.indexOf(note) + 1];
        if (step) {
          for (const [id, move] of movers) move(step[id], true);
          for (const [id, move] of magics) move(step[id], true);
        }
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
  const frameInView = (block, focusEl) => {
    if (!block) return;
    const topPad = barBottom() + 12;
    const br = block.getBoundingClientRect();
    const pr = block.querySelector(":scope > .pair")?.getBoundingClientRect() || br;
    const fr = focusEl?.getBoundingClientRect();
    const bot = Math.max(pr.bottom, fr ? fr.bottom : pr.bottom) + 12;
    if (br.top < topPad || bot > innerHeight) {
      window.scrollTo({ top: Math.max(0, scrollY + br.top - topPad), behavior: "instant" });
    }
    if (focusEl) {
      const fr2 = focusEl.getBoundingClientRect();
      if (fr2.bottom > innerHeight || fr2.top < topPad) {
        focusEl.scrollIntoView({ block: "nearest" });
      }
    }
  };
  const stepNote = (by, { includeDetails = false } = {}) => {
    // By default (→ / ←), closed details are passed over; with includeDetails (↓ / ↑),
    // every note including closed details is visited in linear DFS order and opened.
    const inside = placeInView() && place.closest("section.talk details[open]");
    const sibling = (note) => inside && note.closest("details")?.parentNode === inside.parentNode;
    const to = nextOf(
      [...pointAt.keys()],
      by,
      (note) => includeDetails || note.checkVisibility() || sibling(note),
    );
    if (!to) return;
    const detail = to.closest("details");
    if (detail && !detail.open) {
      detail.open = true;
      settle(detail.querySelector(".pair"));
    }
    stepped = true;
    pointAt.get(to)(false);
    to.focus({ preventScroll: true });
    frameInView(to.closest("details, section"), to);
  };
  const mainSections = [...document.querySelectorAll("#ui-read > section.talk")];
  const stepBeat = (by) => {
    const curSec =
      (placeInView() && place.closest("section.talk")) ||
      mainSections.find((s) => s.getBoundingClientRect().bottom > barBottom() + 20) ||
      mainSections[0];
    const idx = mainSections.indexOf(curSec);
    const target = mainSections[idx + by];
    if (!target) return;
    stepped = true;
    const firstNote = target.querySelector(":scope > .pair .notes > li");
    if (firstNote && pointAt.has(firstNote)) {
      pointAt.get(firstNote)(false);
      firstNote.focus({ preventScroll: true });
    }
    frameInView(target, firstNote);
  };
  const readPopUp = () => {
    const inside = placeInView() && place.closest("section.talk details[open]");
    if (inside) {
      const sec = inside.closest("section.talk");
      const note = sec?.querySelector(":scope > .pair .notes > li");
      if (note && pointAt.has(note)) {
        stepped = true;
        pointAt.get(note)(false);
        note.focus({ preventScroll: true });
      }
      frameInView(sec, note);
      return;
    }
    if (jumpStack.length) returnJump();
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
    if (view === "evidence" || view === "presenter") return at;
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
    const isBare = document.body.classList.contains("bare");
    const active = reviewOn && !isBare;
    const mode = effectiveSpot();
    document.body.classList.toggle("review-mode", active);
    document.body.classList.toggle("spot-soft", mode === "soft");
    document.body.classList.toggle("spot-off", mode === "off");
    if (slides) {
      for (const s of slides) {
        s.slide.host.classList.toggle("review-mode", active);
        s.slide.relight(isBare);
      }
    }
    for (const host of document.querySelectorAll("#ui-clicks .slide")) {
      host.classList.toggle("review-mode", active);
      host._relight?.(isBare);
    }
  };

  const setSpotlight = (mode) => {
    spotMode = SPOT_MODES.includes(mode) ? mode : "full";
    const btn = $("ui-spotlight");
    if (btn) {
      btn.dataset.mode = spotMode;
      btn.textContent = SPOT_LABELS[spotMode];
    }
    applyReviewClasses();
    setParam("spotlight", spotMode === "full" ? null : spotMode);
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
          textContent: "No <!-- ref: ... --> citations, .repro.md / .trims.md riders, TBDs, or [?] hypotheses in this deck yet.",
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

  const views = ["read", "slides", "clicks", "evidence", "presenter"];

  // ---- Stage 4B-2: jump stack, Q&A palette, in-tab Presenter HUD & sync ---

  const jumpStack = [];
  const updateReturnPill = () => {
    const pill = $("ui-return");
    if (!pill) return;
    if (!jumpStack.length || document.body.classList.contains("bare")) {
      pill.hidden = true;
      return;
    }
    const top = jumpStack[jumpStack.length - 1];
    const b = byId.get(top.beat);
    const lbl = b ? b.label || b.titleText || b.id : "Opening";
    pill.textContent = `← Back to: ${lbl}`;
    pill.title = "Return to previous slide (Alt+←)";
    pill.hidden = false;
  };
  const pushJump = () => {
    const prev = jumpStack[jumpStack.length - 1];
    if (prev && prev.beat === at.beat && prev.click === at.click && prev.view === view) return;
    jumpStack.push({ beat: at.beat, click: at.click, view });
    if (jumpStack.length > 24) jumpStack.shift();
    updateReturnPill();
  };
  const returnJump = () => {
    const dest = jumpStack.pop();
    updateReturnPill();
    if (!dest) return false;
    hudPreview = null;
    Object.assign(at, { beat: dest.beat, click: dest.click });
    const targetView = dest.view || "slides";
    if (targetView === "slides" && view === "slides" && deck) go(dest.beat, dest.click);
    else if (targetView === "presenter" && view === "presenter") {
      if (deck) go(dest.beat, dest.click);
      updatePresenter();
      broadcastState();
    } else show(targetView);
    return true;
  };
  $("ui-return")?.addEventListener("click", returnJump);

  // Stopword-stripping weighted natural-search ranker (typed now, voice-query-ready)
  const STOPWORDS = new Set([
    "what", "about", "how", "does", "do", "the", "is", "are", "a", "an", "of",
    "for", "to", "in", "on", "with", "and", "or", "work", "show", "me", "tell", "can", "we",
  ]);
  const normText = (s) => (s || "").toLowerCase().replace(/[^\p{L}\p{N}%+.]+/gu, " ").trim();
  const subseq = (q, hay) => {
    if (q.length < 3) return false;
    let qi = 0;
    for (let i = 0; i < hay.length && qi < q.length; i++) if (hay[i] === q[qi]) qi++;
    return qi === q.length;
  };
  const tokenFieldScore = (tok, field, allowSubseq = false) => {
    if (!field) return 0;
    const words = field.split(" ");
    for (const w of words) if (w === tok) return 1.0;
    for (const w of words) if (w.startsWith(tok)) return 0.85;
    if (field.includes(tok)) return 0.65;
    if (allowSubseq && subseq(tok, field)) return 0.4;
    return 0;
  };

  const evRefsByBeat = new Map();
  for (const e of evidence) {
    if (!e.beat) continue;
    const chunk = [e.note, ...(e.locators ?? []), e.resolvedPath, e.run, e.commit, e.detail].filter(Boolean).join(" ");
    evRefsByBeat.set(e.beat, ((evRefsByBeat.get(e.beat) || "") + " " + chunk).trim());
  }
  const searchDocs = [
    ...beats.map((b) => {
      const parent = b.parent ? byId.get(b.parent) : null;
      return {
        kind: b.parent ? "detour" : "slide",
        id: b.id,
        beatId: b.id,
        title: b.titleText || b.id,
        chip: b.chip || b.id,
        sub: parent ? `Detail of ${parent.label || parent.titleText || parent.id}` : `Main slide · ${b.notes} clicks`,
        f1: normText(`${b.chip || ""} ${b.id}`),
        f2: normText(b.titleText),
        f3: normText(`${parent?.titleText || ""} ${parent?.chip || ""} ${evRefsByBeat.get(b.id) || ""}`),
        f4: normText(`${b.notesText || ""} ${b.altText || ""} ${b.tipsText || ""}`),
      };
    }),
    ...evidence.map((e) => {
      const b = e.beat ? byId.get(e.beat) : null;
      const head = e.note || (e.locators ?? []).join("; ") || e.raw || e.id;
      return {
        kind: "evidence",
        id: e.id,
        beatId: e.beat || "",
        title: head,
        chip: e.status || "ref",
        sub: `Evidence (${e.status})${b ? ` · ${b.label || b.titleText || b.id}` : ""}`,
        f1: normText(`${e.id} ${e.target || ""} ${e.status || ""}`),
        f2: normText(`${head} ${(e.locators ?? []).join(" ")}`),
        f3: normText(`${e.resolvedPath || ""} ${e.run || ""} ${e.commit || ""} ${b?.titleText || ""}`),
        f4: normText(`${e.detail || ""} ${e.command || ""}`),
      };
    }),
  ];

  const rankQuery = (raw) => {
    const cleaned = normText(raw);
    if (!cleaned) return searchDocs.slice(0, 12);
    const allTokens = cleaned.split(" ").filter(Boolean);
    const content = allTokens.filter((t) => !STOPWORDS.has(t));
    const tokens = content.length ? content : allTokens;
    const scored = [];
    for (const doc of searchDocs) {
      let total = 0;
      let hits = 0;
      for (const tok of tokens) {
        const best = Math.max(
          4.0 * tokenFieldScore(tok, doc.f1, true),
          3.0 * tokenFieldScore(tok, doc.f2, false),
          2.0 * tokenFieldScore(tok, doc.f3, false),
          1.0 * tokenFieldScore(tok, doc.f4, false),
        );
        if (best > 0) {
          total += best;
          hits++;
        }
      }
      if (hits > 0) {
        const coverage = hits / tokens.length;
        scored.push({ doc, score: total + coverage * 1.5 });
      }
    }
    scored.sort((a, b) => b.score - a.score);
    return scored.slice(0, 14).map((x) => x.doc);
  };

  let palResults = [];
  let palIdx = 0;
  let palOpen = false;
  const renderPalette = () => {
    const list = $("ui-palette-list");
    if (!list) return;
    list.replaceChildren();
    if (!palResults.length) {
      list.append(make("li", { className: "pal-empty", textContent: "No matching slides, detours, or evidence." }));
      return;
    }
    palResults.forEach((doc, i) => {
      const li = make(
        "li",
        { role: "option", className: i === palIdx ? "active" : "" },
        make("span", { className: `pal-badge pal-${doc.kind}`, textContent: doc.kind }),
        make(
          "div",
          { className: "pal-main" },
          make("div", { className: "pal-title", textContent: doc.title }),
          make("div", { className: "pal-sub", textContent: doc.sub }),
        ),
      );
      li.addEventListener("mouseenter", () => {
        palIdx = i;
        for (const [j, node] of [...list.children].entries()) node.classList.toggle("active", j === palIdx);
      });
      li.addEventListener("click", () => commitPalette(doc));
      list.append(li);
    });
  };
  const closePalette = () => {
    palOpen = false;
    if ($("ui-palette")) $("ui-palette").hidden = true;
  };
  const openPalette = (initial = "") => {
    const pal = $("ui-palette");
    const inp = $("ui-palette-input");
    if (!pal || !inp) return;
    palOpen = true;
    pal.hidden = false;
    inp.value = initial;
    palResults = rankQuery(initial);
    palIdx = 0;
    renderPalette();
    inp.focus();
    inp.select();
  };
  const setSearchQuery = (text) => {
    if (!palOpen) openPalette(text);
    else {
      const inp = $("ui-palette-input");
      if (inp) inp.value = text;
      palResults = rankQuery(text);
      palIdx = 0;
      renderPalette();
    }
    return palResults;
  };
  const commitPalette = async (doc) => {
    if (!doc) return;
    closePalette();
    hudPreview = null;
    pushJump();
    if (doc.kind === "evidence") {
      await jumpToEvidence(doc.id);
      return;
    }
    const target = byId.get(doc.beatId);
    const destClick = target?.notes ?? 0;
    if (view === "slides" && deck) {
      go(doc.beatId, destClick);
    } else if (view === "presenter") {
      Object.assign(at, { beat: doc.beatId, click: destClick });
      if (deck) go(at.beat, at.click);
      updatePresenter();
      broadcastState();
    } else {
      Object.assign(at, { beat: doc.beatId, click: destClick });
      await show("slides");
    }
  };
  $("ui-jump")?.addEventListener("click", () => openPalette(""));
  $("ui-palette-close")?.addEventListener("click", closePalette);
  $("ui-palette")?.addEventListener("click", (e) => {
    if (e.target === $("ui-palette")) closePalette();
  });
  $("ui-palette-input")?.addEventListener("input", (e) => {
    palResults = rankQuery(e.target.value);
    palIdx = 0;
    renderPalette();
  });
  $("ui-palette-input")?.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      e.preventDefault();
      closePalette();
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      if (palResults.length) {
        palIdx = (palIdx + 1) % palResults.length;
        renderPalette();
      }
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      if (palResults.length) {
        palIdx = (palIdx - 1 + palResults.length) % palResults.length;
        renderPalette();
      }
    } else if (e.key === "Enter") {
      e.preventDefault();
      commitPalette(palResults[palIdx]);
    } else if (e.key === "Tab" && palResults[palIdx]) {
      e.preventDefault();
      if (!document.body.classList.contains("bare")) previewInPresenter(palResults[palIdx]);
    }
  });

  // Two-tab sync (BroadcastChannel with localStorage fallback on file://)
  const syncKey = `talk-sync:${slug}`;
  let suppressSync = false;
  let lastRemoteTs = 0;
  let hasNavigated = false;
  let bc = null;
  try {
    if (typeof BroadcastChannel !== "undefined") bc = new BroadcastChannel(syncKey);
  } catch {}
  const applyRemote = (msg) => {
    if (!msg) return;
    if (msg.type === "hello") {
      if (hasNavigated && at.beat) broadcastState(true);
      return;
    }
    if (!msg.beat || !byId.has(msg.beat)) return;
    if (msg.ts && msg.ts <= lastRemoteTs) return;
    const b = byId.get(msg.beat);
    const clamped = Math.max(0, Math.min(b.notes, Number(msg.click) || 0));
    if (msg.beat === at.beat && clamped === at.click) return;
    lastRemoteTs = msg.ts || Date.now();
    suppressSync = true;
    try {
      Object.assign(at, { beat: msg.beat, click: clamped });
      if (view === "slides" && deck) go(at.beat, at.click);
      else if (view === "presenter") updatePresenter();
    } finally {
      suppressSync = false;
    }
  };
  if (bc) bc.onmessage = (ev) => applyRemote(ev.data);
  addEventListener("storage", (ev) => {
    if (ev.key !== syncKey || !ev.newValue) return;
    try {
      applyRemote(JSON.parse(ev.newValue));
    } catch {}
  });
  const broadcastState = (force = false) => {
    if (suppressSync || (!force && !hasNavigated) || !at.beat) return;
    const msg = { beat: at.beat, click: at.click, ts: Date.now() };
    try {
      bc?.postMessage(msg);
    } catch {}
    try {
      localStorage.setItem(syncKey, JSON.stringify(msg));
    } catch {}
  };
  try {
    bc?.postMessage({ type: "hello" });
  } catch {}

  // Sandbox-safe In-Tab Presenter HUD (?view=presenter / P toggle)
  let hudBuilt = false;
  let hudAllDetours = false;
  let hudPreview = null;
  let hudShowNow = null;
  let hudShowNext = null;
  let hudRows = [];
  let hudChipsBox = null;
  let hudPreviewBanner = null;
  const previewInPresenter = (doc) => {
    if (!doc || !doc.beatId) return;
    hudPreview = { beat: doc.beatId, click: byId.get(doc.beatId)?.notes ?? 0, title: doc.title };
    closePalette();
    if (view !== "presenter") show("presenter");
    else updatePresenter();
  };
  const buildPresenter = () => {
    if (hudBuilt) return;
    hudBuilt = true;
    const root = $("ui-presenter");
    root.replaceChildren();
    const stageWrap = make("div", { className: "hud-stage-wrap" });
    const nextWrap = make("div", { className: "hud-next-wrap" });
    const scaleBox = (box) => {
      if (box.firstChild) box.firstChild.style.transform = `scale(${box.clientWidth / 1920})`;
    };
    const ro = new ResizeObserver((es) => es.forEach((e) => scaleBox(e.target)));
    const makeFrame = (box) => {
      const cache = new Map();
      ro.observe(box);
      return (place) => {
        if (!place || !byId.has(place.beat)) {
          box.replaceChildren();
          return;
        }
        if (!cache.has(place.beat)) cache.set(place.beat, slide(byId.get(place.beat), { review: false }));
        const s = cache.get(place.beat);
        if (s.host.parentNode !== box) box.replaceChildren(s.host);
        scaleBox(box);
        s.show(place.click, false);
        s.fit();
      };
    };
    hudShowNow = makeFrame(stageWrap);
    hudShowNext = makeFrame(nextWrap);

    const hudStepBack = () => {
      if (hudAllDetours) return hudLinearPrev();
      hudPreview = null;
      hasNavigated = true;
      const cur = byId.get(at.beat);
      if (cur && at.click > 0) at.click--;
      else if (cur?.parent) {
        const par = byId.get(cur.parent);
        Object.assign(at, { beat: par.id, click: left.get(par.id) ?? par.notes });
      } else {
        const mains = beats.filter((b) => !b.parent);
        const mi = mains.findIndex((b) => b.id === at.beat);
        if (mi > 0) Object.assign(at, { beat: mains[mi - 1].id, click: mains[mi - 1].notes });
      }
      if (deck) go(at.beat, at.click);
      updatePresenter();
      broadcastState();
    };
    const hudStepNext = () => {
      if (hudAllDetours) return hudLinearNext();
      hudPreview = null;
      hasNavigated = true;
      const cur = byId.get(at.beat);
      if (!cur) Object.assign(at, { beat: beats[0]?.id ?? "", click: 0 });
      else if (at.click < cur.notes) at.click++;
      else if (cur.parent) {
        const par = byId.get(cur.parent);
        const saved = left.get(par.id);
        if (saved !== undefined && saved < par.notes) {
          Object.assign(at, { beat: par.id, click: saved + 1 });
        } else {
          const mains = beats.filter((b) => !b.parent);
          const mi = mains.findIndex((b) => b.id === par.id);
          if (mi >= 0 && mi + 1 < mains.length) Object.assign(at, { beat: mains[mi + 1].id, click: 0 });
        }
      } else {
        const mains = beats.filter((b) => !b.parent);
        const mi = mains.findIndex((b) => b.id === at.beat);
        if (mi >= 0 && mi + 1 < mains.length) Object.assign(at, { beat: mains[mi + 1].id, click: 0 });
      }
      if (deck) go(at.beat, at.click);
      updatePresenter();
      broadcastState();
    };
    const hudSkip = (dir) => {
      hudPreview = null;
      hasNavigated = true;
      const cur = byId.get(at.beat);
      const anchorId = cur?.parent || at.beat;
      const mains = beats.filter((b) => !b.parent);
      const mi = mains.findIndex((b) => b.id === anchorId);
      const target = mains[mi + dir];
      if (target) Object.assign(at, { beat: target.id, click: 0 });
      if (deck) go(at.beat, at.click);
      updatePresenter();
      broadcastState();
    };
    const hudPopUp = () => {
      const cur = byId.get(at.beat);
      if (cur?.parent) {
        hudPreview = null;
        const par = byId.get(cur.parent);
        Object.assign(at, { beat: par.id, click: left.get(par.id) ?? par.notes });
        if (deck) go(at.beat, at.click);
        updatePresenter();
        broadcastState();
      } else if (jumpStack.length) {
        returnJump();
      }
    };
    const hudLinearNext = () => {
      hudPreview = null;
      hasNavigated = true;
      const idx = beats.findIndex((b) => b.id === at.beat);
      const cur = idx >= 0 ? beats[idx] : null;
      if (!cur) Object.assign(at, { beat: beats[0]?.id ?? "", click: 0 });
      else if (at.click < cur.notes) at.click++;
      else if (idx + 1 < beats.length) Object.assign(at, { beat: beats[idx + 1].id, click: 0 });
      if (deck) go(at.beat, at.click);
      updatePresenter();
      broadcastState();
    };
    const hudLinearPrev = () => {
      hudPreview = null;
      hasNavigated = true;
      const idx = beats.findIndex((b) => b.id === at.beat);
      const cur = idx >= 0 ? beats[idx] : null;
      if (cur && at.click > 0) at.click--;
      else if (idx > 0) Object.assign(at, { beat: beats[idx - 1].id, click: beats[idx - 1].notes });
      if (deck) go(at.beat, at.click);
      updatePresenter();
      broadcastState();
    };
    const prevBtn = make("button", { type: "button", textContent: "← Back" });
    prevBtn.addEventListener("click", hudStepBack);
    const nextBtn = make("button", { type: "button", textContent: "Next →" });
    nextBtn.addEventListener("click", hudStepNext);
    root._hudNext = hudStepNext;
    root._hudBack = hudStepBack;
    root._hudLinearNext = hudLinearNext;
    root._hudLinearPrev = hudLinearPrev;
    root._hudSkipNext = () => hudSkip(1);
    root._hudSkipPrev = () => hudSkip(-1);
    root._hudPopUp = hudPopUp;
    const jumpBtn = make("button", { type: "button", textContent: "Jump (/)" });
    jumpBtn.addEventListener("click", () => openPalette(""));
    const retBtn = make("button", { type: "button", textContent: "← Return (Alt+←)" });
    retBtn.addEventListener("click", returnJump);
    hudChipsBox = make("div", { className: "hud-chips" });

    hudPreviewBanner = make("div", { className: "hud-preview-banner", hidden: true });
    const left = make(
      "div",
      { className: "hud-left" },
      hudPreviewBanner,
      stageWrap,
      make(
        "div",
        { className: "hud-lower" },
        make("div", { className: "hud-card" }, make("h3", { textContent: "→ Preview" }), nextWrap),
        make(
          "div",
          { className: "hud-card" },
          make("h3", { textContent: "Controls & detours" }),
          make("div", { className: "hud-controls" }, prevBtn, nextBtn, jumpBtn, retBtn),
          make("div", { className: "hud-keys", textContent: "→/← spine · ↓/↑ all · [/] skip slide · ⌫/u up" }),
          hudChipsBox,
        ),
      ),
    );

    const allToggle = make("button", { type: "button", textContent: "All detours" });
    allToggle.setAttribute("aria-pressed", "false");
    allToggle.addEventListener("click", () => {
      hudAllDetours = !hudAllDetours;
      allToggle.setAttribute("aria-pressed", String(hudAllDetours));
      updatePresenter();
    });
    const scriptEl = make("div", { className: "hud-script" });
    hudRows = beats.map((beat) => {
      const sec = make("section", { className: beat.parent ? "down" : "" });
      const a = beat.parent ? detailLink(beat) : beatLink(beat);
      a.addEventListener("click", (ev) => {
        ev.preventDefault();
        ev.stopPropagation();
        hudPreview = null;
        hasNavigated = true;
        pushJump();
        Object.assign(at, { beat: beat.id, click: 0 });
        if (deck) go(at.beat, at.click);
        updatePresenter();
        broadcastState();
      });
      sec.append(make("h4", {}, a), noteList(beat));
      scriptEl.append(sec);
      return { beat, sec };
    });
    const right = make(
      "div",
      { className: "hud-right" },
      make("div", { className: "hud-right-bar" }, make("strong", { textContent: "Presenter Script" }), allToggle),
      scriptEl,
    );
    root.append(left, right);
  };
  function updatePresenter() {
    if (!hudBuilt || view !== "presenter") return;
    if (!at.beat && beats.length) Object.assign(at, { beat: beats[0].id, click: 0 });
    const showing = hudPreview ?? at;
    hudShowNow(showing);
    const curBeat = byId.get(showing.beat);
    const nxt = curBeat && showing.click < curBeat.notes
      ? { beat: showing.beat, click: showing.click + 1 }
      : (() => {
          const idx = beats.findIndex((b) => b.id === showing.beat);
          const m = beats.slice(idx + 1).find((b) => !b.parent);
          return m ? { beat: m.id, click: 0 } : null;
        })();
    hudShowNext(nxt);
    if (hudPreview) {
      const commitBtn = make("button", { type: "button", textContent: "Send to stage (Enter)" });
      commitBtn.addEventListener("click", () => {
        pushJump();
        Object.assign(at, { beat: hudPreview.beat, click: hudPreview.click });
        hudPreview = null;
        if (deck) go(at.beat, at.click);
        updatePresenter();
        broadcastState();
      });
      const cancelBtn = make("button", { type: "button", textContent: "Dismiss" });
      cancelBtn.addEventListener("click", () => {
        hudPreview = null;
        updatePresenter();
      });
      hudPreviewBanner.replaceChildren(
        make("span", { textContent: `Previewing: ${hudPreview.title}` }),
        make("span", {}, commitBtn, " ", cancelBtn),
      );
      hudPreviewBanner.hidden = false;
    } else {
      hudPreviewBanner.hidden = true;
    }
    hudChipsBox.replaceChildren();
    const downs = curBeat?.downs ?? [];
    for (const d of downs) {
      const target = byId.get(d);
      const full = target.titleText || target.id;
      const text = target.label || (downs.length > 2 ? target.id : full);
      const b = make("button", { type: "button", textContent: text });
      b.dataset.tip = full;
      b.setAttribute("aria-label", text !== full ? `${text} — ${full}` : full);
      b.addEventListener("click", () => {
        hudPreview = null;
        if (at.beat === target.parent) left.set(at.beat, at.click);
        pushJump();
        Object.assign(at, { beat: target.id, click: 0 });
        if (deck) go(at.beat, at.click);
        updatePresenter();
        broadcastState();
      });
      hudChipsBox.append(b);
    }
    for (const { beat, sec } of hudRows) {
      const here = beat.id === showing.beat;
      sec.hidden = !beat.priority && !here && !hudAllDetours;
      sec.classList.toggle("here", here);
      markNotes(sec.querySelector(".notes"), here ? showing.click : 0);
    }
    const activeRow = $("ui-presenter").querySelector(".hud-script section.here");
    const activeNote = activeRow?.querySelector(".now") ?? activeRow;
    activeNote?.scrollIntoView({ block: "nearest" });
    if (!hudPreview) record();
    updateReturnPill();
  }

  async function show(to, { restore = false, initial = false } = {}) {
    view = to;
    hideEvPop();
    for (const name of views) {
      $(`ui-${name}`).hidden = name !== to;
      document.querySelector(`#ui-views [data-view="${name}"]`)?.setAttribute("aria-pressed", name === to);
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
      if (!restore) scrollTo(0, 0);
    } else if (to === "clicks") {
      if (!$("ui-clicks").childElementCount) buildClicks();
      const row = document.querySelector(
        `#ui-clicks .frame[data-beat="${at.beat}"][data-click="${at.click}"]`,
      );
      if (!restore) {
        if (at.beat) (at.click ? row : row.parentNode.previousSibling).scrollIntoView();
        else if (!initial) scrollTo(0, 0);
      }
    } else if (to === "evidence") {
      if (!$("ui-evidence").childElementCount) buildEvidence();
      if (!restore && !initial) scrollTo(0, 0);
    } else if (to === "presenter") {
      buildPresenter();
      updatePresenter();
      if (!restore) scrollTo(0, 0);
    } else if (to === "read") {
      settleAll();
      if (!restore) {
        if (at.beat) reveal(at.beat);
        else if (!initial) scrollTo(0, 0);
      }
    }
    settledAt = restore ? -1 : scrollY;
    setParam("view", to === "read" ? null : to);
    if ($("ui-spotlight")) $("ui-spotlight").hidden = to === "evidence" || to === "presenter";
    if ($("ui-review")) {
      const hasBacked = Boolean(document.querySelector("#ui-read [data-ev-backed]"));
      $("ui-review").hidden = !hasBacked || to === "evidence" || to === "presenter";
    }
    updateReturnPill();
    if (!initial) saveState();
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
  $("ui-spotlight")?.addEventListener("click", () => {
    setSpotlight(SPOT_MODES[(SPOT_MODES.indexOf(spotMode) + 1) % SPOT_MODES.length]);
  });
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
    tips?.hide();
    hasNavigated = true;
    pushJump();
    step = "pushState";
    if (view === "slides") go(to.beat);
    else if (view === "presenter") {
      hudPreview = null;
      Object.assign(at, to);
      if (deck) go(at.beat, at.click);
      updatePresenter();
      broadcastState();
    } else {
      Object.assign(at, to);
      show(view);
    }
    step = "replaceState";
  }
  document.addEventListener("click", followLink);
  // Capture-phase Escape closes palette even if focus left the input (prevents Reveal overview)
  document.addEventListener(
    "keydown",
    (event) => {
      if (palOpen && event.key === "Escape") {
        event.preventDefault();
        event.stopPropagation();
        closePalette();
      }
    },
    true,
  );
  // Global Stage 4B-2 shortcuts: `/` or Cmd/Ctrl+K (Q&A palette), Alt+← (return), P (Presenter HUD)
  document.addEventListener("keydown", (event) => {
    const inInput = event.target?.matches?.("input, textarea, [contenteditable]");
    const isBare = document.body.classList.contains("bare");
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
      if (isBare) return;
      event.preventDefault();
      if (palOpen) closePalette();
      else openPalette("");
      return;
    }
    if (event.altKey && event.key === "ArrowLeft") {
      if (jumpStack.length && returnJump()) event.preventDefault();
      return;
    }
    if (inInput || palOpen || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.key === "/") {
      if (isBare) return;
      event.preventDefault();
      openPalette("");
      return;
    }
    if (event.key.toLowerCase() === "p" && !isBare) {
      event.preventDefault();
      if (view === "read") Object.assign(at, scrolledTo());
      show(view === "presenter" ? "slides" : "presenter");
      return;
    }
    if (view === "presenter") {
      const pres = $("ui-presenter");
      if (event.key === "Enter" && hudPreview) {
        event.preventDefault();
        pushJump();
        hasNavigated = true;
        Object.assign(at, { beat: hudPreview.beat, click: hudPreview.click });
        hudPreview = null;
        if (deck) go(at.beat, at.click);
        updatePresenter();
        broadcastState();
      } else if (event.key === "ArrowRight" && event.shiftKey) {
        event.preventDefault();
        pres?._hudSkipNext?.();
      } else if (event.key === "ArrowLeft" && event.shiftKey) {
        event.preventDefault();
        pres?._hudSkipPrev?.();
      } else if (event.key === "ArrowRight" || event.key === "PageDown" || (event.key === " " && !event.shiftKey)) {
        event.preventDefault();
        pres?._hudNext?.();
      } else if (event.key === "ArrowLeft" || event.key === "PageUp" || (event.key === " " && event.shiftKey)) {
        event.preventDefault();
        pres?._hudBack?.();
      } else if (event.key === "ArrowDown") {
        event.preventDefault();
        pres?._hudLinearNext?.();
      } else if (event.key === "ArrowUp") {
        event.preventDefault();
        pres?._hudLinearPrev?.();
      } else if (event.key === "]") {
        event.preventDefault();
        pres?._hudSkipNext?.();
      } else if (event.key === "[") {
        event.preventDefault();
        pres?._hudSkipPrev?.();
      } else if (event.key === "Backspace" || event.key.toLowerCase() === "u") {
        event.preventDefault();
        pres?._hudPopUp?.();
      }
    }
  });
  document.addEventListener("keydown", (event) => {
    if (view !== "read" || palOpen || event.target?.matches?.("input, textarea, [contenteditable]") || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.key === "Tab") {
      // Someone tabbing through the bar or the links goes on as in any page.
      const from = document.activeElement;
      if (!from.matches("body, #ui-read .notes > li, #ui-read summary")) return;
      if (from.parentNode.open && from.parentNode.querySelector("a")) return; // its links come next
      if (!stepDetail(event.shiftKey ? -1 : 1)) return;
    } else if (event.key === "ArrowRight" && event.shiftKey) stepBeat(1);
    else if (event.key === "ArrowLeft" && event.shiftKey) stepBeat(-1);
    else if (event.shiftKey) return;
    else if (event.key === "ArrowRight") stepNote(1);
    else if (event.key === "ArrowLeft") stepNote(-1);
    else if (event.key === "ArrowDown") stepNote(1, { includeDetails: true });
    else if (event.key === "ArrowUp") stepNote(-1, { includeDetails: true });
    else if (event.key === "]") stepBeat(1);
    else if (event.key === "[") stepBeat(-1);
    else if (event.key === "Backspace" || event.key.toLowerCase() === "u") readPopUp();
    else if (event.key === "Escape") pin(null);
    else return (stepped = false); // it may scroll, and the mouse then points again
    event.preventDefault();
  });
  document.addEventListener("keydown", (event) => {
    if (view !== "slides" || palOpen || event.target?.matches?.("input, textarea, [contenteditable]") || event.ctrlKey || event.metaKey || event.altKey) return;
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
  tips = watchTips(document);

  // ---- reload-safe state persistence ---------------------------------------
  const STATE_KEY = `talk-state:${slug}`;
  const readSaved = () => {
    try {
      const raw = sessionStorage.getItem(STATE_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  };
  const readAnchor = () => {
    if (view !== "read" || window.scrollY <= 0) return null;
    const nodes = document.querySelectorAll("#ui-read section.talk[id], #ui-read details[id]");
    let picked = null;
    for (const el of nodes) {
      const r = el.getBoundingClientRect();
      if (r.height <= 0 || r.bottom <= 48) continue;
      if (r.top <= 64) picked = { id: el.id, top: Math.round(r.top) };
      else if (!picked) return { id: el.id, top: Math.round(r.top) };
    }
    return picked;
  };
  let saveTimer = null;
  const saveState = () => {
    if (alone) return;
    try {
      const open = [...document.querySelectorAll("#ui-read details[open]")]
        .map((d) => d.id || (d.classList.contains("contents") ? "__contents__" : ""))
        .filter(Boolean);
      const state = {
        view,
        hash: location.hash,
        beat: at.beat,
        click: at.click,
        open,
        scrollY: Math.round(window.scrollY),
        anchor: readAnchor(),
        panelScroll: Math.round($("ui-panel-body")?.scrollTop ?? 0),
        review: reviewOn,
        spotlight: spotMode,
      };
      sessionStorage.setItem(STATE_KEY, JSON.stringify(state));
    } catch {}
  };
  const scheduleSave = () => {
    if (alone) return;
    clearTimeout(saveTimer);
    saveTimer = setTimeout(saveState, 150);
  };
  addEventListener("scroll", scheduleSave, { passive: true });
  $("ui-panel-body")?.addEventListener("scroll", scheduleSave, { passive: true });
  for (const det of document.querySelectorAll("#ui-read details")) {
    det.addEventListener("toggle", scheduleSave);
  }
  addEventListener("pagehide", saveState);
  addEventListener("beforeunload", saveState);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") saveState();
  });

  const navType = performance.getEntriesByType?.("navigation")?.[0]?.type ?? "";
  const isReload = navType === "reload" || navType === "back_forward";
  const hashTarget = parse(location.hash);
  const explicitHash = Boolean(location.hash && hashTarget.beat);
  const explicitView = params.get("view");
  const hasExplicitView = Boolean(explicitView && views.includes(explicitView));
  const saved = alone ? null : readSaved();
  const hashOverridesSaved =
    explicitHash && (!saved || !isReload || saved.hash !== location.hash);
  const canRestore = Boolean(saved && !hashOverridesSaved);

  if (canRestore && Array.isArray(saved.open)) {
    const wantOpen = new Set(saved.open);
    for (const det of document.querySelectorAll("#ui-read details")) {
      const key = det.id || (det.classList.contains("contents") ? "__contents__" : "");
      if (key) det.open = wantOpen.has(key);
    }
  }

  Object.assign(at, hashTarget);
  if (canRestore && !explicitHash && saved.beat && byId.has(saved.beat)) {
    const maxClick = byId.get(saved.beat).notes;
    const clampedClick = Math.min(Math.max(0, Number(saved.click) || 0), maxClick);
    Object.assign(at, { beat: saved.beat, click: clampedClick });
  }
  document.body.classList.toggle("nav-off", params.get("nav") === "off");
  bare(alone);
  if (params.get("review") === "on") setReview(true);
  else if (canRestore && typeof saved.review === "boolean") setReview(saved.review);
  if (SPOT_MODES.includes(params.get("spotlight"))) setSpotlight(params.get("spotlight"));
  else if (canRestore && SPOT_MODES.includes(saved.spotlight)) setSpotlight(saved.spotlight);

  const initialView = hasExplicitView
    ? explicitView
    : canRestore && views.includes(saved.view)
      ? saved.view
      : "read";
  const canRestoreScroll = canRestore && initialView === saved.view;

  const applyScrollRestore = () => {
    if (!canRestoreScroll) return;
    if (view === "read") {
      settleAll();
      let targetY = Number(saved.scrollY) || 0;
      if (saved.anchor?.id) {
        const el = $(saved.anchor.id);
        if (el) {
          const r = el.getBoundingClientRect();
          if (r.height > 0) {
            targetY = Math.max(0, Math.round(r.top + window.scrollY - (Number(saved.anchor.top) || 0)));
          }
        }
      }
      window.scrollTo(0, targetY);
    } else if (view === "slides") {
      const pb = $("ui-panel-body");
      if (pb && saved.panelScroll > 0) pb.scrollTop = saved.panelScroll;
    } else if ((view === "clicks" || view === "evidence") && saved.scrollY > 0) {
      window.scrollTo(0, saved.scrollY);
    }
  };

  let restoreCancelled = false;
  const cancelRestore = () => {
    restoreCancelled = true;
    for (const ev of ["wheel", "touchstart", "pointerdown", "keydown"]) {
      removeEventListener(ev, cancelRestore);
    }
  };
  if (canRestoreScroll) {
    for (const ev of ["wheel", "touchstart", "pointerdown", "keydown"]) {
      addEventListener(ev, cancelRestore, { passive: true, once: true });
    }
  }

  const ready = show(initialView, { restore: canRestoreScroll, initial: true }).then(() => {
    if (!canRestoreScroll || restoreCancelled) return;
    applyScrollRestore();
    if (document.fonts?.ready) {
      document.fonts.ready.then(() => {
        if (restoreCancelled) return;
        requestAnimationFrame(() => {
          if (restoreCancelled) return;
          applyScrollRestore();
          cancelRestore();
        });
      });
    } else {
      cancelRestore();
    }
  });
  window.talk = {
    ready,
    go,
    at,
    show,
    setReview,
    setSpotlight,
    openPalette,
    closePalette,
    setSearchQuery,
    rankQuery,
    returnJump,
    jumpStack,
    speaker: () => speaker,
  }; // for `talk shots`, tests, and future voice companion
})();
