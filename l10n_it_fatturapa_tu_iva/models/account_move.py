# Copyright 2026 Odoo Community Association (OCA)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from datetime import date

from odoo import api, fields, models

#: First date whose documents must cite the Testo Unico IVA
#: (D.Lgs. 19 January 2026, n. 10), in force from 1 January 2027.
TU_IVA_START_DATE = date(2027, 1, 1)

#: Citations of the notes of the Italian fiscal positions, whose text is
#: printed on the invoice, and the Testo Unico IVA citation replacing them.
#: Only the citations shipped by the Italian localization are matched: a note
#: edited by the user, or whose Testo Unico IVA article is not mapped here
#: (split payment, construction), is printed as it is.
TU_IVA_NOTE_REFERENCES = {
    # Fiscal position "intra" (art. 17, c. 2, D.P.R. 633/1972 -> art. 64, c. 2)
    "art. 17, comma 2 del DPR 26/10/1972 n. 633": (
        "art. 64, comma 2, del D.Lgs. 10/2026"
    ),
}


class AccountMove(models.Model):
    _inherit = "account.move"

    # Note of the fiscal position as printed on the invoice, citing the Testo
    # Unico IVA from 2027. An HTML field as the fiscal position note it is
    # computed from, which is already sanitized, so the printed note keeps its
    # formatting.
    l10n_it_tu_iva_note = fields.Html(
        compute="_compute_l10n_it_tu_iva_note",
        string="TU IVA note",
        sanitize=False,
    )

    @api.depends(
        "fiscal_position_id.note",
        "invoice_date",
        "date",
        "reversed_entry_id.invoice_date",
        "company_id.account_fiscal_country_id",
    )
    @api.depends_context("lang")
    def _compute_l10n_it_tu_iva_note(self):
        for move in self:
            note = move.fiscal_position_id.note
            if note and move._l10n_it_tu_iva_applies():
                for legacy, reference in TU_IVA_NOTE_REFERENCES.items():
                    note = note.replace(legacy, reference)
            move.l10n_it_tu_iva_note = note

    @api.model
    def _l10n_it_tu_iva_start_date(self):
        """First date of documents that have to cite the Testo Unico IVA.

        Kept as a method so that another module (or a specific company rule)
        can move the date without touching this one.
        """
        return TU_IVA_START_DATE

    def _l10n_it_tu_iva_reference_date(self):
        """Date of the document the invoice wording refers to.

        A credit note keeps the wording of the document it corrects: until
        2027 invoices dated 31/12/2026 can be issued and received, and a credit
        note issued in 2027 for a 2026 invoice must still cite the D.P.R.
        633/1972. The invoice date is used, not the date the document is sent
        to the SdI, and neither the accounting date.
        """
        self.ensure_one()
        move = self
        visited = self.browse()
        while move.reversed_entry_id and move.reversed_entry_id not in visited:
            visited |= move
            move = move.reversed_entry_id
        return move.invoice_date or move.date

    def _l10n_it_tu_iva_is_italian(self):
        """Whether the documents of this company follow the Italian VAT law."""
        self.ensure_one()
        return self.company_id.account_fiscal_country_id.code == "IT"

    def _l10n_it_tu_iva_applies(self):
        """Whether the e-invoice of this document cites the Testo Unico IVA."""
        self.ensure_one()
        if not self._l10n_it_tu_iva_is_italian():
            return False
        return (
            self._l10n_it_tu_iva_reference_date() >= self._l10n_it_tu_iva_start_date()
        )

    def _l10n_it_tu_iva_law_reference(self, tax):
        """Law reference of a tax to cite on this document."""
        self.ensure_one()
        if self._l10n_it_tu_iva_is_italian() and not self._l10n_it_tu_iva_applies():
            # The law reference already cites the Testo Unico IVA: a document
            # dated before 2027 cites the reference kept for those years.
            return tax.law_reference_until_2026 or tax.law_reference
        return tax.law_reference
