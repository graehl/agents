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
  // reached has the last click seen on each beat, which credits a detail once left.
  const span = (at, reached) => {
    const here = beats[order.get(at.beat)];
    if (!here) return [0, 0];
    let before = 0;
    let now = 0;
    for (const beat of planned) {
      if (beat === here) {
        before += words(beat, Math.max(0, at.click - 1));
        now = at.click ? beat.words[at.click - 1] : 0;
      } else if (main(beat) === main(here)) before += words(beat, reached.get(beat.id) ?? 0);
      else if (order.get(beat.id) < order.get(here.id)) before += words(beat);
    }
    return [before / total, (before + now) / total];
  };

  // The beats to leave out to win back this share of the plan: the lowest priority
  // first, the nearest first, a slide with its details, and nothing already begun.
  const cuts = (at, reached, over) => {
    const here = beats[order.get(at.beat)];
    const chosen = new Set();
    let saved = 0;
    const ahead = planned.filter((beat) =>
      !here || (main(beat) === main(here)
        ? beat.parent && beat !== here && !reached.has(beat.id)
        : order.get(beat.id) > order.get(here.id)));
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

// Open the window, or return null where the browser refuses one. talk is what talk.js
// lends it: the beats and place, and the functions that draw and move.
const openSpeaker = (talk) => {
  const win = window.open("", "", "popup,width=1240,height=780");
  if (!win) return null;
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
  const rows = talk.beats.map((beat) => {
    const row = doc.createElement("section");
    const label = doc.createElement("small");
    const head = doc.createElement("h2");
    head.append(talk.beatLink(beat), " ", label);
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
      row.hidden = !beat.priority && !here;
      row.classList.toggle("here", here);
      if (details) details.hidden = !here;
      talk.markNotes(row.querySelector(".notes"), here ? talk.at.click : place.passed(beat) ? Infinity : 0);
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

  const reached = new Map();
  const place = {
    span: [0, 0],
    passed: (beat) => {
      const ids = talk.beats.map((b) => b.id);
      const here = talk.beats[ids.indexOf(talk.at.beat)];
      if (!here || beat.id === here.id) return false;
      const family = (beat.parent ?? beat.id) === (here.parent ?? here.id);
      return family ? reached.get(beat.id) === beat.notes : ids.indexOf(beat.id) < ids.indexOf(here.id);
    },
  };
  let started = null; // the clock waits for the first step, not for the window
  let cut = new Set();
  const target = () => talk.minutes() * 60000;
  const onPaceFrom = ([before]) => (started = Date.now() - before * target());

  // Nothing here ticks: the minute and the words change about once a minute.
  const tick = () => {
    const elapsed = started === null ? 0 : (Date.now() - started) / target();
    const [before, after] = place.span;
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
    if (talk.at.beat) onPaceFrom(place.span);
    else started = null;
    reached.clear();
    event.target.blur(); // or Space would press it again
    tick();
  });
  win.setInterval(tick, 5000);

  // ---- moving -------------------------------------------------------------

  let last = null;
  const update = () => {
    const now = `${talk.at.beat}.${talk.at.click}`;
    if (now !== last) {
      if (last !== null && started === null) onPaceFrom(place.span);
      last = now;
      reached.set(talk.at.beat, talk.at.click);
      place.span = pace.span(talk.at, reached);
      showSlides();
      showScript();
    }
    $("black").hidden = !talk.isBlack();
    tick();
  };
  doc.addEventListener("click", talk.followLink);
  win.addEventListener("keydown", (event) => {
    if (event.target.matches?.("input")) return event.key === "Enter" && event.target.blur();
    const reload = event.key === "F5" || ((event.ctrlKey || event.metaKey) && event.key === "r");
    if (reload || (!event.ctrlKey && !event.metaKey && !event.altKey && talk.press(event)))
      event.preventDefault(); // a reload would empty this window
  });
  watchTips(doc);
  addEventListener("pagehide", () => win.close()); // nothing would answer its keys
  update();
  return { win, ready, update, isCut: (beat) => cut.has(beat.id), startedAt: (time) => ((started = time), tick()) };
};
