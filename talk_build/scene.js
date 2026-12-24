// Draws every position of one scene, for motion.py. Run by `quarto run`, which has Deno.
//
// A scene is a module with a picture for every position and names for some positions:
//   export const states = { flat: { turn: 0 }, turned: { turn: 40 } };
//   export default ({ turn }) => `<svg ...>...</svg>`;
//   export const seconds = 2; // optional
const PER_SECOND = 30;

const refuse = (words) => {
  console.error(words);
  Deno.exit(1);
};
const { default: draw, states, seconds = 0.8 } = await import(new URL(`file://${encodeURI(Deno.args[0])}`));
if (typeof draw !== "function") refuse("export default a function that returns an SVG");
const names = Object.keys(states ?? {});
if (!names.length) refuse("export const states = {name: {parameter: number}}");
if (!(seconds > 0 && seconds <= 5)) refuse("seconds: from 0 to 5");
const keys = JSON.stringify(Object.keys(states[names[0]]).sort());
for (const name of names) {
  if (!Object.values(states[name]).every(Number.isFinite)) refuse(`states: ${name}: use {parameter: number}`);
  if (JSON.stringify(Object.keys(states[name]).sort()) !== keys) refuse(`states: ${name}: every state needs the same parameters`);
}

const between = (from, to, part) =>
  Object.fromEntries(Object.keys(from).map((key) => [key, from[key] + (to[key] - from[key]) * part]));
const each = Math.max(1, Math.round(seconds * PER_SECOND));
const drawings = [draw(states[names[0]])];
if (draw(states[names[0]]) !== drawings[0]) refuse("it must draw the same picture for the same state");
for (let i = 1; i < names.length; i++)
  for (let k = 1; k <= each; k++) drawings.push(draw(between(states[names[i - 1]], states[names[i]], k / each)));
console.log(JSON.stringify({ states: names, stops: names.map((_, i) => i * each), seconds, drawings }));
