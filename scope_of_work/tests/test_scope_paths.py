# SPDX-License-Identifier: AGPL-3.0-or-later
"""The site paths test_scope.py's tour does not reach: each refusal and each quiet branch of scope.py, the
Scope of Work controller, the client page, the importer and Nextcloud filing."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, TypedDict, cast

import frappe
from scope_of_work import filing, importer, scope
from scope_of_work.tests.test_scope import (
	ANALYTICS,
	COMPANY,
	CUSTOMER,
	FOUNDATION,
	GROUPS,
	HOSTED,
	INTAKE,
	LATER,
	OWN,
	PASSWORDS,
	PRICE_LIST,
	ROOT_GROUP,
	SITE,
	STORE,
	FakeNextcloud,
	FakeResponse,
	ScopeTestCase,
	accepted_scope,
	catalogue,
	ensure,
)

if TYPE_CHECKING:
	from scope_of_work.core_fields import ScopeItem
	from scope_of_work.scope_of_work.doctype.scope_of_work.scope_of_work import ScopeofWork
	from scope_of_work.scope_of_work.doctype.scope_of_work_settings.scope_of_work_settings import (
		ScopeofWorkSettings,
	)


class Tier(TypedDict):
	"""One tier of the phone's stacked list, as the client page's context holds it."""

	label: str
	boxes: list[dict[str, object]]


LETTERLESS = "_Test SOW No Letter"
STRAY = "_Test SOW Stray"
SHOP = "_Test SOW Shop"


def settings(**values: object) -> None:
	"""Change Scope of Work Settings through a save, so the cached copy the app reads is cleared."""
	doc = frappe.get_single("Scope of Work Settings")
	doc.update(values)
	doc.save()


class Install(ScopeTestCase):
	def test_every_fixture_field_is_installed_with_the_module(self) -> None:
		fixture = Path(scope.__file__).parent / "fixtures" / "custom_field.json"
		names = [row["fieldname"] for row in json.loads(fixture.read_text())]
		modules = frappe.get_all(
			"Custom Field", filters={"fieldname": ["in", names]}, fields=["fieldname", "module"], limit_page_length=0
		)
		self.assertEqual(len(modules), len(names))
		self.assertEqual({m.module for m in modules}, {"Scope of Work"})


class CataloguePaths(ScopeTestCase):
	def test_a_group_without_a_branch_letter_is_refused(self) -> None:
		ensure("Item Group", LETTERLESS, {"item_group_name": LETTERLESS, "parent_item_group": ROOT_GROUP})
		frappe.db.set_value("Item Group", LETTERLESS, "scope_branch_letter", "X")
		with self.assertRaises(frappe.ValidationError):
			scope.branch_of(LETTERLESS)

	def test_asking_for_an_option_brings_its_group(self) -> None:
		doc = self.new_scope()
		self.assertEqual(scope.add_items(doc, [HOSTED]), ["H1", "H1a", "H1b"])
		self.assertEqual(self.rows(doc)[HOSTED].rate, 150)

	def test_no_price_list_means_no_prices(self) -> None:
		doc = self.new_scope()
		doc.set("price_list", None)
		scope.add_items(doc, [SITE])
		self.assertEqual({row.rate for row in doc.items}, {0})

	def test_refresh_skips_groups_later_and_withdrawn_rows(self) -> None:
		doc = self.new_scope()
		scope.add_items(doc, [SITE, LATER])
		rows = self.rows(doc)
		rows[SITE].withdrawn = 1
		rows[SITE].rate = 1
		self.assertEqual(scope.refresh_rates(doc), 0)

	def test_stack_rules_skip_rows_with_no_catalogue_item(self) -> None:
		# A namespace, not frappe._dict: a dict's `items` is its method.
		doc = cast(
			"ScopeofWork",
			SimpleNamespace(
				items=[
					frappe._dict(scope_id="W1", item_code="", is_choice_group=0, stack="ERPNext"),
					frappe._dict(scope_id="W2", item_code=STRAY, is_choice_group=0, stack="ERPNext"),
					frappe._dict(scope_id="W3", item_code=SITE, is_choice_group=0, stack="WordPress"),
				]
			),
		)
		self.assertEqual(scope.apply_stack_rules(doc), [])

	def test_suggestions_skip_items_out_of_the_catalogue_and_repeat_reasons_once(self) -> None:
		catalogue(
			SHOP,
			GROUPS["W"],
			(FOUNDATION,),
			scope_suggests=[
				{"item": ANALYTICS, "reason": ""},
				{"item": SITE, "reason": "Out of the catalogue now."},
				{"item": FOUNDATION, "reason": "Already on the scope."},
			],
		)
		frappe.db.set_value("Item", SITE, "scope_enabled", 0)
		try:
			frappe.clear_document_cache("Item", SITE)
			doc = self.new_scope()
			scope.add_items(doc, [SHOP, PASSWORDS])
			found = scope.suggestions(doc)
			self.assertEqual([(s["item_code"], s["reasons"]) for s in found], [(ANALYTICS, [])])
		finally:
			frappe.db.set_value("Item", SITE, "scope_enabled", 1)
			frappe.clear_document_cache("Item", SITE)


class HighlightPaths(ScopeTestCase):
	def test_options_alternatives_and_items_already_settled(self) -> None:
		doc = self.new_scope()
		scope.add_items(doc, [HOSTED], requested=True)
		scope.add_items(doc, [LATER], recommended=True)
		rows = self.rows(doc)
		rows[OWN].opted_in = 1
		rows[HOSTED].requested = 1
		doc.items[0].requires = "I1"  # the group's own prerequisite is ticked with the option
		ticked = scope.opt_in_highlights(doc)
		self.assertEqual(ticked[:3], ["H1b", "I1", "F1"])
		self.assertFalse(rows[OWN].opted_in, "picking one option drops the other")
		self.assertFalse(rows[LATER].opted_in, "a later item is never opted in")

	def test_a_group_with_no_default_stays_open(self) -> None:
		doc = self.new_scope()
		scope.add_items(doc, [FOUNDATION], requested=True)
		self.assertEqual(scope.opt_in_highlights(doc), ["F1"])
		self.assertFalse(self.rows(doc)[OWN].opted_in)

	def test_a_group_with_an_option_already_taken_and_one_of_alternatives(self) -> None:
		doc = self.new_scope()
		scope.add_items(doc, [STORE])
		rows = self.rows(doc)
		rows[OWN].delivered = 1
		rows[FOUNDATION].delivered = 1
		rows[STORE].any_of, rows[STORE].requires = "W1, I1", ""
		rows[STORE].requested = 1
		self.assertEqual(scope.opt_in_highlights(doc), ["W2", "W1"])
		rows[SITE].opted_in = rows[STORE].opted_in = 0
		rows[INTAKE].opted_in = 1
		self.assertEqual(scope.opt_in_highlights(doc), ["W2"], "an alternative already taken")


class EstimateAndRevisionPaths(ScopeTestCase):
	def test_per_month_items_are_not_in_the_one_time_total(self) -> None:
		doc = accepted_scope(self, monthly=True)
		self.assertEqual(doc.total_price, 6000 + 2500 + 5000)
		self.assertEqual(doc.total_monthly, 150, "the hosted option is the monthly total")

	def test_revision_state(self) -> None:
		doc = cast("ScopeofWork", frappe.new_doc("Scope of Work"))
		self.assertEqual(scope.revision_state(doc), (0, False, []))
		doc = self.new_scope()
		scope.add_items(doc, [SITE])
		self.rows(doc)[OWN].default_option = 1
		doc.status = "Sent"
		doc.save()
		self.assertEqual(scope.revision_state(doc), (1, False, []))
		doc.status = "Draft"
		doc.save()
		doc.status = "Sent"
		doc.save()
		self.assertEqual(len(scope.recorded(doc)), 1, "sending again with nothing changed records nothing")
		self.rows(doc)[SITE].rate = 2750
		doc.save()
		scope.record_revision(doc)
		doc.reload()
		self.assertEqual(scope.revision_state(doc)[:2], (2, False))
		self.assertEqual(scope.revision_state(doc)[2], ["W1 Brochure Site: price INR 2,500.00 → INR 2,750.00."])


class PartyPaths(ScopeTestCase):
	def test_party_names(self) -> None:
		def display(**values: str) -> str:
			return scope.party_display(cast("ScopeofWork", frappe._dict(values)))

		self.assertEqual(display(party_type="", party=""), "")
		lead = frappe.get_doc({"doctype": "Lead", "lead_name": "SOW Person Lead"}).insert(ignore_permissions=True)
		self.assertEqual(display(party_type="Lead", party=cast("str", lead.name)), "SOW Person Lead")
		if not frappe.db.exists("Prospect", "SOW Prospect"):
			frappe.get_doc({"doctype": "Prospect", "company_name": "SOW Prospect", "company": COMPANY}).insert(
				ignore_permissions=True
			)
		self.assertEqual(display(party_type="Prospect", party="SOW Prospect"), "SOW Prospect")
		self.assertEqual(
			display(party_type="Customer", party=CUSTOMER),
			frappe.db.get_value("Customer", CUSTOMER, "customer_name"),
		)


class ControllerPaths(ScopeTestCase):
	def test_settings_defaults_and_blank_row_fields_are_filled(self) -> None:
		settings(signatory="A. Signer")
		try:
			doc = cast(
				"ScopeofWork",
				frappe.get_doc(
					{
						"doctype": "Scope of Work",
						"title": "Filled",
						"party_type": "Customer",
						"party": CUSTOMER,
						"company": COMPANY,
						"price_list": PRICE_LIST,
						"tax_note": "plus GST",
					}
				),
			)
			scope.add_items(doc, [SITE])
			self.rows(doc)[OWN].default_option = 1
			self.rows(doc)[SITE].branch = ""
			self.rows(doc)[SITE].item_name = ""
			doc.insert()
			self.assertEqual((doc.signatory, doc.tax_note), ("A. Signer", "plus GST"))
			self.assertEqual(self.rows(doc)[SITE].branch, GROUPS["W"])
			self.assertEqual(self.rows(doc)[SITE].item_name, "Brochure Site")
		finally:
			settings(signatory="")


class DraftPaths(ScopeTestCase):
	def test_nothing_to_quote(self) -> None:
		doc = self.new_scope()
		scope.add_items(doc, [ANALYTICS])
		for row in doc.items:
			row.required = 0
		self.rows(doc)[OWN].default_option = 1
		doc.save()
		with self.assertRaises(frappe.ValidationError):
			scope.make_drafts(doc)

	def test_an_optional_group_nobody_chose_gives_no_line(self) -> None:
		doc = self.new_scope()
		scope.add_items(doc, [SITE])
		for row in doc.items:
			row.required = 0
		self.rows(doc)[SITE].opted_in = 1
		self.rows(doc)[FOUNDATION].opted_in = 1
		self.rows(doc)[FOUNDATION].requires = ""
		self.rows(doc)[SITE].delivers = ""
		self.rows(doc)[SITE].note = "Needs the DNS records."
		doc.save()
		rows = scope.quote_rows(scope.build(doc))
		self.assertEqual([e.id for e, _alternative in rows], ["F1", "W1"])
		self.assertEqual(
			scope.describe(rows[1][0]), "<p><b>Built on:</b> WordPress</p><p><b>Note:</b> Needs the DNS records.</p>"
		)

	def test_files_are_replaced_not_piled_up(self) -> None:
		doc = self.new_scope()
		scope.add_items(doc, [SITE])
		self.rows(doc)[OWN].default_option = 1
		doc.save()
		scope.attach_files(doc)
		scope.attach_files(doc)
		files = frappe.get_all(
			"File", filters={"attached_to_doctype": "Scope of Work", "attached_to_name": doc.name}, pluck="name"
		)
		self.assertEqual(len(files), 3)


class DeliveryPaths(ScopeTestCase):
	def test_nothing_accepted_means_no_project(self) -> None:
		doc = self.new_scope()
		scope.add_items(doc, [ANALYTICS])
		for row in doc.items:
			row.required = 0
		doc.status = "Accepted"
		doc.save()
		with self.assertRaises(frappe.ValidationError):
			scope.make_project(doc)

	def test_a_delivered_prerequisite_has_no_task_to_wait_for(self) -> None:
		doc = self.new_scope()
		scope.add_items(doc, [SITE], requested=True)
		rows = self.rows(doc)
		rows[OWN].default_option = 1
		scope.opt_in_highlights(doc)
		rows[FOUNDATION].required = 0
		rows[FOUNDATION].opted_in = 0
		rows[FOUNDATION].delivered = 1
		doc.status = "Accepted"
		doc.save()
		name = scope.make_project(doc)
		site = frappe.get_all("Task", filters={"project": name, "subject": ["like", "W1 %"]}, pluck="name")[0]
		self.assertEqual(frappe.get_doc("Task", site).depends_on, [])

	def test_subscription_refusals_and_a_plan_reused(self) -> None:
		doc = accepted_scope(self, monthly=True)
		doc.party_type = "Lead"
		with self.assertRaises(frappe.ValidationError):
			scope.make_subscription(doc)
		doc.reload()
		doc.status = "Draft"
		with self.assertRaises(frappe.ValidationError):
			scope.make_subscription(doc)
		doc.reload()
		self.rows(doc)[HOSTED].rate = 0
		doc.save()
		with self.assertRaises(frappe.ValidationError):
			scope.make_subscription(doc)
		first = accepted_scope(self, monthly=True)
		second = accepted_scope(self, monthly=True)

		def plan_of(name: str) -> str:
			return frappe.get_doc("Subscription", name).plans[0].plan

		self.assertEqual(
			plan_of(scope.make_subscription(first)), plan_of(scope.make_subscription(second)), "the plan is reused"
		)


class ClientPagePaths(ScopeTestCase):
	def test_short_keys_and_box_notes(self) -> None:
		from scope_of_work.www import scope as page

		self.assertIsNone(page.find("short"))
		self.assertIsNone(page.find(None))
		doc = self.new_scope()
		scope.add_items(doc, [STORE, LATER])
		rows = self.rows(doc)
		rows[OWN].default_option = 1
		rows[SITE].delivered = 1
		rows[INTAKE].reason = "Your stock counts."
		doc.save()
		settings(client_page_intro="Tick what you want.")
		try:
			frappe.form_dict.key = scope.share_with_client(doc).split("key=")[1]
			context = page.get_context(frappe._dict())
		finally:
			settings(client_page_intro="")
		items = {i["id"]: i for i in cast("list[dict[str, object]]", context["items"])}
		self.assertEqual(context.intro, "Tick what you want.")
		self.assertEqual(items["W1"]["meta"], "Already delivered · needs F1")
		self.assertEqual(items["X1"]["meta"], "Later: not priced yet · needs I1")
		self.assertEqual(items["I1"]["meta"], "needs F1 · Your stock counts.")
		self.assertEqual(items["F1"]["meta"], "Required · needs H1")
		self.assertEqual(items["H1"]["meta"], "Required")
		self.assertEqual(items["I1"]["price"], "TBS")
		self.assertEqual(items["F1"]["price"], f"{doc.currency} 6,000.00", "the document's format, as in the total")
		# A phone's stacked tiers: the root group lists its options, the later item is marked.
		tiers = cast("list[Tier]", context["tiers"])
		boxes = {b["id"]: b for tier in tiers for b in tier["boxes"]}
		self.assertEqual(tiers[0]["label"], "TIER 0: ROOT")
		self.assertTrue(boxes["H1"]["options"])
		self.assertTrue(boxes["X1"]["later"])
		self.assertEqual(boxes["I1"]["needs"], "F1")
		self.assertNotIn("H1a", boxes)


class ImportPaths(ScopeTestCase):
	def base(self) -> importer.ImportData:
		return {
			"branches": [{"letter": "W", "name": "Web", "item_group": GROUPS["W"]}],
			"items": [{"code": SITE, "id": "W1", "name": "Site", "branch": "W", "stack": "WordPress"}],
			"scope": {"title": "Import refusals", "party": CUSTOMER, "company": COMPANY},
		}

	def test_refusals(self) -> None:
		data = self.base()
		data["items"][0]["branch"] = "Q"
		with self.assertRaises(frappe.ValidationError):
			importer.import_scope(data)
		data = self.base()
		data["items"][0]["requires"] = ["W9"]
		with self.assertRaises(frappe.ValidationError):
			importer.import_scope(data)
		data = self.base()
		data["items"][0]["requires"] = ["W2"]
		data["items"].append({"code": STORE, "id": "W2", "name": "Store", "branch": "W", "requires": ["W1"]})
		with self.assertRaises(frappe.ValidationError):
			importer.import_scope(data)

	def test_a_new_branch_group_is_created(self) -> None:
		group = "_Test SOW Imported Branch"
		if frappe.db.exists("Item Group", group):
			frappe.delete_doc("Item Group", group, force=True, ignore_permissions=True)
		data = self.base()
		data["branches"] = [{"letter": "W", "name": group, "colour": "#123456"}]
		data["parent_item_group"] = ROOT_GROUP
		data["items"][0]["code"] = "_Test SOW Imported Item"
		if frappe.db.exists("Item", "_Test SOW Imported Item"):
			frappe.delete_doc("Item", "_Test SOW Imported Item", force=True, ignore_permissions=True)
		data["uom"] = "_Test UOM"
		data["items"][0]["stack_rules"] = [{"when": "_Test SOW Imported When", "use": "_Test SOW Imported Use"}]
		name = importer.import_scope(data)
		self.assertTrue(frappe.db.exists("Scope Stack Component", "_Test SOW Imported Use"))
		self.assertEqual(
			[
				(r.when_present, r.use_stack)
				for r in cast("ScopeItem", frappe.get_doc("Item", "_Test SOW Imported Item")).scope_stack_rules
			],
			[("_Test SOW Imported When", "_Test SOW Imported Use")],
		)
		self.assertEqual(frappe.db.get_value("Item Group", group, "scope_branch_colour"), "#123456")
		self.assertEqual(frappe.db.get_value("Scope of Work", name, "title"), "Import refusals")


class FilingPaths(ScopeTestCase):
	def filed_scope(self) -> ScopeofWork:
		doc = self.new_scope()
		scope.add_items(doc, [SITE])
		self.rows(doc)[OWN].default_option = 1
		doc.save()
		return doc

	def test_settings_build_a_client_with_its_own_session(self) -> None:
		settings: ScopeofWorkSettings = cast("ScopeofWorkSettings", frappe.get_single("Scope of Work Settings"))
		settings.nextcloud_url = "https://cloud.example.com/"
		settings.nextcloud_user = "agent"
		settings.nextcloud_password = "secret"
		settings.save()
		try:
			client = filing.client_from_settings()
			self.assertEqual((client.base, client.session.auth), ("https://cloud.example.com", ("agent", "secret")))
			fake = FakeNextcloud()
			self.assertIs(filing.client_from_settings(fake).session, fake)
		finally:
			settings.nextcloud_url = settings.nextcloud_user = settings.nextcloud_password = ""
			settings.save()

	def test_a_named_folder_and_no_card(self) -> None:
		doc = self.filed_scope()
		doc.db_set("nextcloud_folder", "/Clients/Own Folder/")
		fake = FakeNextcloud()
		result = filing.file_scope(doc, filing.Nextcloud("https://cloud.example.com", "agent", "secret", fake))
		self.assertEqual((result["folder"], result["card"], result["attached"]), ("Clients/Own Folder", None, []))
		self.assertFalse(any(method in ("GET", "POST") for method, _url in fake.calls))

	def test_errors_from_nextcloud(self) -> None:
		doc = self.filed_scope()

		class Refusing(FakeNextcloud):
			def request(self, method: str, url: str, timeout: int, **kwargs: object) -> FakeResponse:
				return FakeResponse(403)

		with self.assertRaises(filing.NextcloudError) as caught:
			filing.file_scope(doc, filing.Nextcloud("https://cloud.example.com", "agent", "secret", Refusing()))
		self.assertEqual(str(caught.exception), "MKCOL https://cloud.example.com… answered 403")

		class Shrinking(FakeNextcloud):
			def request(self, method: str, url: str, timeout: int, **kwargs: object) -> FakeResponse:
				if method == "PUT":
					kwargs["data"] = cast("bytes", kwargs["data"])[:-1]
				return super().request(method, url, timeout, **kwargs)

		with self.assertRaises(filing.NextcloudError):
			filing.file_scope(doc, filing.Nextcloud("https://cloud.example.com", "agent", "secret", Shrinking()))

		class Sizeless(FakeNextcloud):
			def request(self, method: str, url: str, timeout: int, **kwargs: object) -> FakeResponse:
				if method == "PROPFIND":
					return FakeResponse(207, b'<d:multistatus xmlns:d="DAV:"/>')
				return super().request(method, url, timeout, **kwargs)

		with self.assertRaises(filing.NextcloudError):
			filing.file_scope(doc, filing.Nextcloud("https://cloud.example.com", "agent", "secret", Sizeless()))

	def test_card_ids(self) -> None:
		self.assertIsNone(filing.card_id(""))
		self.assertEqual(filing.card_id(" 12 "), 12)

	def test_folder_from_the_party(self) -> None:
		settings = cast("ScopeofWorkSettings", frappe._dict(nextcloud_base_folder=""))
		doc = cast("ScopeofWork", frappe._dict(nextcloud_folder="", prepared_for='A/B: "Shop", Inc', party="P"))
		self.assertEqual(filing.folder_for(doc, settings), "AB Shop")
		blank = cast("ScopeofWork", frappe._dict(nextcloud_folder="", prepared_for="", party=""))
		self.assertEqual(filing.folder_for(blank, settings), "")
