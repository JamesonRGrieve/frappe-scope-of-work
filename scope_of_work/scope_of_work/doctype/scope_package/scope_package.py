# SPDX-License-Identifier: AGPL-3.0-or-later
from frappe.model.document import Document


class ScopePackage(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		from scope_of_work.scope_of_work.doctype.scope_package_item.scope_package_item import ScopePackageItem

		description: DF.SmallText
		items: DF.Table[ScopePackageItem]
		package_name: DF.Data
	# end: auto-generated types

	pass
