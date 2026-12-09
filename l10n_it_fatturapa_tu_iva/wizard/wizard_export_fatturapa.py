# Copyright 2026 Odoo Community Association (OCA)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models

from odoo.addons.l10n_it_account.tools.account_tools import encode_for_export


class WizardExportFatturapa(models.TransientModel):
    _inherit = "wizard.export.fatturapa"

    def setDatiRiepilogo(self, invoice, body):
        # The reference of the document date is resolved here, once for each
        # tax: before 2027 the tax already cites the Testo Unico IVA and the
        # document cites the reference kept in `law_reference_until_2026`.
        # super() appends one DatiRiepilogo per tax line before every other
        # module appends its own entries, so the first ones of the list are the
        # document references. Only the entries of the tax lines are resolved:
        # entries appended by other modules keep the law reference of the tax.
        res = super().setDatiRiepilogo(invoice, body)
        for tax_line, riepilogo in zip(
            invoice.tax_line_ids, body.DatiBeniServizi.DatiRiepilogo
        ):
            tax = tax_line.tax_id
            reference = invoice._l10n_it_tu_iva_law_reference(tax)
            if reference:
                riepilogo.RiferimentoNormativo = encode_for_export(reference, 100)
        return res
