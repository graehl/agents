// The page around the Slipshow player: speaker notes beside the slide, and jumps
// between a beat and its detours. The player keeps its step number in the address,
// and opens at the step it finds there, so this needs nothing from its internals.
(() => {
  const beats = JSON.parse(document.getElementById("talk-beats").textContent);
  const player = document.getElementById("slipshow__internal_iframe");
  const panel = document.getElementById("talk-notes");
  const toggle = document.getElementById("talk-notes-toggle");
  const step = () => Number(location.hash.slice(1)) || 0;
  let shown = -1;

  const link = (beat, words) =>
    `<a href="#${beat.step}" data-step="${beat.step}">${words}${beat.title}</a>`;
  const draw = () => {
    if (step() === shown) return;
    shown = step();
    const beat = beats.findLast((b) => b.step <= shown);
    if (!beat) {
      panel.innerHTML = "<p>Press the right arrow to start.</p>";
      return;
    }
    const at = shown - beat.step;
    const parent = beat.parent === null ? "" : `<p>${link(beats[beat.parent], "Detail of: ")}</p>`;
    const notes = beat.notes
      .map((n, i) => `<li class="${i + 1 < at ? "said" : i + 1 === at ? "now" : ""}">${n}</li>`)
      .join("");
    const downs = beat.downs.map((d) => `<li>${link(beats[d], "")}</li>`).join("");
    panel.innerHTML =
      `${parent}<h2>${beat.title}</h2><ol>${notes}</ol>` +
      (downs ? `<h3>Details</h3><ul>${downs}</ul>` : "");
    panel.querySelector(".now")?.scrollIntoView({ block: "nearest" });
  };

  // stage.html?notes opens the talk with its notes below the slide, and ?notes=side
  // puts them at the right. Without either, the audience sees only the slide.
  const wanted = () => new URLSearchParams(location.search).get("notes");
  const isOpen = () => wanted() !== null;
  const layout = () => {
    document.body.classList.toggle("notes-side", wanted() === "side");
    document.body.classList.toggle("notes-below", isOpen() && wanted() !== "side");
  };
  const flip = () => {
    history.replaceState(null, "", (isOpen() ? location.pathname : "?notes") + location.hash);
    layout();
  };
  const jump = (event) => {
    const target = event.target.closest?.("[data-step]");
    if (!target) return;
    event.preventDefault();
    event.stopPropagation();
    location.hash = target.dataset.step;
    location.reload();
  };
  const onKey = (event) => {
    if (event.key === "n" && !event.ctrlKey && !event.metaKey && !event.altKey) flip();
  };
  const attach = () => {
    player.contentDocument.addEventListener("click", jump, true);
    player.contentDocument.addEventListener("keydown", onKey);
  };

  toggle.addEventListener("click", () => {
    flip();
    player.focus();
  });
  panel.addEventListener("click", jump);
  document.addEventListener("keydown", onKey);
  player.addEventListener("load", attach);
  if (player.contentDocument?.readyState === "complete") attach();
  layout();
  draw();
  setInterval(draw, 100); // the player changes the address without an event
})();
