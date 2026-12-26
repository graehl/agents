// The speaker's window: the slide on screen, the next click, the script, and the pace.
// The page draws it from its own state, so the two windows cannot disagree.

// Spread the target time over the planned beats by their words. A detail is planned
// only when it has a priority; priority 1 is always said, 3 is the first to be cut.
const talkPace = (beats) => {
  const words = (beat, notes = beat.notes) =>
    beat.words.slice(0, notes).reduce((sum, n) => sum + n, 0);
  const planned = beats.filter((beat) => beat.priority);
  const total = planned.reduce((sum, beat) => sum + words(beat), 0) || 1;
  const main = (beat) => beat.parent ?? beat.id;
  const order = new Map(beats.map((beat, i) => [beat.id, i]));

  // The shares of the plan, 0 to 1, that end before and with the note being said.
  // reached has the furthest click seen on each beat, so going back to answer a question
  // loses nothing. A beat passed without being shown is done with too.
  const span = (at, reached) => {
    const here = order.get(at.beat) ?? -1;
    let done = 0;
    for (const beat of planned) {
      const skipped = order.get(beat.id) < here && main(beat) !== main(beats[here]);
      done += words(beat, reached.get(beat.id) ?? (skipped ? beat.notes : 0));
    }
    const saying = beats[here]?.priority && at.click > 0 && at.click === reached.get(at.beat);
    return [(done - (saying ? beats[here].words[at.click - 1] : 0)) / total, done / total];
  };

  // The beats to leave out to win back this share of the plan: the lowest priority
  // first, the nearest first, a slide with its details, and nothing already begun.
  const cuts = (at, reached, over) => {
    const here = order.get(at.beat) ?? -1;
    const chosen = new Set();
    let saved = 0;
    const ahead = planned.filter((beat) => {
      const own = here >= 0 && beat.parent && main(beat) === main(beats[here]);
      return !reached.has(beat.id) && (own || order.get(beat.id) > here);
    });
    for (const priority of [3, 2])
      for (const beat of ahead) {
        if (saved >= over) return chosen;
        if (beat.priority !== priority || chosen.has(beat.id)) continue;
        for (const gone of ahead)
          if ((gone === beat || gone.parent === beat.id) && !chosen.has(gone.id)) {
            chosen.add(gone.id);
            saved += words(gone) / total;
          }
      }
    return chosen;
  };
  return { span, cuts };
};

const priorityLabel = (beat) =>
  ({ 1: beat.parent ? "planned" : "", 2: "can be cut", 3: "cut first" })[beat.priority] ?? "";

const SPEAKER_WINDOW = `<!doctype html><html lang="en"><head><meta charset="utf-8"></head><body class="speaker">
<section class="screens">
  <div class="frame" id="on-screen"></div>
  <p id="black" role="status" hidden>The audience's screen is black. Press B to show the slide.</p>
  <div class="under">
    <div class="next"><h2>Next click</h2><div class="frame" id="up-next"></div></div>
    <div class="pace">
      <div class="track" title="The bar is how much of the talk is said. The mark is where the clock is."><i id="said"></i><i id="due"></i></div>
      <p><span id="elapsed"></span> of <label><input id="minutes" type="number" min="1" max="600" step="any" aria-label="Minutes to speak for"> min</label></p>
      <p id="drift"></p>
      <p class="foot"><button type="button" id="restart" title="Start the clock again, on pace from this note">Restart clock</button><span id="wall"></span></p>
    </div>
  </div>
</section>
<section class="script" id="script" tabindex="-1" aria-label="Notes"></section>
</body></html>`;

// Fill a newly opened window. talk is what talk.js lends it: the beats and place, the
// functions that draw and move, and the delivery, which outlives a closed window.
const openSpeaker = (win, talk) => {
  const doc = win.document;
  doc.write(SPEAKER_WINDOW);
  doc.close();
  doc.title = `Notes: ${talk.title}`;
  doc.head.append(doc.importNode(document.querySelector("head style"), true));
  const $ = (id) => doc.getElementById(id);
  const pace = talkPace(talk.beats);

  // ---- the two slides -----------------------------------------------------

  const sheet = new win.CSSStyleSheet(); // a sheet works only in the document that made it
  sheet.replaceSync(talk.css);
  const scale = (frame) => {
    if (frame.firstChild) frame.firstChild.style.transform = `scale(${frame.clientWidth / 1920})`;
  };
  const resized = new win.ResizeObserver((entries) => entries.forEach((e) => scale(e.target)));
  const screen = (frame) => {
    const made = new Map();
    resized.observe(frame);
    return (place) => {
      frame.classList.toggle("over", !place);
      if (!place) return frame.replaceChildren();
      if (!made.has(place.beat)) made.set(place.beat, talk.slide(place.beat));
      const slide = made.get(place.beat);
      if (slide.host.parentNode !== frame) {
        frame.replaceChildren(slide.host);
        slide.host.shadowRoot.adoptedStyleSheets = [sheet];
      }
      scale(frame);
      slide.show(place.click);
      slide.fit();
    };
  };
  const showNow = screen($("on-screen"));
  const showNext = screen($("up-next"));
  // A slide fits itself to its words once, so it waits for the face they are set in.
  let lettered = false;
  const showSlides = () => {
    if (!lettered) return;
    showNow(talk.at);
    showNext(talk.following());
  };
  const ready = Promise.allSettled([...doc.fonts].map((face) => face.load())).then(() => {
    lettered = true;
    showSlides();
  });

  // ---- the script ---------------------------------------------------------

  const script = $("script");
  let showAllDetours = false;
  const bar = doc.createElement("div");
  bar.style.cssText = "display:flex;align-items:center;justify-content:space-between;gap:0.5rem;margin-bottom:0.75rem;padding-bottom:0.5rem;border-bottom:1px solid var(--rule);";
  const allBtn = doc.createElement("button");
  allBtn.type = "button";
  allBtn.textContent = "All detours";
  allBtn.setAttribute("aria-pressed", "false");
  allBtn.style.cssText = "padding:0.25rem 0.6rem;border:1px solid var(--rule);border-radius:6px;background:#fff;cursor:pointer;font:inherit;";
  allBtn.addEventListener("click", () => {
    showAllDetours = !showAllDetours;
    allBtn.setAttribute("aria-pressed", String(showAllDetours));
    allBtn.style.background = showAllDetours ? "#e6ebf7" : "#fff";
    allBtn.style.borderColor = showAllDetours ? "var(--focus)" : "var(--rule)";
    allBtn.style.color = showAllDetours ? "var(--focus)" : "inherit";
    allBtn.blur();
    showScript();
  });
  bar.append(allBtn);
  script.append(bar);
  const rows = talk.beats.map((beat) => {
    const row = doc.createElement("section");
    const label = doc.createElement("small");
    const head = doc.createElement("h2");
    head.append(beat.parent && talk.detailLink ? talk.detailLink(beat) : talk.beatLink(beat), " ", label);
    row.append(head, talk.noteList(beat));
    const details = talk.detailList(beat);
    if (details) row.append(details);
    row.classList.toggle("down", Boolean(beat.parent));
    script.append(row);
    return { beat, row, label, details };
  });
  const showScript = () => {
    for (const { beat, row, details } of rows) {
      const here = beat.id === talk.at.beat;
      row.hidden = !beat.priority && !here && !showAllDetours;
      row.classList.toggle("here", here);
      if (details) details.hidden = !here && !showAllDetours;
      talk.markNotes(row.querySelector(".notes"), here ? talk.at.click : passed(beat));
    }
    // Hold the page still while the place moves down it, and turn it before the place
    // runs out of what follows.
    const here = script.querySelector(".here");
    const now = here?.querySelector(".now") ?? here;
    const top = now ? now.offsetTop - script.scrollTop : 0;
    if (!now) script.scrollTo({ top: 0 });
    else if (top < 0 || top > script.clientHeight * 0.55)
      script.scrollTo({ top: now.offsetTop - script.clientHeight * 0.15, behavior: calm ? "auto" : "smooth" });
  };
  const calm = win.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ---- the pace -----------------------------------------------------------

  const { delivery } = talk; // {started, reached}: the clock waits for the first step
  const { reached } = delivery;
  let span = [0, 0];
  const order = new Map(talk.beats.map((beat, i) => [beat.id, i]));
  // Where the notes said on another beat end, between two notes so that none is current.
  const passed = (beat) => {
    if (reached.has(beat.id)) return reached.get(beat.id) + 0.5;
    const here = talk.beats[order.get(talk.at.beat)];
    return here && order.get(beat.id) < order.get(here.id) && !beat.parent ? Infinity : 0;
  };
  const arrive = () => {
    const { beat, click } = talk.at;
    const parent = talk.beats[order.get(beat)]?.parent;
    if (parent && !reached.has(parent)) reached.set(parent, talk.leftAt(beat));
    reached.set(beat, Math.max(click, reached.get(beat) ?? 0));
    span = pace.span(talk.at, reached);
  };
  let cut = new Set();
  const target = () => talk.minutes() * 60000;
  const onPaceFrom = ([before]) => (delivery.started = Date.now() - before * target());

  // Nothing here ticks: the minute and the words change about once a minute.
  const tick = () => {
    const { started } = delivery;
    const elapsed = started === null ? 0 : (Date.now() - started) / target();
    const [before, after] = span;
    const drift = elapsed > after ? elapsed - after : Math.min(0, elapsed - before);
    const minutes = drift * talk.minutes();
    const off = Math.abs(minutes) >= Math.max(0.5, 0.08 * talk.minutes());
    cut = off && drift > 0 ? pace.cuts(talk.at, reached, drift) : new Set();
    $("said").style.width = `${100 * after}%`;
    $("due").style.left = `${100 * Math.min(1, elapsed)}%`;
    $("elapsed").textContent = Math.floor(elapsed * talk.minutes());
    $("drift").textContent =
      started === null
        ? "The clock starts at your first step"
        : off
          ? `About ${Math.max(1, Math.round(Math.abs(minutes)))} min ${drift > 0 ? "behind" : "ahead"}` +
            (cut.size ? "; Shift → passes what is marked to skip" : "")
          : "On pace";
    $("drift").classList.toggle("behind", off && drift > 0);
    $("wall").textContent = new Date().toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
    for (const { beat, row, label } of rows) {
      row.classList.toggle("cut", cut.has(beat.id));
      label.textContent = cut.has(beat.id) ? "skip" : priorityLabel(beat);
    }
  };
  $("minutes").value = talk.minutes();
  $("minutes").addEventListener("change", (event) => {
    const minutes = Number(event.target.value);
    // The time already spoken stands; only what is due by now changes.
    if (minutes > 0) talk.setMinutes(minutes);
    event.target.value = talk.minutes();
    event.target.blur();
    tick();
  });
  $("restart").addEventListener("click", (event) => {
    reached.clear(); // a new run of the talk, from here
    arrive();
    if (talk.at.beat) onPaceFrom(span);
    else delivery.started = null;
    event.target.blur(); // or Space would press it again
    tick();
  });
  win.setInterval(tick, 5000);

  // ---- moving -------------------------------------------------------------

  let last = null;
  const update = () => {
    const now = `${talk.at.beat}.${talk.at.click}`;
    if (now !== last) {
      if (last !== null && delivery.started === null) onPaceFrom(span);
      last = now;
      arrive();
      showSlides();
      showScript();
    }
    $("black").hidden = !talk.isBlack();
    tick();
  };
  doc.addEventListener("click", talk.followLink);
  doc.addEventListener("click", (event) => {
    const a = event.composedPath().find((node) => node.matches?.("a[href]"));
    if (a && !a.getAttribute("href").startsWith("#")) a.target = "_blank"; // or it would replace the notes
  }, true);
  win.addEventListener("keydown", (event) => {
    if (event.target.matches?.("input")) return event.key === "Enter" && event.target.blur();
    if (event.target.matches?.("button") && (event.key === " " || event.key === "Enter")) return;
    const reload = event.key === "F5" || ((event.ctrlKey || event.metaKey) && event.key === "r");
    if (reload || (!event.ctrlKey && !event.metaKey && !event.altKey && talk.press(event)))
      event.preventDefault(); // a reload would empty this window
  });
  watchTips(doc);
  addEventListener("pagehide", () => win.close()); // nothing would answer its keys
  update();
  return { win, ready, update, isCut: (beat) => !win.closed && cut.has(beat.id), startedAt: (time) => ((delivery.started = time), tick()) };
};
