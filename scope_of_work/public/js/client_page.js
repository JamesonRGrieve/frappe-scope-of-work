// SPDX-License-Identifier: AGPL-3.0-or-later
// The client's scope page: ticking enforces prerequisites both ways, and the total follows the ticks.

/**
 * One row of the page, as www/scope.py puts it in `window.sow.items`.
 * @typedef {object} SowItem
 * @property {string} id
 * @property {string} choice_of The group this option belongs to, or "".
 * @property {boolean} is_choice
 * @property {boolean} delivered
 * @property {boolean} required
 * @property {boolean} later
 * @property {boolean} default_option
 * @property {string[]} requires
 * @property {string[]} any_of
 * @property {number} rate
 * @property {string} charge "One-time" or "Per month".
 */

/**
 * What the page template sets on `window` for this script.
 * @typedef {object} SowPage
 * @property {SowItem[]} items
 * @property {string} key
 * @property {string} currency
 */

(() => {
	const page = /** @type {Window & { sow: SowPage; csrf_token?: string }} */ (/** @type {unknown} */ (window));
	const { items, key, currency } = page.sow;
	/** @type {Record<string, SowItem | undefined>} */
	const byId = Object.fromEntries(items.map((i) => [i.id, i]));
	const form = /** @type {HTMLFormElement} */ (document.getElementById("sow-form"));
	/** @type {Record<string, HTMLInputElement | undefined>} */
	const inputs = Object.fromEntries([...form.querySelectorAll("input")].map((el) => [el.value, el]));

	/**
	 * @param {string} id
	 * @returns {boolean}
	 */
	const ticked = (id) => {
		const it = byId[id];
		if (!it) return false;
		if (it.is_choice) {
			return it.delivered || items.some((o) => o.choice_of === id && ticked(o.id));
		}
		if (it.delivered || it.required) return true;
		return Boolean(inputs[id]?.checked);
	};
	/**
	 * An option's prerequisites are its group's.
	 * @param {SowItem} it
	 * @returns {SowItem}
	 */
	const prerequisitesOf = (it) => (it.choice_of ? (byId[it.choice_of] ?? it) : it);
	/**
	 * @param {SowItem} it
	 * @returns {boolean}
	 */
	const satisfied = (it) => {
		const parents = prerequisitesOf(it);
		const all = parents.requires.every(ticked);
		const one = !parents.any_of.length || parents.any_of.some(ticked);
		return all && one;
	};
	/**
	 * Tick a choice's default option (or its first), unless one is ticked already.
	 * @param {string} id the choice
	 * @returns {void}
	 */
	const tickDefaultOption = (id) => {
		if (ticked(id)) return;
		const options = items.filter((o) => o.choice_of === id);
		const pick = options.find((o) => o.default_option) || options[0];
		if (pick) tick(pick.id);
	};
	/**
	 * Untick the other options of the choice this item belongs to.
	 * @param {string} id the item
	 * @param {string} choice its choice
	 * @returns {void}
	 */
	const untickOtherOptions = (id, choice) => {
		for (const o of items) {
			const other = inputs[o.id];
			if (o.choice_of === choice && o.id !== id && other) other.checked = false;
		}
	};
	/**
	 * @param {string} id
	 * @returns {void}
	 */
	const tick = (id) => {
		const it = byId[id];
		if (!it || it.later) return;
		if (it.is_choice) {
			tickDefaultOption(id);
			return;
		}
		const input = inputs[id];
		if (input && !input.disabled) {
			if (it.choice_of) untickOtherOptions(id, it.choice_of);
			input.checked = true;
		}
		const parents = prerequisitesOf(it);
		parents.requires.forEach(tick);
		const first = parents.any_of[0];
		if (first !== undefined && !parents.any_of.some(ticked)) tick(first);
	};
	/** @returns {void} */
	const prune = () => {
		let changed = true;
		while (changed) {
			changed = false;
			for (const it of items) {
				const el = inputs[it.id];
				if (el?.checked && !el.disabled && !satisfied(it)) {
					el.checked = false;
					changed = true;
				}
			}
		}
	};
	/**
	 * @param {number} n
	 * @returns {string}
	 */
	const money = (n) =>
		`${currency} ${n.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
	/** @returns {{ once: number, monthly: number, tbs: number }} what is ticked: one-time, monthly, still to be priced */
	const tickedSums = () => {
		const sums = { once: 0, monthly: 0, tbs: 0 };
		for (const it of items) {
			if (it.is_choice || it.later || it.delivered || !ticked(it.id)) continue;
			if (!it.rate) sums.tbs += 1;
			else if (it.charge === "Per month") sums.monthly += it.rate;
			else sums.once += it.rate;
		}
		return sums;
	};
	/** @returns {void} */
	const total = () => {
		const { once, monthly, tbs } = tickedSums();
		let text = `Total: ${money(once)}`;
		if (monthly) text += ` + ${money(monthly)} per month`;
		if (tbs) text += ` (plus ${tbs} item${tbs > 1 ? "s" : ""} still to be priced)`;
		const out = document.getElementById("sow-total");
		if (out) out.textContent = text;
	};
	// The list leaves room for the sticky Total bar, whatever its height on this screen (scope.html, --sow-bar-h).
	const bar = form.querySelector(".bar");
	if (bar instanceof HTMLElement) {
		const fitBar = () => document.documentElement.style.setProperty("--sow-bar-h", `${bar.offsetHeight}px`);
		if ("ResizeObserver" in window) new ResizeObserver(fitBar).observe(bar);
		fitBar();
	}
	form.addEventListener("change", (event) => {
		const el = event.target;
		if (el instanceof HTMLInputElement && el.checked) tick(el.value);
		prune();
		total();
	});
	/**
	 * The server's error text from a Frappe error response, or the plain message when it has none.
	 * @param {unknown} data
	 * @returns {string}
	 */
	const serverMessage = (data) => {
		try {
			const raw = /** @type {{ _server_messages?: string }} */ (data)._server_messages ?? "";
			const first = /** @type {string[]} */ (JSON.parse(raw))[0] ?? "";
			return /** @type {{ message: string }} */ (JSON.parse(first)).message.replace(/<br>/g, "; ");
		} catch {
			return "Could not save.";
		}
	};
	form.addEventListener("submit", async (event) => {
		event.preventDefault();
		const msg = document.getElementById("sow-msg");
		const ids = items.filter((it) => !it.is_choice && inputs[it.id]?.checked).map((it) => it.id);
		const body = new URLSearchParams({ key, ids: JSON.stringify(ids) });
		const response = await fetch("/api/method/scope_of_work.api.client_opt_in", {
			method: "POST",
			headers: { Accept: "application/json", "X-Frappe-CSRF-Token": page.csrf_token || "" },
			body,
		});
		/** @type {unknown} */
		const data = await response.json().catch(() => ({}));
		if (!msg) return;
		msg.className = response.ok ? "msg" : "msg err";
		msg.textContent = response.ok ? "Saved. Thank you: we will be in touch." : serverMessage(data);
	});
	total();
})();
