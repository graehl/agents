// Browser check of the folds program_view.js builds: usage
//   node program_view_browser.mjs <index.html> <dir whose node_modules has @playwright/test>
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [input, playwrightFrom] = process.argv.slice(2);
const require = createRequire(resolve(playwrightFrom, "package.json"));
const { chromium } = require("@playwright/test");
const browser = await chromium.launch({ headless: true });
try {
	const page = await browser.newPage({
		viewport: { width: 1200, height: 600 },
	});
	const errors = [];
	page.on("pageerror", (error) => errors.push(error.message));
	await page.goto(pathToFileURL(resolve(input)).href);
	const summaries = (
		await page.locator("details.more > summary").allTextContents()
	).map((text) => text.trim());
	// One session is older than the default cutoff: singular, not "1 older sessions".
	assert.ok(
		summaries.includes("1 older session"),
		`no "1 older session" among ${JSON.stringify(summaries)}`,
	);
	// A kind with more rows than the limit shows the limit and folds the rest.
	const kinds = await page.evaluate(() =>
		[...document.querySelectorAll("details.kind")].map((kind) => ({
			rows: kind.querySelectorAll("tr[data-path]").length,
			folded: kind.querySelectorAll("details.more tr[data-path]").length,
			labels: [...kind.querySelectorAll("details.more > summary")].map((s) =>
				s.textContent.trim(),
			),
		})),
	);
	const long = kinds.filter((kind) => kind.folded > 0);
	assert.ok(long.length > 0, `no folded kind in ${JSON.stringify(kinds)}`);
	for (const kind of long) {
		const counted = kind.labels
			.map((label) => Number.parseInt(label, 10))
			.reduce((a, b) => a + b, 0);
		assert.equal(counted, kind.folded, JSON.stringify(kind));
		assert.ok(kind.rows > kind.folded, "a folded kind still shows rows");
	}
	const sessions = page.locator("main details.sessions");
	const projectList = page.locator("#sessions ~ .session-list");
	assert.deepEqual(
		await projectList.locator(":scope > ul code").allTextContents(),
		["current", "yesterda"],
	);
	const more = projectList.getByText("1 more session", { exact: true });
	await more.click();
	assert.ok(await projectList.getByText("third", { exact: true }).isVisible());
	assert.equal(
		await projectList.getByText("old", { exact: true }).isVisible(),
		false,
	);
	const checkboxes = page.locator(".kind-controls input");
	const solo = page.getByRole("checkbox", { name: "Documents", exact: true });
	await solo.uncheck();
	await solo.click({ button: "right" });
	assert.deepEqual(
		await checkboxes.evaluateAll((inputs) =>
			inputs.filter((i) => i.checked).map((i) => i.value),
		),
		["Documents"],
	);
	assert.equal(
		await page
			.locator('details.kind:not([hidden]):not([data-kind="Documents"])')
			.count(),
		0,
	);
	const sessionsBox = page.getByRole("checkbox", {
		name: "Sessions",
		exact: true,
	});
	const sessionParts = page.locator(
		".recent-sessions:visible, .session-count:visible, .project-sessions:visible",
	);
	assert.equal(await sessionParts.count(), 0);
	await sessionsBox.click({ button: "right" });
	assert.ok((await sessionParts.count()) >= 3);
	assert.equal(await page.locator(".program .desc:visible").count(), 0);
	await solo.click({ button: "right" });
	// Alone, a kind leaves program names and its rows; Status brings the rest back.
	const status = page.getByRole("checkbox", { name: "Status", exact: true });
	const statusParts = page.locator(
		".program > .body:visible, .program > summary .chip:visible",
	);
	const shownPrograms = page.locator("details.program");
	assert.equal(await statusParts.count(), 0);
	const withDocuments = await shownPrograms.count();
	assert.ok(await page.locator('[data-kind="Documents"] a:visible').count());
	assert.equal(
		await page.locator("#program-toc .tree a").count(),
		withDocuments,
	);
	await status.check();
	assert.ok((await statusParts.count()) > 0);
	await status.uncheck();
	// A link to a program left out for being empty brings Status back.
	await solo.uncheck();
	assert.equal(await shownPrograms.count(), 0);
	await page.evaluate(() => {
		location.hash = "#program-research-mt";
	});
	await page.locator("#program-research-mt").waitFor();
	assert.ok(await status.isChecked());
	await status.uncheck();
	await solo.check();
	await page.getByRole("checkbox", { name: "Sketches", exact: true }).check();
	assert.equal(await page.locator(".kind-controls :checked").count(), 2);
	await sessionsBox.check();
	await page.getByRole("button", { name: "Flat", exact: true }).click();
	assert.equal(await page.locator(".child-programs").count(), 0);
	assert.equal(
		await page.locator('.segmented [aria-pressed="true"]').allTextContents().then(String),
		"Newest,Flat",
	);
	await page.getByRole("button", { name: "Nested", exact: true }).click();
	assert.ok(await page.locator(".child-programs").count());
	assert.ok(await projectList.getByText("third", { exact: true }).isVisible());
	const box = page.locator("#browser-search");
	const papers = page.getByRole("checkbox", { name: "Papers", exact: true });
	await papers.check();
	const found = async (text) => {
		await box.fill(text);
		return page.locator('[data-kind="Papers"]:not([hidden]) a').allTextContents();
	};
	// A paper is found by title words in any order, its source, and pasted paths.
	for (const text of [
		"paper big",
		"big/index.qmd",
		"~/repo/research/mt/papers/big/index.qmd:12",
		"/x/research/mt/papers/big/sections/_intro.qmd",
	])
		assert.ok((await found(text)).includes("Big paper"), text);
	assert.ok(!(await found("big nosuchword")).includes("Big paper"));
	await box.fill("");
	await papers.uncheck();
	await more.click();
	assert.ok(await sessions.count());
	const openCount = () =>
		sessions.evaluateAll((ds) => ds.filter((d) => d.open).length);
	assert.equal(await openCount(), 0);
	await page
		.getByRole("button", { name: "Expand all items", exact: true })
		.click();
	assert.equal(await openCount(), await sessions.count());
	await page
		.getByRole("button", { name: "Collapse all items", exact: true })
		.click();
	assert.equal(await openCount(), 0);
	assert.equal(await page.locator("details.program[open]").count(), 0);
	// Help appears beside a focused or hovered control, and stays for a bad entry.
	const sinceHelp = page.locator("#since-help");
	const searchHelp = page.locator("#search-help");
	const since = page.locator("#browser-since");
	const blur = async () => {
		await page.evaluate(() => document.activeElement.blur());
		await page.mouse.move(1190, 5);
	};
	await blur();
	await sinceHelp.waitFor({ state: "hidden" });
	await page.locator(".age-row").hover();
	await sinceHelp.waitFor();
	const rail = await page.locator(".browser-rail").boundingBox();
	const panel = await page.locator(".help-panel:visible").boundingBox();
	assert.ok(panel.x >= rail.x + rail.width - 12, "the panel is beside the rail");
	await page.mouse.move(1190, 5);
	await box.focus();
	await searchHelp.waitFor();
	await sinceHelp.waitFor({ state: "hidden" });
	await page.keyboard.press("Escape");
	await searchHelp.waitFor({ state: "hidden" });
	await blur();
	await box.focus();
	await searchHelp.waitFor();
	await page.keyboard.type("big"); // the panel must not cover the results
	await searchHelp.waitFor({ state: "hidden" });
	await box.fill("");
	await since.fill("nonsense");
	await blur();
	await page.locator("#since-date.invalid").waitFor();
	await since.fill("7d");
	await blur();
	await sinceHelp.waitFor({ state: "hidden" });
	// Back and reload return to the view the reader left, though the URL still
	// names a program that view leaves out.
	await page.evaluate(() => {
		location.hash = "#program-research-mt";
	});
	await page.getByRole("button", { name: "A–Z", exact: true }).click();
	await page.getByRole("button", { name: "Flat", exact: true }).click();
	await since.fill("2w");
	await since.press("Enter");
	await solo.click({ button: "right" });
	const program = page.locator("details.program").first();
	const wasOpen = await program.evaluate((d) => d.open);
	await program.locator(":scope > summary h2, :scope > summary").first().click({
		position: { x: 5, y: 5 },
	});
	assert.equal(await program.evaluate((d) => d.open), !wasOpen);
	const view = () =>
		page.evaluate(() => ({
			checked: [...document.querySelectorAll(".kind-controls :checked")].map(
				(i) => i.value,
			),
			shown: [
				...new Set(
					[...document.querySelectorAll("details.kind:not([hidden])")].map(
						(d) => d.dataset.kind,
					),
				),
			],
			pressed: [
				...document.querySelectorAll('.segmented [aria-pressed="true"]'),
			].map((b) => b.textContent),
			since: document.querySelector("#browser-since").value,
			search: document.querySelector("#browser-search").value,
			summary: document.querySelector(".view-status").textContent,
			programs: [...document.querySelectorAll("details.program")].map((d) => [
				d.id,
				d.open,
			]),
			folds: [...document.querySelectorAll("details.more")].map((d) => [
				d.querySelector("summary").textContent,
				d.open,
			]),
		}));
	const settled = () =>
		page.evaluate(() => new Promise((done) => setTimeout(done, 100)));
	const leaveAndReturn = async () => {
		await page.goto("about:blank");
		await page.goBack();
		await settled();
	};
	let left = await view();
	assert.deepEqual(left.checked, ["Documents"]);
	assert.deepEqual(left.shown, ["Documents"]);
	assert.deepEqual(left.pressed, ["A–Z", "Flat"]);
	await leaveAndReturn();
	assert.deepEqual(await view(), left);
	await page.reload();
	await settled();
	assert.deepEqual(await view(), left);
	await box.fill("extra");
	left = await view();
	await leaveAndReturn();
	assert.deepEqual(await view(), left);
	await box.fill("");
	// Following an in-page link starts a new history entry; the view goes along.
	await page.evaluate(() => {
		location.hash = "#sessions";
	});
	await settled();
	left = await view();
	assert.deepEqual(left.checked, ["Documents"]);
	await leaveAndReturn();
	assert.deepEqual(await view(), left);
	// Opened folds, and a program closed after expanding everything.
	await sessionsBox.check();
	await projectList.getByText("2 more sessions", { exact: true }).click();
	left = await view();
	assert.ok(left.folds.some(([, open]) => open));
	assert.ok(left.folds.some(([, open]) => !open));
	await leaveAndReturn();
	assert.deepEqual(await view(), left);
	await page
		.getByRole("button", { name: "Expand all items", exact: true })
		.click();
	await program.evaluate((d) => {
		d.open = false;
	});
	left = await view();
	await leaveAndReturn();
	assert.deepEqual(await view(), left);
	// A program added when the page is made again opens, as on a first visit.
	const [known] = left.programs.find(([, open]) => open);
	const html = readFileSync(input, "utf8");
	writeFileSync(input, html.replaceAll(known, `${known}-added`));
	await page.reload();
	await settled();
	assert.deepEqual(
		(await view()).programs.find(([id]) => id === `${known}-added`),
		[`${known}-added`, true],
	);
	assert.deepEqual(errors, []);
} finally {
	await browser.close();
}
