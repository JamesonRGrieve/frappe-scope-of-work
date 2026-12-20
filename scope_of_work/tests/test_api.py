# SPDX-License-Identifier: AGPL-3.0-or-later
"""Every whitelisted method behind the Scope of Work form: called by a user who may, and refused for one who may
not. Each refused call reads the scope afresh after `set_user`, so the document's own `ignore_permissions` flag
from the test's insert never lets it through."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, cast

import frappe
from scope_of_work import api, scope
from scope_of_work.tests.test_scope import (
	CUSTOMER,
	FOUNDATION,
	OWN,
	PACKAGE,
	SITE,
	STORE,
	ScopeTestCase,
	accepted_scope,
)

if TYPE_CHECKING:
	from scope_of_work.scope_of_work.doctype.scope_of_work.scope_of_work import ScopeofWork

OUTSIDER_USER = "sow-outsider@example.com"
PLANNER_USER = "sow-planner@example.com"


def name_of(doc: ScopeofWork) -> str:
	return cast("str", doc.name)


def user(email: str, roles: tuple[str, ...]) -> str:
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": email.split("@")[0], "send_welcome_email": 0}
		).insert(ignore_permissions=True)
	doc = frappe.get_doc("User", email)
	doc.set("roles", [])
	doc.add_roles(*roles)
	return email


class ApiTestCase(ScopeTestCase):
	def setUp(self) -> None:
		frappe.set_user("Administrator")

	def tearDown(self) -> None:
		frappe.set_user("Administrator")
		frappe.local.response = frappe._dict()

	def opened(self) -> ScopeofWork:
		doc = self.new_scope()
		scope.add_items(doc, [SITE])
		self.rows(doc)[OWN].default_option = 1
		doc.save()
		return doc


class Allowed(ApiTestCase):
	def test_editing_methods_save_the_scope(self) -> None:
		doc = self.opened()
		self.assertEqual(api.add_items(name_of(doc), json.dumps([STORE]), requested=1), ["I1", "W2"])
		self.assertEqual(api.add_items(name_of(doc), [FOUNDATION], recommended=cast("int", "1")), [])
		frappe.db.set_value(
			"Scope of Work Item", self.rows(frappe.get_doc("Scope of Work", name_of(doc)))[SITE].name, "rate", 1
		)
		self.assertEqual(api.refresh_rates(name_of(doc)), 1)
		self.assertEqual(sorted(api.opt_in_highlights(name_of(doc))), ["F1", "H1a", "I1", "W1", "W2"])
		saved = cast("ScopeofWork", frappe.get_doc("Scope of Work", name_of(doc)))
		self.assertTrue(self.rows(saved)[STORE].requested)
		self.assertTrue(self.rows(saved)[FOUNDATION].recommended)
		self.assertIn("<svg", api.preview(name_of(doc)))
		self.assertEqual(api.suggestions(name_of(doc))[0]["because"], ["W1"])

	def test_downloads(self) -> None:
		doc = self.opened()
		for kind, name, content_type in (
			("svg", f"{name_of(doc)} tree.svg", "image/svg+xml"),
			("md", f"{name_of(doc)} scope.md", "text/markdown"),
			("pdf", f"{name_of(doc)} scope.pdf", "application/pdf"),
		):
			api.download(name_of(doc), kind)
			self.assertEqual(
				(frappe.response.filename, frappe.response.type, frappe.response.content_type),
				(name, "download", content_type),
			)
			self.assertIsInstance(frappe.response.filecontent, bytes)
		with self.assertRaises(frappe.ValidationError):
			api.download(name_of(doc), "docx")

	def test_documents_packages_revisions_and_links(self) -> None:
		if frappe.db.exists("Scope Package", PACKAGE):
			frappe.delete_doc("Scope Package", PACKAGE, force=True)
		frappe.get_doc(
			{
				"doctype": "Scope Package",
				"package_name": PACKAGE,
				"description": "A shop.",
				"items": [{"item_code": STORE}],
			}
		).insert()
		doc = self.opened()
		self.assertEqual(api.add_package(name_of(doc), PACKAGE), ["I1", "W2"])
		self.assertIn(f"{name_of(doc)} tree.svg", api.attach_files(name_of(doc)))
		self.assertTrue(api.record_revision(name_of(doc)).endswith("-R1"))
		link = api.share_with_client(name_of(doc))
		self.assertIn("/scope?key=", link)
		api.revoke_client_link(name_of(doc))
		self.assertIsNone(frappe.db.get_value("Scope of Work", name_of(doc), "client_key"))

	def test_drafts_for_a_customer_and_a_lead(self) -> None:
		doc = accepted_scope(self)
		made = api.make_drafts(name_of(doc))
		self.assertTrue(made["quotation"] and made["contract"])
		lead = frappe.get_doc({"doctype": "Lead", "lead_name": "SOW Api Lead", "company_name": "SOW Api Shop"}).insert(
			ignore_permissions=True
		)
		doc = self.new_scope(party_type="Lead", party=cast("str", lead.name))
		scope.add_items(doc, [SITE])
		self.rows(doc)[OWN].default_option = 1
		doc.save()
		self.assertIsNone(api.make_drafts(name_of(doc))["contract"])

	def test_project_and_subscription(self) -> None:
		doc = accepted_scope(self, monthly=True)
		self.assertTrue(frappe.db.exists("Project", api.make_project(name_of(doc))))
		self.assertTrue(frappe.db.exists("Subscription", api.make_subscription(name_of(doc), "2026-12-01")))

	def test_filing_needs_the_settings(self) -> None:
		doc = self.opened()
		frappe.db.set_single_value("Scope of Work Settings", "nextcloud_url", "")
		with self.assertRaises(frappe.ValidationError):
			api.file_to_nextcloud(name_of(doc))

	def test_import_takes_text_or_a_dict(self) -> None:
		data: dict[str, object] = {
			"branches": [{"letter": "W", "name": "Web", "item_group": "_Test SOW Web"}],
			"items": [{"code": SITE, "id": "W1", "name": "Site", "branch": "W", "stack": "WordPress"}],
			"scope": {"title": "Api import", "party": CUSTOMER, "company": "_Test Company"},
		}
		first = api.import_scope(json.dumps(data))
		second = api.import_scope(data)
		self.assertNotEqual(first, second)
		self.assertEqual(frappe.db.get_value("Scope of Work", first, "title"), "Api import")

	def test_the_client_page_refuses_a_malformed_choice(self) -> None:
		doc = self.opened()
		key = api.share_with_client(name_of(doc))
		# The message, not only the class: an earlier refusal (a dead link, a locked scope) is a ValidationError too.
		with self.assertRaisesRegex(frappe.ValidationError, "Bad request"):
			api.client_opt_in.__wrapped__(key.split("key=")[1], json.dumps({"W1": True}))
		with self.assertRaisesRegex(frappe.ValidationError, "Bad request"):
			api.client_opt_in.__wrapped__(key.split("key=")[1], json.dumps([1]))


class Refused(ApiTestCase):
	def test_a_user_without_access_is_refused_everywhere(self) -> None:
		doc = self.opened()
		name = name_of(doc)
		user(OUTSIDER_USER, ())
		frappe.set_user(OUTSIDER_USER)
		calls = [
			lambda: api.add_items(name, [STORE]),
			lambda: api.refresh_rates(name),
			lambda: api.opt_in_highlights(name),
			lambda: api.preview(name),
			lambda: api.download(name, "md"),
			lambda: api.attach_files(name),
			lambda: api.make_drafts(name),
			lambda: api.import_scope("{}"),
			lambda: api.add_package(name, PACKAGE),
			lambda: api.suggestions(name),
			lambda: api.record_revision(name),
			lambda: api.make_project(name),
			lambda: api.make_subscription(name),
			lambda: api.file_to_nextcloud(name),
			lambda: api.share_with_client(name),
			lambda: api.revoke_client_link(name),
		]
		for call in calls:
			with self.assertRaises(frappe.PermissionError):
				call()
		frappe.set_user("Administrator")
		self.assertIsNone(frappe.db.get_value("Scope of Work", name, "client_key"))

	def test_a_reader_cannot_edit(self) -> None:
		doc = self.opened()
		user(PLANNER_USER, ("Sales User",))
		frappe.set_user(PLANNER_USER)
		with self.assertRaises(frappe.PermissionError):
			api.add_items(name_of(doc), [STORE])
