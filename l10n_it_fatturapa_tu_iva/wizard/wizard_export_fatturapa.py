# Copyright 2026 Odoo Community Association (OCA)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models

from odoo.addons.l10n_it_account.tools.account_tools import encode_for_export


class WizardExportFatturapa(models.TransientModel):
    _inherit = "wizard.export.fatturapa"

    @api.model
    def getAllTaxes(self, invoice):
        # The reference of the document date is resolved here, once for each
        # tax: before 2027 the tax already cites the Testo Unico IVA and the
        # document cites the reference kept in `law_reference_until_2026`.
        res = super().getAllTaxes(invoice)
        for tax in self.env["account.tax"].browse(res):
            tax_data = res[tax.id]
            reference = invoice._l10n_it_tu_iva_law_reference(tax)
            if reference:
                tax_data["RiferimentoNormativo"] = encode_for_export(reference, 100)
        return res
