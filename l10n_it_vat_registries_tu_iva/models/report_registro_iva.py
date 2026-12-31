# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ReportRegistroIva(models.AbstractModel):
    _inherit = "report.l10n_it_vat_registries.report_registro_iva"

    def _get_registry_tax_name(self, tax, name, reference):
        """Keep the rate of a taxed tax, replacing the name of a 0% one."""
        if not reference:
            return name
        if tax.amount or tax.amount_type == "group":
            return f"{name} - {reference}"
        return reference

    def _get_tax_lines(self, move, data):
        # Each row is a document: the printed reference is the one the document
        # has to cite, so a registry cannot mix the references of two years in
        # the same row. The purchase registry follows the same rule as the sale
        # one, even if the reference is not required in the received invoices.
        inv_taxes, used_taxes = super()._get_tax_lines(move, data)
        for tax_item in inv_taxes:
            tax = tax_item["tax_rec"]
            reference = move._l10n_it_tu_iva_law_reference(tax)
            tax_item["tax_code_name"] = self._get_registry_tax_name(
                tax, tax_item["tax_code_name"], reference
            )
        return inv_taxes, used_taxes

    def _compute_totals_tax(self, tax, data):
        # The totals of the registry aggregate the documents of the whole
        # printed period: the reference of the last day of the period is the
        # one printed, so a period ending in 2026 cites the previous decree.
        res = super()._compute_totals_tax(tax, data)
        reference = tax._l10n_it_tu_iva_law_reference(
            fields.Date.to_date(data["to_date"])
        )
        if reference:
            res = (
                self._get_registry_tax_name(tax, res[0], reference),
                *res[1:],
            )
        return res
