# Copyright 2026 Odoo Community Association (OCA)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from datetime import date

from odoo import api, fields, models

#: First date of the documents that cite the Testo Unico IVA (D.Lgs. 10/2026).
TU_IVA_START_DATE = date(2027, 1, 1)

#: Citations of the fiscal position notes shipped by ``l10n_it`` and the Testo
#: Unico IVA citation replacing them; a note edited by the user is not matched.
TU_IVA_NOTE_REFERENCES = {
    # intra
    (
        "Article 17, Paragraph 2 of Presidential Decree No. 633 dated "
        "October 26, 1972"
    ): "Article 64, Paragraph 2, of Legislative Decree No. 10 dated "
    "January 19, 2026",
    "art. 17, comma 2 del DPR 26/10/1972 n. 633": (
        "art. 64, comma 2, del D.Lgs. 10/2026"
    ),
    # split_payment_fiscal_position: the "ex" is dropped, the Testo Unico IVA
    # is in force
    "ex art.17-ter of the D.P.R. 633/1972": "art. 65 of the D.Lgs. 10/2026",
    "ex art.17-ter del D.P.R. 633/1972": "art. 65 del D.Lgs. 10/2026",
    # construction_fiscal_position
    "ex art.17, comma 6, letter a, DPR 633/1972": "art. 64, comma 6, letter a, "
    "D.Lgs. 10/2026",
    "ex art. 17, comma 6, lettera a, DPR 633/1972": "art. 64, comma 6, lettera "
    "a, D.Lgs. 10/2026",
}


class AccountMove(models.Model):
    _inherit = "account.move"

    # Note of the fiscal position, with the citation of the document date.
    l10n_it_tu_iva_note = fields.Html(
        compute="_compute_l10n_it_tu_iva_note",
        string="TU IVA note",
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

    def _l10n_it_tu_iva_law_reference(self, tax):
        """Law reference of ``tax`` to cite on this document."""
        self.ensure_one()
        return tax._l10n_it_tu_iva_law_reference(self._l10n_it_tu_iva_reference_date())

    @api.model
    def _l10n_it_tu_iva_start_date(self):
        """First date of the documents that cite the Testo Unico IVA.

        Kept as a method, so that another module can move the date.
        """
        return TU_IVA_START_DATE

    def _l10n_it_tu_iva_reference_date(self):
        """Date of the document the wording follows: the invoice date.

        The accounting date is only a fallback. A credit note follows the date
        of the invoice it corrects, so that a 2026 invoice keeps its wording
        when the credit note is issued in 2027.
        """
        self.ensure_one()
        move = self
        visited = self.browse()
        while move.reversed_entry_id and move.reversed_entry_id not in visited:
            visited |= move
            move = move.reversed_entry_id
        document_date = move.invoice_date or move.date or self.invoice_date or self.date
        return document_date or fields.Date.context_today(self)

    def _l10n_it_tu_iva_applies(self):
        """Whether the e-invoice of this document cites the Testo Unico IVA."""
        self.ensure_one()
        if self.company_id.account_fiscal_country_id.code != "IT":
            return False
        return (
            self._l10n_it_tu_iva_reference_date() >= self._l10n_it_tu_iva_start_date()
        )

    @api.model
    def _l10n_it_edi_grouping_function_tax_lines(self, base_line, tax_data):
        # Before 2027 use the reference kept in `l10n_it_law_reference_until_2026`.
        # It is part of the grouping key, so that taxes sharing a Natura but
        # citing different references produce distinct tax lines. The document is
        # taken from the base line, so the hook also works called on the model.
        res = super()._l10n_it_edi_grouping_function_tax_lines(base_line, tax_data)
        record = base_line.get("record")
        move = record.move_id if record else self
        if not res or move._l10n_it_tu_iva_applies():
            return res
        reference = tax_data["tax"].l10n_it_law_reference_until_2026
        if reference:
            res["l10n_it_law_reference"] = reference
        return res
