/**
 * Turns the cards of the lookup board. Every phase of the turn is one picture of
 * all cells, so a cell shows its own phase by drawing its own rectangle.
 */
const COLS = 4;
const ROWS = 6;
const FRAME = 38;
const STAGGER = 62;
/* The run holds its breath on the card that needs a person. */
const PAUSE = 420;

export function initLookup(root) {
	if (!root) return;
	const canvas = root.querySelector("[data-cards]");
	const button = root.querySelector("[data-run]");
	const report = root.querySelector("[data-report]");
	const context = canvas.getContext("2d");
	const lead = Number(root.dataset.lead);
	const last = Number(root.dataset.phases) - 1;
	const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
	let loading = null;
	let turned = false;
	let busy = false;

	const load = () =>
		(loading ??= Promise.all(
			Array.from({ length: last + 1 }, async (_, i) => {
				const image = new Image();
				image.src = `/machine/board/cards-${i}.webp`;
				await image.decode();
				return image;
			}),
		).catch((error) => {
			loading = null;
			throw error;
		}));

	new IntersectionObserver(
		([entry], observer) => {
			if (!entry.isIntersecting) return;
			observer.disconnect();
			load().catch(() => {});
		},
		{ rootMargin: "500px" },
	).observe(root);

	function draw(phases, phaseOf) {
		const { width, height } = canvas;
		for (let i = 0; i < COLS * ROWS; i++) {
			const x = Math.round(((i % COLS) * width) / COLS);
			const y = Math.round((Math.floor(i / COLS) * height) / ROWS);
			const w = Math.round((((i % COLS) + 1) * width) / COLS) - x;
			const h = Math.round(((Math.floor(i / COLS) + 1) * height) / ROWS) - y;
			context.drawImage(phases[phaseOf(i)], x, y, w, h, x, y, w, h);
		}
	}

	/** Clearing the board is one quick movement; the search itself goes card by card. */
	function turn(phases, back) {
		const begins = (i) => (back ? (i % COLS) * 25 : i * STAGGER + (i > lead ? PAUSE : 0));
		const length = begins(COLS * ROWS - 1) + last * FRAME;
		const start = performance.now();
		return new Promise((resolve) => {
			const step = (now) => {
				const t = calm ? length : now - start;
				draw(phases, (i) => {
					const phase = Math.min(last, Math.max(0, Math.floor((t - begins(i)) / FRAME)));
					return back ? last - phase : phase;
				});
				if (t < length) requestAnimationFrame(step);
				else resolve();
			};
			requestAnimationFrame(step);
		});
	}

	button.addEventListener("click", async () => {
		if (busy) return;
		busy = true;
		root.dataset.used = root.dataset.busy = "";
		button.setAttribute("aria-disabled", "true");
		try {
			const phases = await load();
			canvas.width = phases[0].naturalWidth;
			canvas.height = phases[0].naturalHeight;
			report.textContent = "";
			if (turned) await turn(phases, true);
			await turn(phases, false);
			turned = true;
			report.textContent = button.dataset.done;
		} catch {
			/* Pictures did not load: the next press tries again. */
		}
		delete root.dataset.busy;
		button.removeAttribute("aria-disabled");
		busy = false;
	});
}
