// Point at (or tap) a note to dim everything it is not about. Nothing moves,
// and the page reads the same without this script.
for (const pair of document.querySelectorAll(".pair")) {
  const notes = [...pair.querySelectorAll(".notes li")];
  const targets = (note) =>
    note.dataset.at.split(" ").filter(Boolean).map((id) => document.getElementById(id));
  const all = [...new Set(notes.flatMap(targets))];
  let pinned = null;
  const show = (note) => {
    const lit = note ? targets(note) : [];
    for (const other of notes) other.classList.toggle("lit", other === note && lit.length > 0);
    for (const item of all) {
      const on = lit.some((x) => x === item || x.contains(item) || item.contains(x));
      item.classList.toggle("dim", lit.length > 0 && !on);
    }
  };
  for (const note of notes) {
    note.addEventListener("pointerenter", () => { if (!pinned) show(note); });
    note.addEventListener("pointerleave", () => { if (!pinned) show(null); });
    note.addEventListener("click", () => {
      if (!targets(note).length) {
        if (pinned) { pinned = null; show(null); }
        return;
      }
      pinned = pinned === note ? null : note;
      show(pinned);
    });
  }
}
// A link to a detour opens it (even on repeat click when the hash is unchanged).
const open = (hash) => {
  const item = hash && document.getElementById(hash.slice(1));
  if (item && item.tagName === "DETAILS") item.open = true;
};
addEventListener("hashchange", () => open(location.hash));
open(location.hash);
document.addEventListener("click", (event) => {
  const link = event.target.closest('a[href^="#"]');
  if (link) open(link.getAttribute("href"));
});
