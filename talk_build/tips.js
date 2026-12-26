// Tooltips: words marked tip="..." explain themselves when pointed at or tapped.
// One box per document serves every copy of the words, inside slides too, at one size.
const watchTips = (doc) => {
  const box = doc.createElement("div");
  box.className = "tip";
  box.role = "tooltip";
  box.hidden = true;
  doc.body.append(box);
  let shown = null;
  const hide = () => {
    box.hidden = true;
    shown = null;
  };
  const point = (event) => {
    // Inside a slide the document sees only the slide; the path has the words.
    const words = event.composedPath().find((node) => node.dataset?.tip);
    if (words === shown) return;
    if (!words) return hide();
    shown = words;
    box.textContent = words.dataset.tip;
    box.hidden = false;
    const at = words.getBoundingClientRect();
    const room = doc.documentElement;
    const left = Math.min(at.left, room.clientWidth - box.offsetWidth - 8);
    const below = at.bottom + 6;
    const fits = below + box.offsetHeight <= room.clientHeight;
    box.style.left = `${Math.max(8, left)}px`;
    box.style.top = `${fits ? below : Math.max(8, at.top - box.offsetHeight - 6)}px`;
  };
  const watch = (root) => {
    root.addEventListener("focusin", point);
    root.addEventListener("focusout", hide);
  };
  doc.addEventListener("pointermove", point);
  doc.addEventListener("pointerdown", point); // a finger does not move before it taps
  watch(doc);
  doc.addEventListener("scroll", hide, { capture: true, passive: true });
  doc.addEventListener("keydown", hide);
  doc.documentElement.addEventListener("pointerleave", (event) => event.pointerType === "mouse" && hide());
  return { hide, watch };
};
