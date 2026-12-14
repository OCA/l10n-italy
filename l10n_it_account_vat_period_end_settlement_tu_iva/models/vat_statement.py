# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class VatStatementReport(models.AbstractModel):
    _inherit = "report.l10n_it_account_vat_period_end_settlement.vat_statement"

    def _get_taxes_amounts(self, period_id, tax_ids=None, registry_type="customer"):
        # The amounts are computed for a whole period, so the reference is the
        # one of the last day of the period: a period ending in 2026 cites the
        # decree used before the Testo Unico IVA. The purchase section of the
        # report follows the same rule as the sale one.
        res = super()._get_taxes_amounts(period_id, tax_ids, registry_type)
        period = self.env["date.range"].browse(period_id)
        if not period:
            return res
        for tax in self.env["account.tax"].browse(tax_ids or []):
            reference = tax._l10n_it_tu_iva_law_reference(period.date_end)
            amounts = res.get(tax._get_tax_name())
            if reference and amounts:
                amounts["code"] = reference
        return res
