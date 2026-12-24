// A grid of points seen from above and then from the side. Each point is drawn in order
// of its distance, so that near ones cover far ones.
export const states = { above: { tilt: 90 }, side: { tilt: 14 } };
export const seconds = 1.6;

const points = [];
for (let x = -3; x <= 3; x++) for (let y = -3; y <= 3; y++) points.push([x, y, 2.4 * Math.exp(-((x - 1) ** 2 + y ** 2) / 2)]);

export default ({ tilt }) => {
  const angle = (tilt * Math.PI) / 180;
  const dots = points
    .map(([x, y, z]) => ({
      left: 800 + 150 * x + 40 * y * Math.cos(angle),
      top: 330 - 88 * (y * Math.sin(angle) + z * Math.cos(angle)),
      far: y * Math.cos(angle) - z * Math.sin(angle),
      z,
    }))
    .sort((a, b) => b.far - a.far)
    .map(({ left, top, z }) => {
      const tone = z > 1 ? "var(--wrong)" : "var(--focus)";
      return `<circle cx="${left.toFixed(1)}" cy="${top.toFixed(1)}" r="15" stroke="#fff" stroke-width="3" fill="${tone}"/>`;
    });
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 660"><g id="points">${dots.join("")}</g></svg>`;
};
