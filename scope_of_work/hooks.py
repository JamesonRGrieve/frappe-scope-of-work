# SPDX-License-Identifier: AGPL-3.0-or-later
from . import __version__ as _version

app_name = "scope_of_work"
app_title = "Scope of Work"
app_publisher = "Zephyrex Technologies Limited"
app_description = "Per-client scopes of work as tech trees, built from a catalogue of billable ERPNext items"
app_email = "info@zephyrex.ca"
app_license = "AGPL-3.0-or-later"
app_version: str = _version

# bench reads the assignment as text and needs `required_apps = [`, so the type is declared on its own line.
required_apps: list[str]
required_apps = ["frappe", "erpnext"]

# Doctype controllers carry their fields' types (the TYPE_CHECKING blocks); exporting a doctype keeps them current.
export_python_type_annotations = True

# The catalogue lives on Item and Item Group: the scope_ fields ship as fixtures (App Map rule 6), so every migrate
# keeps them converged and uninstall removes them with the module.
fixtures: list[dict[str, object]] = [{"dt": "Custom Field", "filters": [["module", "=", "Scope of Work"]]}]

# The print format renders the scope through this method.
jinja: dict[str, list[str]] = {"methods": ["scope_of_work.printing.scope_html"]}
