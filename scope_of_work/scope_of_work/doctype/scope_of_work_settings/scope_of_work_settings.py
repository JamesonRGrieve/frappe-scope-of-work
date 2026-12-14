# SPDX-License-Identifier: AGPL-3.0-or-later
from frappe.model.document import Document


class ScopeofWorkSettings(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		assumptions: DF.LongText | None
		changes: DF.LongText | None
		client_page_intro: DF.SmallText | None
		exclusions: DF.LongText | None
		nextcloud_base_folder: DF.Data | None
		nextcloud_password: DF.Password | None
		nextcloud_url: DF.Data | None
		nextcloud_user: DF.Data | None
		provides_general: DF.SmallText | None
		signatory: DF.Data | None
		tax_note: DF.Data | None
	# end: auto-generated types

	pass
