# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class AccountChartTemplate(models.AbstractModel):
    _inherit = "account.chart.template"

    def _post_load_data(self, template_code, company, template_data):
        # The Italian chart of accounts ships references of the repealed decrees:
        # move them as soon as the chart is loaded.
        res = super()._post_load_data(template_code, company, template_data)
        if template_code == "it":
            tax_model = self.env["account.tax"]
            taxes = tax_model._l10n_it_tu_iva_taxes_to_update(
                company or self.env.company
            )
            tax_model._l10n_it_tu_iva_update_law_references(taxes)
        return res
