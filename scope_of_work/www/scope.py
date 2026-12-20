# SPDX-License-Identifier: AGPL-3.0-or-later
"""The client's page for a scope: /scope?key=<the scope's client key>. No login; the key is the access."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from markupsafe import Markup

import frappe
from scope_of_work import scope as sow
from scope_of_work import tree as t

if TYPE_CHECKING:
	from scope_of_work.scope_of_work.doctype.scope_of_work.scope_of_work import ScopeofWork
	from scope_of_work.scope_of_work.doctype.scope_of_work_settings.scope_of_work_settings import (
		ScopeofWorkSettings,
	)

no_cache = 1
LOCKED = ("Accepted", "Withdrawn")


def find(key: str | None) -> ScopeofWork | None:
	if not key or len(key) < 20:
		return None
	name = cast("str | None", frappe.db.get_value("Scope of Work", {"client_key": key}))
	return cast("ScopeofWork", frappe.get_doc("Scope of Work", name)) if name else None


def meta(e: t.Entry, requires: str) -> str:
	parts: list[str] = []
	if e.required and not e.choice_of:
		parts.append("Required")
	elif e.delivered:
		parts.append("Already delivered")
	elif e.later:
		parts.append("Later: not priced yet")
	if requires and requires != "none":
		parts.append(f"needs {requires}")
	if e.reason:
		parts.append(e.reason)
	return " · ".join(parts)


def get_context(context: frappe._dict[str, object]) -> frappe._dict[str, object]:
	context.no_cache = 1
	form_dict = cast("dict[str, object]", frappe.form_dict)
	doc = find(cast("str | None", form_dict.get("key")))
	if doc is None:
		context.missing = True
		context.title = "Scope of work"
		return context
	tree = sow.build(doc)
	settings = cast("ScopeofWorkSettings", frappe.get_cached_doc("Scope of Work Settings"))
	currency = str(doc.currency or "")
	items: list[dict[str, object]] = []
	order = {b.letter: n for n, b in enumerate(tree.scope.branches)}
	ordered = tree.ordered()
	position = {e.id: n for n, e in enumerate(ordered)}
	# Group by branch for the client, keeping tree order inside a branch (options stay under their group).
	ordered.sort(
		key=lambda e: (
			order.get(e.branch, 99),
			position[e.choice_of] if e.choice_of else position[e.id],
			position[e.id],
		)
	)
	for e in ordered:
		items.append(
			{
				"id": e.id,
				"name": e.name,
				"branch": tree.branches[e.branch].name,
				"colour": tree.branches[e.branch].colour,
				"stack": e.stack,
				"requires": e.requires,
				"any_of": e.any_of,
				"choice_of": e.choice_of,
				"is_choice": e.is_choice,
				"group_required": bool(e.choice_of and tree.by_id[e.choice_of].required),
				"default_option": e.default_option,
				"required": e.required and not e.choice_of,
				"later": e.later,
				"delivered": e.delivered,
				"checked": bool(e.opted_in or (e.required and not e.choice_of)),
				"requested": e.requested,
				"recommended": e.recommended,
				"reason": e.reason,
				"rate": float(e.rate or 0),
				# One money format everywhere the client reads one: the document's, which the page's total also uses.
				"price": t.money(e.rate, currency),
				"charge": e.charge,
				"delivers": e.delivers,
				"acceptance": e.acceptance,
				"note": e.note,
				"requires_text": t.requires_text(e) if not e.choice_of else "",
				"meta": meta(e, t.requires_text(e) if not e.choice_of else ""),
			}
		)
	# The drawing is a wide picture; a phone gets the same tiers as a stacked list instead (scope.html).
	tier_list = [
		{
			"label": label,
			"boxes": [
				{
					"id": e.id,
					"name": e.name,
					"stack": e.stack,
					"colour": tree.branches[e.branch].colour,
					"later": e.later,
					"needs": t.requires_text(e),
					"options": [f"{o.id} {o.name}" for o in tree.options.get(e.id, [])],
				}
				for e in boxes
			],
		}
		for label, boxes in t.tiers(tree)
	]
	context.update(
		{
			"title": doc.title,
			"tiers": tier_list,
			"doc": doc,
			"key": form_dict.get("key"),
			"prepared_for": doc.prepared_for or sow.party_display(doc),
			"company": doc.company,
			"intro": settings.client_page_intro or "",
			"drawing": Markup(t.svg(tree)),
			"items": items,
			"currency": currency,
			"locked": doc.status in LOCKED,
			"status": doc.status,
		}
	)
	return context
