/** Plays the fictional lookup: seats fill by themselves, one asks for a person. */
export function initLookup(root) {
	if (!root) return;
	const seats = [...root.querySelectorAll("[data-seat]")];
	const button = root.querySelector("[data-run]");
	const report = root.querySelector("[data-report]");
	const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
	const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
	let busy = false;

	button.addEventListener("click", async () => {
		if (busy) return;
		if (seats[0].hasAttribute("data-on")) {
			seats.forEach((seat) => seat.removeAttribute("data-on"));
			button.textContent = button.dataset.start;
			report.textContent = button.dataset.idle;
			return;
		}
		busy = true;
		button.setAttribute("aria-disabled", "true");
		for (const seat of seats) {
			seat.setAttribute("data-on", "");
			if (!calm) await pause(seat.dataset.seat === "lead" ? 420 : 75);
		}
		report.textContent = button.dataset.done;
		button.textContent = button.dataset.again;
		button.removeAttribute("aria-disabled");
		busy = false;
	});
}
