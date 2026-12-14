# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scope of Work's custom fields on core doctypes, as types: one TYPE_CHECKING subclass per doctype, declaring only
the `scope_` fields of `fixtures/custom_field.json`. Nothing here exists at run time; a document is cast to its class
(`cast("ScopeItem", doc)`). tests/test_core_fields.py keeps the classes and the fixtures in step."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from erpnext.setup.doctype.item_group.item_group import ItemGroup
	from erpnext.stock.doctype.item.item import Item
	from frappe.types import DF

	from scope_of_work.scope_of_work.doctype.scope_item_requirement.scope_item_requirement import (
		ScopeItemRequirement,
	)
	from scope_of_work.scope_of_work.doctype.scope_item_stack_rule.scope_item_stack_rule import ScopeItemStackRule
	from scope_of_work.scope_of_work.doctype.scope_item_suggestion.scope_item_suggestion import ScopeItemSuggestion

	class ScopeItem(Item):
		scope_acceptance: DF.SmallText | None
		scope_charge: DF.Literal["One-time", "Per month"]
		scope_choice_group: DF.Link | None
		scope_cost: DF.Currency
		scope_delivers: DF.LongText | None
		scope_enabled: DF.Check
		scope_hours: DF.Float
		scope_is_choice_group: DF.Check
		scope_later: DF.Check
		scope_note: DF.SmallText | None
		scope_provides: DF.SmallText | None
		scope_requires: DF.Table[ScopeItemRequirement]
		scope_required: DF.Check
		scope_stack: DF.Link | None
		scope_stack_rules: DF.Table[ScopeItemStackRule]
		scope_suggests: DF.Table[ScopeItemSuggestion]

	class ScopeItemGroup(ItemGroup):
		scope_branch_colour: DF.Color | None
		scope_branch_label: DF.Data | None
		scope_branch_letter: DF.Data | None
		scope_branch_order: DF.Int
