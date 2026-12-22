import { fr } from "../lib/typography.js";

/** Applies French typography to every string of a nested copy object. */
const typeset = (value) =>
	typeof value === "string"
		? value.startsWith("https://") ? value : fr(value)
		: Array.isArray(value)
			? value.map(typeset)
			: Object.fromEntries(Object.entries(value).map(([k, v]) => [k, typeset(v)]));

export const links = {
	email: "contact@nicolas-pruneau.com",
	github: "https://github.com/Nicolas-Prn",
	linkedin: "https://www.linkedin.com/in/nicolas-pruneau-589a63318/",
	moodle: "https://github.com/Nicolas-Prn/moodle-mcp",
	roamer: "https://github.com/Nicolas-Prn/roamer-x-mcp",
	learning: "https://github.com/Nicolas-Prn/obsidian-learning-skills",
	moc: "https://github.com/Nicolas-Prn/obsidian-moc-auto-fill",
	umons: "https://web.umons.ac.be/fr/start-u-cup-4-lesprit-dentreprendre-au-coeur-de-lumons-et-deunice/",
	startech:
		"https://fr.linkedin.com/posts/david-dalla-vecchia-7568a43_startech-ignity-entrepreneuriat-activity-7384179127571992576-0EBX",
};

export const copy = typeset({
	hero: {
		title: "Montrez-moi ce que vous refaites chaque semaine.",
		lead: "Je suis Nicolas Pruneau, étudiant ingénieur civil en informatique à Bruxelles. Je construis des outils internes et des prototypes pour des indépendants, des PME et des ASBL.",
		action: "Me décrire votre situation",
		hint: "Tournez la manivelle",
		again: "Recommencer",
		label: "Machine et documents imaginés pour cette page.",
	},
	parts: {
		title: "Un bon outil sait aussi s'arrêter.",
		items: [
			{
				key: "crank",
				name: "La machine fait ce qui se répète.",
				text: "Recopier, croiser, classer : ce qui suit une règle précise, je l'écris en code classique. Chaque tour donne le même résultat.",
			},
			{
				key: "lens",
				name: "La loupe lit ce qui varie.",
				text: "Quand une étape demande de l'interprétation, j'évalue ce que l'IA peut y apporter, et ce qu'il faut contrôler derrière elle.",
			},
			{
				key: "sheet",
				name: "La feuille bleue vous revient.",
				text: "Le cas douteux s'arrête devant vous, avec de quoi décider. La machine ne tranche pas à votre place.",
			},
		],
	},
	work: {
		title: "Ce que vous pouvez me confier",
		items: [
			{
				situation: "Vous encodez deux fois la même chose.",
				answer: "Je construis un outil interne qui relie vos sources, supprime la double saisie ou prépare les éléments d'un rapport.",
			},
			{
				situation: "Vous avez une idée et rien à montrer.",
				answer: "J'en fais un prototype qui fonctionne, assez concret pour que d'autres l'essaient et vous disent où ça coince.",
			},
			{
				situation: "Vous savez où vous perdez du temps, pas ce qu'il faudrait construire.",
				answer: "C'est un bon point de départ. Vous me montrez comment ça se passe aujourd'hui, et nous cherchons quoi essayer en premier.",
			},
		],
		closing: "Je veux pouvoir vous expliquer ce que vous y gagnez et pourquoi vous payez. Si un outil existant suffit, je préfère vous le dire. Un site sur mesure reste possible, quand le besoin le justifie.",
	},
	firm: {
		title: "La même recherche, nom après nom",
		body: [
			"Il y avait une recherche à automatiser. Elle se faisait à la main : prendre un nom dans une liste, ouvrir chaque source, noter le résultat, puis recommencer avec le nom suivant.",
			"J'ai développé un prototype qui prend ce geste en charge. Il interroge les sources pour chaque nom et rassemble ce qu'il trouve.",
			"Une correspondance reste une piste. C'est une personne qui vérifie et qui décide.",
		],
		status: "Le projet est privé et son contexte reste confidentiel.",
		demo: {
			people: ["Nom A", "Nom B", "Nom C", "Nom D", "Nom E", "Nom F"],
			sources: ["Source 1", "Source 2", "Source 3", "Source 4"],
			tray: "Un plateau de noyer percé de vingt-quatre creux, un par recherche.",
			caption: "Démonstration conçue pour cette page, avec des données fictives.",
			idle: "Six noms, quatre sources : vingt-quatre recherches à faire à la main.",
			action: "Lancer les recherches",
			again: "Recommencer",
			done: "Vingt-trois recherches sans correspondance. Une piste à vérifier par une personne.",
		},
	},
	serra: {
		title: "SerraBloom, de l'idée au prototype",
		lead: "Un kit pour une serre qu'on possède déjà : il suit la température et automatise l'arrosage et la ventilation.",
		body: [
			"Nous l'avons conçu en deuxième année à Polytech Mons. Nous étions neuf au départ, cinq sur la technique et quatre sur le volet commercial. Je m'occupais de la recherche et du développement.",
			"J'y ai appris à programmer un ESP32 et à fabriquer des boîtiers en acrylique, avec la découpe laser, la gravure et l'impression 3D.",
			"Le projet étudiant s'est arrêté quand nos parcours ont divergé.",
		],
		stage: "Start U Cup 4, à l'UMONS, le 12 mars 2026. Je suis à droite. La serre est à gauche, sur la table.",
		stageLink: "Lire l'article de l'UMONS",
		prize: "Deuxième place à la finale StarTech 2025.",
		prizeLink: "Voir la publication LinkedIn",
	},
	about: {
		title: "Mon moment préféré, c'est le premier essai",
		body: [
			"Plusieurs pistes semblent possibles, et je peux enfin en essayer une. Je vois où ça coince et je l'améliore. Je touche volontiers à tout.",
			"J'ai commencé mes études à la Faculté Polytechnique de l'UMONS, à Mons. Je suis aujourd'hui en première année de master d'ingénieur civil en informatique à l'Université libre de Bruxelles.",
			"Je travaille seul, en parallèle de mes études. Ma disponibilité varie, alors nous en parlons avant de commencer.",
		],
		portrait: "Portrait de Nicolas Pruneau",
		tools: "Quatre outils nés de ma vie d'étudiant sont publics :",
		projects: [
			{ href: links.moodle, text: "Consulter ses cours Moodle depuis un assistant IA" },
			{ href: links.roamer, text: "Réserver une salle à l'ULB ou à la VUB de la même façon" },
			{ href: links.learning, text: "Étudier avec un tuteur IA qui interroge et prend les notes" },
			{ href: links.moc, text: "Relier automatiquement ses nouvelles notes dans Obsidian" },
		],
	},
	contact: {
		title: "À votre tour",
		lead: "Décrivez-moi ce que vous faites aujourd'hui et ce que vous aimeriez pouvoir faire plus simplement. Un exemple fictif suffit pour ce premier échange.",
		message: "Votre situation",
		name: "Votre nom",
		email: "Votre e-mail",
		send: "Envoyer",
		direct: "Ou directement par e-mail :",
		privacy: "Vos coordonnées servent uniquement à vous répondre. Le message m'arrive par e-mail et le site ne l'enregistre dans aucune base de données.",
	},
});
