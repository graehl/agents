// Scale each 1920x1080 slide canvas to its 16:9 frame and open detour panels on jump.
const fit = (frame) => {
  const canvas = frame.firstElementChild;
  if (canvas) canvas.style.transform = `scale(${frame.clientWidth / 1920})`;
};
const ro = new ResizeObserver((entries) => {
  for (const entry of entries) fit(entry.target);
});
for (const frame of document.querySelectorAll(".slide-frame")) {
  fit(frame);
  ro.observe(frame);
}
const openHash = (hash) => {
  const target = hash && document.getElementById(hash.slice(1));
  if (target && target.tagName === "DETAILS") {
    target.open = true;
    for (const frame of target.querySelectorAll(".slide-frame")) fit(frame);
  }
};
addEventListener("hashchange", () => openHash(location.hash));
openHash(location.hash);
document.addEventListener("click", (event) => {
  const link = event.target.closest('a[href^="#"]');
  if (link) openHash(link.getAttribute("href"));
});
for (const details of document.querySelectorAll("details.down")) {
  details.addEventListener("toggle", () => {
    if (details.open) {
      for (const frame of details.querySelectorAll(".slide-frame")) fit(frame);
    }
  });
}
