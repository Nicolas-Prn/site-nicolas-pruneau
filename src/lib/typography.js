/**
 * French high punctuation takes a space before it, and that space must never
 * be the one the line breaks on. Colons and units take a word space, the rest
 * a narrow one, per the Imprimerie nationale. Straight apostrophes are curled.
 *
 * Prose only: never run this over URLs or attribute values.
 */
export function fr(text) {
	return text
		.replace(/'/g, "\u2019")
		.replace(/ ?([;!?])/g, "\u202f$1")
		.replace(/ ?:/g, "\u00a0:")
		.replace(/« ?/g, "«\u202f")
		.replace(/ ?»/g, "\u202f»")
		.replace(/ ?([%€])/g, "\u00a0$1");
}
