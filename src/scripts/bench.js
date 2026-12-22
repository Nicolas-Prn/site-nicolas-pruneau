/**
 * Drives the document sorter.
 *
 * Two clocks run side by side. The line belongs to the hand: the crank (dragged
 * at the angle it was rendered at) or the scroll position moves it. Gravity
 * belongs to nobody: once a sheet reaches its box the peg lets go, and its fall
 * plays to the end whatever the crank does. A ratchet keeps the line from
 * running back past the last sheet it released.
 *
 * Frames are transparent patches over the still, so any of them can be drawn
 * alone and nothing is drawn while the machine is untouched.
 */
const ORIGIN = [1040, 1260];
const SCALE = 0.7;
const DROP_FPS = 40;
/* Frames the line may advance per tick, so sheets fall one after the other. */
const TOP_SPEED = 2.4;

const clamp = (value, low, high) => Math.min(high, Math.max(low, value));
const pad = (value, length) => String(value).padStart(length, "0");

function createFilm(size, scene, onFrame) {
	const reels = new Map();
	const queued = new Set();
	const queue = [];
	let workers = 0;
	const next = async () => {
		const job = queue.shift();
		if (!job) {
			workers--;
			return;
		}
		const [reel, index] = job;
		const image = new Image();
		image.src = `/machine/${size}/${reel}-${pad(index, reel === "line" ? 3 : 2)}.webp`;
		try {
			await image.decode();
			if (!reels.has(reel)) reels.set(reel, new Map());
			reels.get(reel).set(index, image);
			onFrame();
		} catch {
			/* A missing frame is covered by its nearest neighbour. */
		}
		return next();
	};
	const add = (reel, index) => {
		const key = reel + index;
		if (queued.has(key)) return;
		queued.add(key);
		queue.push([reel, index]);
	};
	const work = () => {
		while (workers < 6 && queue.length) {
			workers++;
			next();
		}
	};
	return {
		/** Every frame up to the moment the first sheet lands, then `done`. */
		async prologue(sheet, last) {
			for (let i = 0; i <= scene.drops[sheet].frames; i++) add(`drop-${sheet}`, i);
			for (let i = 0; i <= last; i++) add("line", i);
			const count = queued.size;
			work();
			const loaded = () => [...reels.values()].reduce((sum, frames) => sum + frames.size, 0);
			while (loaded() < count) {
				if (!workers) return false;
				await new Promise((resolve) => setTimeout(resolve, 60));
			}
			return true;
		},
		/** Resting sheets first, then ever finer steps down to one frame out of `stride`. */
		load(stride) {
			scene.drops.forEach((drop, k) => add(`drop-${k}`, drop.frames));
			for (let step = 16; step >= stride; step /= 2) {
				for (let i = 0; i <= scene.lineFrames; i += step) add("line", i);
				scene.drops.forEach((drop, k) => {
					for (let i = 0; i <= drop.frames; i += step) add(`drop-${k}`, i);
				});
			}
			work();
		},
		nearest(reel, index) {
			const frames = reels.get(reel);
			if (!frames) return;
			for (let d = 0; d <= scene.lineFrames; d++) {
				const hit = frames.get(index - d) ?? frames.get(index + d);
				if (hit) return hit;
			}
		},
	};
}

export function initBench(root) {
	if (!root) return;
	const camera = root.querySelector("[data-camera]");
	const canvas = root.querySelector("[data-film]");
	const crank = root.querySelector("[data-crank]");
	const hint = root.querySelector("[data-hint]");
	const sharp = root.querySelector("[data-sharp]");
	const again = root.querySelector("[data-again]");
	const opened = root.querySelector("[data-opened]");
	const title = opened.querySelector("h2");
	const list = opened.querySelector("ol");
	const notes = [...root.querySelectorAll("[data-note]")];
	const rings = [...root.querySelectorAll("[data-ring]")];
	const scene = JSON.parse(root.dataset.scene);
	const { release, drops, blueIndex, lineFrames, degreesPerFrame } = scene;
	const order = release.map((_, k) => k).sort((a, b) => release[a] - release[b]);
	const context = canvas.getContext("2d");
	const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
	const beside = matchMedia("(min-width: 900px)");
	const connection = navigator.connection ?? {};
	const frugal = connection.saveData || /2g/.test(connection.effectiveType ?? "");
	const light = frugal || connection.effectiveType === "3g";

	let goal = 0;
	let line = 0;
	let spin = 0;
	let dragging = false;
	let play = null;
	let floor = 0;
	let letGo = new Map();
	let drawn = "";
	let ticking = false;
	let active = -1;
	let touched = false;

	root.dataset.live = "";

	const film = createFilm(innerWidth < 900 || light ? "m" : "l", scene, () => {
		drawn = "";
		request();
	});

	const box = ([x0, y0, x1, y1]) => [(x0 - ORIGIN[0]) * SCALE, (y0 - ORIGIN[1]) * SCALE, (x1 - x0) * SCALE, (y1 - y0) * SCALE];

	function describe() {
		/* The invitation stays up while the machine shows what it does. */
		if (!touched) return;
		hint.hidden = letGo.size > 0;
		again.hidden = letGo.size < drops.length;
		const aside = letGo.has(blueIndex);
		const filed = letGo.size - (aside ? 1 : 0);
		if (Number(crank.getAttribute("aria-valuenow")) === letGo.size) return;
		const plural = filed > 1 ? "s" : "";
		const text = filed ? `${filed} document${plural} classé${plural}` : "Aucun document classé";
		crank.setAttribute("aria-valuenow", String(letGo.size));
		crank.setAttribute("aria-valuetext", aside ? `${text}, la feuille bleue est pour vous` : text);
	}

	/** Lets go of every sheet the line has carried over its box. Returns whether one is still falling. */
	function fall(now) {
		let moving = false;
		for (const k of order) {
			if (!letGo.has(k) && line >= release[k]) {
				letGo.set(k, { start: now, frame: 0 });
				floor = release[k];
			}
			const sheet = letGo.get(k);
			if (!sheet) continue;
			sheet.frame = calm ? drops[k].frames : Math.min(drops[k].frames, Math.floor(((now - sheet.start) / 1000) * DROP_FPS));
			if (sheet.frame < drops[k].frames) moving = true;
		}
		return moving;
	}

	function draw() {
		const index = Math.round(line);
		const key = `${index}|${order.map((k) => letGo.get(k)?.frame ?? "").join()}`;
		if (key === drawn) return;
		drawn = key;
		context.clearRect(0, 0, canvas.width, canvas.height);
		describe();
		if (index > 0) {
			const image = film.nearest("line", index);
			if (image) context.drawImage(image, 0, 0, canvas.width, canvas.height);
		}
		for (const k of order) {
			const sheet = letGo.get(k);
			const image = sheet && film.nearest(`drop-${k}`, sheet.frame);
			if (image) context.drawImage(image, ...box(drops[k].rect));
		}
	}

	function tick(now) {
		ticking = false;
		if (play) {
			const t = clamp((now - play.start) / play.duration, 0, 1);
			goal = Math.max(goal, play.from + (play.to - play.from) * (t < 0.5 ? 2 * t * t : 1 - (2 - 2 * t) ** 2 / 2));
			if (t === 1) play = null;
		} else if (!dragging && Math.abs(spin) > 0.02) {
			goal += spin;
			spin *= 0.95;
		} else if (!dragging) spin = 0;
		goal = clamp(goal, floor, lineFrames);

		const step = (goal - line) * (dragging || play ? 1 : 0.22);
		line += calm ? goal - line : clamp(step, -TOP_SPEED, TOP_SPEED);
		if (Math.abs(goal - line) < 0.05) line = goal;
		const falling = fall(now);
		draw();
		const settled = line === lineFrames && !falling;
		sharp.toggleAttribute("data-on", settled && active >= 0 && sharp.complete && sharp.naturalWidth > 0);
		rings.forEach((ring, i) => ring.toggleAttribute("data-on", settled && i === active));
		if (falling || spin || play || line !== goal) request();
	}

	function request() {
		if (ticking) return;
		ticking = true;
		requestAnimationFrame(tick);
	}

	/**
	 * Points the camera at the part being explained. SUBJECTS are windows on the
	 * virtual image, chosen so that each part has empty wall next to it; `note` is
	 * where its text goes. On a phone the note takes the top of the screen instead.
	 */
	const SUBJECTS = [
		{ centre: scene.hub, radius: 150, view: [1270, 1400], note: [1635, 1715, 640] },
		{ centre: scene.lens, radius: 108, view: [1310, 1300], note: [1612, 1690, 650] },
		{ centre: scene.blue, radius: 172, view: [1595, 1400], note: [1625, 1715, 610] },
	];
	const VIEW = [1010, 690];

	function frame() {
		if (active < 0) {
			camera.style.transform = "";
			return;
		}
		const s = camera.offsetWidth / 3400;
		const [vw, vh] = [innerWidth, innerHeight];
		const { centre, radius, view, note } = SUBJECTS[active];
		let k, x, y;
		if (beside.matches) {
			k = Math.max(s, Math.min((vw * 0.95) / VIEW[0], (vh * 0.94) / VIEW[1], 1.5));
			x = vw / 2 - (view[0] + VIEW[0] / 2) * k;
			y = vh / 2 - (view[1] + VIEW[1] / 2) * k;
		} else {
			const top = list.offsetHeight;
			k = Math.max(s, Math.min(vw * 0.62, (vh - top) * 0.66) / (2 * radius));
			x = vw / 2 - centre[0] * k;
			y = top + (vh - top) * 0.48 - centre[1] * k;
		}
		x = clamp(x, vw - 3400 * k, 0);
		y = clamp(y, vh - 2600 * k, 0);
		camera.style.transform = `translate(${x - camera.offsetLeft}px, ${y - camera.offsetTop}px) scale(${k / s})`;
		camera.style.setProperty("--zoom", k / s);
		if (!beside.matches) return;
		const item = notes[active].style;
		item.setProperty("--k", k);
		item.setProperty("--left", `${x + note[0] * k}px`);
		item.setProperty("--bottom", `${vh - (y + note[1] * k)}px`);
		item.setProperty("--width", `${note[2] * k}px`);
	}

	function readScroll() {
		const view = innerHeight;
		const y = -root.getBoundingClientRect().top;
		const from = opened.offsetTop + opened.offsetParent.offsetTop;
		const run = clamp((y - view * 0.15) / (from - view * 0.5), 0, 1) * lineFrames;
		if (run > 0) touched = true;
		if (run > goal && !dragging) {
			goal = calm ? lineFrames : run;
			if (play && run > play.to) play = null;
		}
		const inside = (y - from) / view;
		const before = active;
		const beat = inside < -0.12 ? -2 : inside < 0.5 ? -1 : Math.min(notes.length - 1, Math.floor((inside - 0.5) / 0.55));
		active = Math.max(-1, beat);
		title.toggleAttribute("data-on", beat === -1);
		root.toggleAttribute("data-near", active >= 0);
		notes.forEach((note, i) => note.toggleAttribute("data-on", i === active));
		if (active !== before) frame();
		request();
	}

	const angle = (event) => {
		const area = crank.getBoundingClientRect();
		return (Math.atan2(event.clientY - area.top - area.height / 2, event.clientX - area.left - area.width / 2) * 180) / Math.PI;
	};

	function playTo(to) {
		spin = 0;
		play = { from: line, to, start: performance.now(), duration: calm ? 1 : 400 + Math.abs(to - line) * 44 };
		request();
	}

	/** Puts the pile back, with a short fade since sheets cannot fall upwards. */
	function restart(then) {
		canvas.style.opacity = "0";
		setTimeout(() => {
			goal = line = spin = floor = 0;
			play = null;
			letGo = new Map();
			drawn = "";
			draw();
			canvas.style.opacity = "";
			then?.();
		}, calm ? 0 : 230);
	}

	const run = () => (line >= lineFrames ? restart(() => playTo(lineFrames)) : playTo(lineFrames));

	let last = 0;
	let travelled = 0;
	crank.addEventListener("pointerdown", (event) => {
		if (event.button) return;
		crank.setPointerCapture(event.pointerId);
		touched = dragging = true;
		play = null;
		spin = 0;
		travelled = 0;
		goal = line;
		last = angle(event);
	});
	crank.addEventListener("pointermove", (event) => {
		if (!dragging) return;
		const now = angle(event);
		const delta = ((now - last + 540) % 360) - 180;
		last = now;
		travelled += Math.abs(delta);
		spin = clamp(delta / degreesPerFrame, -2, 2);
		goal = clamp(goal + delta / degreesPerFrame, floor, lineFrames);
		request();
	});
	const letCrankGo = (event) => {
		if (!dragging) return;
		dragging = false;
		/* A plain press runs the machine for whoever does not drag. */
		if (event.type === "pointerup" && travelled < 4) run();
		request();
	};
	crank.addEventListener("pointerup", letCrankGo);
	crank.addEventListener("pointercancel", letCrankGo);
	crank.addEventListener("keydown", (event) => {
		if (event.key !== "Tab") touched = true;
		if (event.key === "Enter" || event.key === " ") run();
		else if (event.key === "Home") restart();
		else if (event.key === "End") playTo(lineFrames);
		else if (event.key === "ArrowRight" || event.key === "ArrowUp") playTo(Math.min(lineFrames, line + 12));
		else return;
		event.preventDefault();
	});
	again.addEventListener("click", () => {
		restart();
		crank.focus({ preventScroll: true });
	});

	addEventListener("scroll", readScroll, { passive: true });
	addEventListener("resize", () => {
		readScroll();
		frame();
	});
	readScroll();

	/* The machine files one sheet by itself, as an invitation. Then a quarter of
	   the frames arrive; the rest waits for a sign of interest, so a visitor who
	   leaves at once never pays for them. */
	const begin = async () => {
		if (!frugal) {
			const complete = () => {
				film.load(1);
				if (sharp.srcset) return;
				sharp.addEventListener("load", request, { once: true });
				sharp.sizes = beside.matches ? "165vw" : "440vw";
				sharp.srcset = sharp.dataset.srcset;
				sharp.src = sharp.dataset.src;
			};
			if (scrollY > 0) complete();
			else for (const type of ["scroll", "pointerdown", "keydown"]) addEventListener(type, complete, { once: true, passive: true });
		}
		if (!calm && !frugal && scrollY === 0) {
			const last = release[order[0]] + 2;
			const ready = await film.prologue(order[0], last);
			setTimeout(() => {
				if (ready && !touched) playTo(last);
			}, 500);
		}
		film.load(4);
	};
	if (document.readyState === "complete") begin();
	else addEventListener("load", begin, { once: true });
}
