# SPDX-License-Identifier: AGPL-3.0-or-later
import json

import frappe
from frappe import _
from frappe.model.document import Document

from scope_of_work import revisions


class ScopeofWorkRevision(Document):
	def validate(self) -> None:
		check_snapshot(self.snapshot)


def check_snapshot(snapshot: str | None) -> None:
	"""A snapshot is what record_revision writes: a JSON list with one object per scope row, each holding the
	row's keys as revisions.snapshot_row gives them. Anything else would break every later reading of the scope
	(the form's drawing, the client page, the PDF), so it is refused here, where it is written."""
	try:
		rows = json.loads(snapshot or "")
	except ValueError:
		rows = None
	needed = set(revisions.snapshot_row({}))
	if not isinstance(rows, list) or not all(isinstance(row, dict) and needed <= row.keys() for row in rows):
		frappe.throw(
			_(
				"A revision's snapshot must be a list of scope rows, each with {0}. Use the scope's Record Revision."
			).format(", ".join(sorted(needed))),
			title=_("Not a scope snapshot"),
		)
