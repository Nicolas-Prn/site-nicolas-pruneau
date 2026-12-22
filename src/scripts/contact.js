/** Sends the form without leaving the page. Without script it posts natively. */
export function initContactForm(form) {
	if (!form) return;
	const status = form.querySelector("[data-form-status]");
	const button = form.querySelector("button[type='submit']");

	form.addEventListener("submit", async (event) => {
		event.preventDefault();
		button.disabled = true;
		status.textContent = "Envoi en cours…";
		try {
			const response = await fetch(form.action, {
				method: "POST",
				body: new FormData(form),
				headers: { accept: "application/json" },
			});
			const result = await response.json().catch(() => ({}));
			if (!response.ok || !result.ok) throw new Error(result.error || "failed");
			form.dataset.sent = "";
			status.textContent = "Votre message est parti. Je vous réponds par e-mail.";
		} catch {
			button.disabled = false;
			status.textContent =
				"Le message n’est pas parti. Réessayez, ou écrivez-moi à contact@nicolas-pruneau.com : votre texte est toujours dans le formulaire.";
		}
	});
}
