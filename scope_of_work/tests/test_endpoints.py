# SPDX-License-Identifier: AGPL-3.0-or-later
"""The two pages a person opens, through Frappe's own request stack with a scope that has been sent: the client
page and the form's drawing must answer 200. A revision whose snapshot is not what Record Revision writes broke
both with a 500 (app-shots run 9); such a revision is now refused where it is written."""

from __future__ import annotations

import json
from collections.abc import Generator
from contextlib import contextmanager
from typing import TYPE_CHECKING, cast
from urllib.parse import parse_qsl, urlsplit

import frappe
from frappe.utils import set_request
from frappe.website.serve import get_response
from scope_of_work import scope
from scope_of_work.tests.test_scope import LATER, OWN, STORE, ScopeTestCase

if TYPE_CHECKING:
	from werkzeug.wrappers import Response

	from scope_of_work.scope_of_work.doctype.scope_of_work.scope_of_work import ScopeofWork

OK = 200


LOCALS = ("request", "request_ip", "form_dict", "response")


@contextmanager
def a_request(path: str, form: dict[str, object]) -> Generator[None]:
	"""A GET of `path` for the length of the block. Leaving a request on frappe.local would make every later
	test run as if inside it (rate limits count against it, for one), so the earlier locals come back after."""
	missing = object()
	saved = {name: getattr(frappe.local, name, missing) for name in LOCALS}
	try:
		set_request(method="GET", path=path)
		# A real request fills form_dict from the query string; the test request doesn't.
		frappe.local.form_dict = frappe._dict(form)
		yield
	finally:
		for name, value in saved.items():
			if value is missing:
				if hasattr(frappe.local, name):
					delattr(frappe.local, name)
			else:
				setattr(frappe.local, name, value)


def get_page(path: str) -> tuple[int, str]:
	"""(status, body) of a guest's GET of `path` through Frappe's website stack."""
	frappe.set_user("Guest")
	try:
		with a_request(path, dict(parse_qsl(urlsplit(path).query))):
			response: Response = get_response(urlsplit(path).path)
		return response.status_code, response.get_data(as_text=True)
	finally:
		frappe.set_user("Administrator")


def call_api(method: str, **args: object) -> tuple[int, object]:
	"""(status, message) of a GET of /api/method/<method> through Frappe's API handler."""
	from frappe import api

	with a_request(f"/api/method/{method}", args):
		response: Response = api.handle(frappe.local.request)
	return response.status_code, json.loads(response.get_data(as_text=True)).get("message")


class Endpoints(ScopeTestCase):
	def sent_scope(self) -> ScopeofWork:
		"""A scope as it is in use: sent once (a recorded revision), changed since, and shared with the client."""
		doc = self.new_scope()
		scope.add_items(doc, [STORE, LATER], requested=True)
		self.rows(doc)[OWN].default_option = 1
		doc.save()
		scope.record_revision(doc)
		self.rows(doc)[STORE].rate = 5500
		doc.save()
		return doc

	def test_the_client_page_answers_200(self) -> None:
		doc = self.sent_scope()
		key = scope.share_with_client(doc).split("key=")[1]
		status, body = get_page(f"/scope?key={key}")
		self.assertEqual(status, OK)
		self.assertIn(doc.title, body)
		self.assertIn("<svg", body)

	def test_the_forms_drawing_answers_200(self) -> None:
		doc = self.sent_scope()
		status, message = call_api("scope_of_work.api.preview", name=doc.name)
		self.assertEqual(status, OK)
		self.assertTrue(cast("str", message).startswith("<svg"))

	def test_what_record_revision_writes_passes_the_check(self) -> None:
		from scope_of_work.scope_of_work.doctype.scope_of_work_revision.scope_of_work_revision import check_snapshot

		doc = self.sent_scope()
		stored = frappe.get_all(
			"Scope of Work Revision", filters={"scope": doc.name}, fields=["name", "snapshot"], order_by="revision"
		)
		self.assertEqual(len(stored), 1)
		check_snapshot(stored[0].snapshot)  # a revision already on a site, re-checked as stored
		frappe.get_doc("Scope of Work Revision", cast("str", stored[0].name)).save()  # and saved again unchanged
		self.assertEqual(scope.revision_state(doc)[:2], (2, True), "the scope has changed since it was sent")

	def test_the_revision_form_shows_the_items_as_a_table(self) -> None:
		from scope_of_work.scope_of_work.doctype.scope_of_work_revision.scope_of_work_revision import items_table

		doc = self.sent_scope()
		name = frappe.get_all("Scope of Work Revision", filters={"scope": doc.name}, pluck="name")[0]
		revision = frappe.get_doc("Scope of Work Revision", name)
		revision.run_method("onload")
		table = cast("str", revision.get_onload().items_table)
		self.assertIn("<th>Built on</th>", table)
		self.assertIn(f"{doc.currency} 5,000.00", table, "the store as it was sent, before its price changed")
		self.assertNotIn('"id"', table, "no raw JSON")

		def row(**values: object) -> dict[str, object]:
			return {"id": "W1", "name": "Site <b>", "rate": 0, **values}

		rows = [
			row(is_choice_group=1),
			row(withdrawn=1, later=1),
			row(later=1),
			row(opted_in=1, requires="F1", any_of="I1, I2"),
			row(rate=2500, charge="One-time"),
		]
		cells = items_table(json.dumps(rows), "CAD")
		self.assertIn("Site &lt;b&gt;", cells, "values are escaped")
		self.assertNotIn("<b>", cells)
		for text in ("choose one", "withdrawn", "later", "opted in", "F1, one of I1, I2", "CAD 2,500.00", "TBS"):
			self.assertIn(text, cells)
		self.assertEqual(cells.count("<td>withdrawn</td>"), 1, "withdrawn wins over later")
		for snapshot in ("not json", json.dumps({"items": []}), json.dumps(["W1"])):
			self.assertIn("cannot be shown as a table", items_table(snapshot, "CAD"))

	def test_a_snapshot_that_is_not_a_list_of_rows_is_refused(self) -> None:
		doc = self.sent_scope()
		for snapshot in (
			json.dumps({"title": doc.title, "items": ["W1", "W2"]}),  # what run 9's seed wrote
			json.dumps(["W1", "W2"]),
			json.dumps([{"id": "W1"}]),
			"not json",
		):
			revision = frappe.get_doc(
				{"doctype": "Scope of Work Revision", "scope": doc.name, "revision": 9, "snapshot": snapshot}
			)
			with self.subTest(snapshot=snapshot), self.assertRaises(frappe.ValidationError):
				revision.insert()
