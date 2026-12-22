/**
 * Turns the rendered PNGs into what the site ships.
 *
 * About four fifths of the scene never moves, so a sequence frame only carries
 * the pixels that differ from the still behind it, on a transparent ground.
 * Any frame can be drawn alone, which keeps scrubbing free of decode chains.
 *
 * Usage: node render/encode.mjs [rendersDir]
 */
import { mkdir, readdir, readFile, rm } from "node:fs/promises";
import { homedir } from "node:os";
import path from "node:path";
import sharp from "sharp";

const source = process.argv[2] ?? path.join(homedir(), "renders/desk");
const target = path.resolve(import.meta.dirname, "../public/machine");
const stills = path.resolve(import.meta.dirname, "../src/assets/machine");
const SIZES = { l: 1, m: 0.66 };
const QUALITY = 82;

const raw = (image) => image.removeAlpha().raw().toBuffer({ resolveWithObject: true });

async function changedMask(frame, base, { width, height }, threshold) {
	const hit = Buffer.alloc(width * height);
	for (let i = 0; i < hit.length; i++) {
		const o = i * 3;
		const d =
			Math.abs(frame[o] - base[o]) + Math.abs(frame[o + 1] - base[o + 1]) + Math.abs(frame[o + 2] - base[o + 2]);
		hit[i] = d > threshold ? 255 : 0;
	}
	const single = { raw: { width, height, channels: 1 } };
	const cleaned = await sharp(hit, single).median(3).blur(5).toColourspace("b-w").raw().toBuffer();
	for (let i = 0; i < cleaned.length; i++) cleaned[i] = cleaned[i] > 6 ? 255 : 0;
	return sharp(cleaned, single).blur(2.2).toColourspace("b-w").raw().toBuffer();
}

async function encodeFrames(label, frames, threshold) {
	const total = { l: 0, m: 0 };
	const references = new Map();
	const encode = async ({ file, base, name }) => {
		if (!references.has(base)) references.set(base, raw(sharp(path.join(source, base))));
		const reference = await references.get(base);
		const { data, info } = await raw(sharp(path.join(source, file)));
		const alpha = await changedMask(data, reference.data, info, threshold);
		const shape = { width: info.width, height: info.height };
		const patch = await sharp(data, { raw: { ...shape, channels: 3 } })
			.joinChannel(alpha, { raw: { ...shape, channels: 1 } })
			.png({ compressionLevel: 1 })
			.toBuffer();
		for (const [size, ratio] of Object.entries(SIZES)) {
			const out = await sharp(patch)
				.resize(Math.round(info.width * ratio))
				.webp({ quality: QUALITY, alphaQuality: 20, effort: 6, smartSubsample: true })
				.toFile(path.join(target, size, `${name}.webp`));
			total[size] += out.size;
		}
	};
	for (let i = 0; i < frames.length; i += 8) await Promise.all(frames.slice(i, i + 8).map(encode));
	console.log(label, frames.length, "frames", Object.entries(total).map(([k, v]) => `${k} ${(v / 1e6).toFixed(2)} MB`).join(", "));
}

const pngs = async (folder) => (await readdir(path.join(source, folder))).filter((f) => /^[\d-]+\.png$/.test(f)).sort();

await rm(target, { recursive: true, force: true });
for (const size of Object.keys(SIZES)) await mkdir(path.join(target, size), { recursive: true });
await mkdir(stills, { recursive: true });
await Promise.all(
	["day", "evening", "twice", "crank", "pile"].map((name) =>
		sharp(path.join(source, `${name}.png`)).webp({ quality: 92, effort: 5 }).toFile(path.join(stills, `${name}.webp`)),
	),
);

await sharp(path.join(source, "done.png")).webp({ quality: 88, effort: 5 }).toFile(path.join(stills, "done.webp"));
await sharp(path.join(source, "board-0.png")).webp({ quality: 92, effort: 5 }).toFile(path.join(stills, "board.webp"));

/* Lookup board: the cells at every turning phase, and the button pushed in. */
const board = JSON.parse(await readFile(path.resolve(import.meta.dirname, "../src/data/board.json"), "utf8"));
const [bw, bh] = board.size;
const window = (x0, y0, x1, y1) => ({
	left: Math.round((x0 * bw) / 100),
	top: Math.round((y0 * bh) / 100),
	width: Math.round(((x1 - x0) * bw) / 100),
	height: Math.round(((y1 - y0) * bh) / 100),
});
const [bx, by, br] = board.button;
const reach = br * 1.15;
await mkdir(path.join(target, "board"), { recursive: true });
for (let i = 0; i < board.phases; i++)
	await sharp(path.join(source, `board-${i}.png`)).extract(window(...board.grid)).webp({ quality: 80, effort: 6 }).toFile(path.join(target, "board", `cards-${i}.webp`));
await sharp(path.join(source, "board-pressed.png"))
	.extract(window(bx - reach, by - (reach * bw) / bh, bx + reach, by + (reach * bw) / bh))
	.webp({ quality: 86 })
	.toFile(path.join(target, "board", "pressed.webp"));

await encodeFrames(
	"line",
	(await pngs("line")).map((f) => ({ file: `line/${f}`, base: "line/000.png", name: `line-${path.parse(f).name}` })),
	14,
);
await encodeFrames(
	"drop",
	(await pngs("drop")).map((f) => ({ file: `drop/${f}`, base: `drop/${f[0]}-base.png`, name: `drop-${path.parse(f).name}` })),
	26,
);
