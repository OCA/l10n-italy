# Copyright 2026 Nextev Srl
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class AccountMove(models.Model):
    _inherit = "account.move"

    def _l10n_it_edi_get_oss_line_values(
        self, aml, base_line, vat_tax, n7_tax, n22_tax
    ):
        """Remove the VAT from the unit price of OSS lines whose tax is
        included in price.

        Temporary fix, waiting for https://github.com/odoo/odoo/pull/311430
        in 18.0.
        """
        price_unit = base_line["price_unit"]
        taxes = base_line["tax_ids"]
        n7_line, vat_line = super()._l10n_it_edi_get_oss_line_values(
            aml, base_line, vat_tax, n7_tax, n22_tax
        )
        if n7_line["price_unit"] != price_unit:
            # The VAT has already been removed by Odoo.
            return [n7_line, vat_line]

        n7_line["price_unit"] = self.env[
            "account.tax"
        ]._adapt_price_unit_to_another_taxes(
            price_unit,
            base_line["product_id"],
            taxes,
            n7_tax,
            product_uom=base_line["product_uom_id"],
        )
        vat_line["price_unit"] = (
            n7_line["price_unit"]
            * (1 - (n7_line["discount"] / 100.0))
            * (vat_tax.amount / 100.0)
        )
        return [n7_line, vat_line]
