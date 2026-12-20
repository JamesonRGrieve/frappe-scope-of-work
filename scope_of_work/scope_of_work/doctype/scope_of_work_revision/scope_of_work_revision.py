# SPDX-License-Identifier: AGPL-3.0-or-later
import json
from typing import cast

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import escape_html
from scope_of_work import revisions


class ScopeofWorkRevision(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		document: DF.LongText | None
		revision: DF.Int
		scope: DF.Link
		sent_on: DF.Datetime | None
		snapshot: DF.Code | None
	# end: auto-generated types

	def validate(self) -> None:
		check_snapshot(self.snapshot)

	def onload(self) -> None:
		# The form shows the snapshot as a table (scope_of_work_revision.js); the JSON stays in a collapsed section.
		currency = cast("str", frappe.db.get_value("Scope of Work", self.scope, "currency") or "")
		self.set_onload("items_table", items_table(self.snapshot, currency))


HEADINGS = ("ID", "Item", "Built on", "Price", "Charged", "Needs", "State")
STATES = (("withdrawn", "withdrawn"), ("later", "later"), ("opted_in", "opted in"))  # the first that holds is shown


def items_table(snapshot: str | None, currency: str) -> str:
	"""The rows as sent, as a read-only HTML table for staff. Every value is escaped; a snapshot that is not a list
	of rows (refused on save, but read defensively) shows a line saying so instead."""
	try:
		rows: object = json.loads(snapshot or "")
	except ValueError:
		rows = None
	if not isinstance(rows, list) or not all(isinstance(row, dict) for row in cast("list[object]", rows)):
		return f"<p>{escape_html(_('This snapshot cannot be shown as a table.'))}</p>"
	body: list[str] = []
	for row in cast("list[revisions.SnapshotRow]", rows):
		needs = ", ".join(p for p in (row.get("requires"), row.get("any_of") and f"one of {row['any_of']}") if p)
		if row.get("is_choice_group"):
			price, state = "", _("choose one")
		else:
			price = revisions.money(float(row.get("rate") or 0), currency)
			state = next((_(label) for key, label in STATES if row.get(key)), "")
		cells = (row.get("id"), row.get("name"), row.get("stack"), price, row.get("charge"), needs, state)
		body.append("<tr>" + "".join(f"<td>{escape_html(str(c or ''))}</td>" for c in cells) + "</tr>")
	head = "".join(f"<th>{escape_html(_(h))}</th>" for h in HEADINGS)
	return (
		'<table class="table table-bordered table-sm"><thead><tr>'
		+ head
		+ "</tr></thead><tbody>"
		+ "".join(body)
		+ "</tbody></table>"
	)


def check_snapshot(snapshot: str | None) -> None:
	"""A snapshot is what record_revision writes: a JSON list with one object per scope row, each holding the
	row's keys as revisions.snapshot_row gives them. Anything else would break every later reading of the scope
	(the form's drawing, the client page, the PDF), so it is refused here, where it is written."""
	try:
		rows: object = json.loads(snapshot or "")
	except ValueError:
		rows = None
	needed = set(revisions.snapshot_row({}))
	if not isinstance(rows, list) or not all(
		isinstance(row, dict) and needed <= cast("dict[str, object]", row).keys() for row in cast("list[object]", rows)
	):
		frappe.throw(
			_(
				"A revision's snapshot must be a list of scope rows, each with {0}. Use the scope's Record Revision."
			).format(", ".join(sorted(needed))),
			title=_("Not a scope snapshot"),
		)
