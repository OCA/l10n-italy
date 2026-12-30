# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from datetime import date

from odoo import api, fields, models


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
        "l10n_it_edi_is_self_invoice",
        "company_id.account_fiscal_country_id",
    )
    @api.depends_context("lang")
    def _compute_l10n_it_tu_iva_note(self):
        # Citations of the fiscal position notes shipped by ``l10n_it`` and the
        # Testo Unico IVA citation replacing them; a note edited by the user is
        # not matched.
        note_references = {
            # intra
            (
                "Article 17, Paragraph 2 of Presidential Decree No. 633 dated "
                "October 26, 1972"
            ): "Article 64, Paragraph 2, of Legislative Decree No. 10 dated "
            "January 19, 2026",
            "art. 17, comma 2 del DPR 26/10/1972 n. 633": (
                "art. 64, comma 2, del D.Lgs. 10/2026"
            ),
            # split_payment_fiscal_position: the "ex" is dropped, the Testo
            # Unico IVA is in force
            "ex art.17-ter of the D.P.R. 633/1972": "art. 65 of the D.Lgs. 10/2026",
            "ex art.17-ter del D.P.R. 633/1972": "art. 65 del D.Lgs. 10/2026",
            # construction_fiscal_position
            "ex art.17, comma 6, letter a, DPR 633/1972": "art. 64, comma 6, "
            "letter a, D.Lgs. 10/2026",
            "ex art. 17, comma 6, lettera a, DPR 633/1972": "art. 64, comma 6, "
            "lettera a, D.Lgs. 10/2026",
        }
        for move in self:
            note = move.fiscal_position_id.note
            if note and move._l10n_it_tu_iva_applies():
                for legacy, reference in note_references.items():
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
        return date(2027, 1, 1)

    def _l10n_it_tu_iva_reference_date(self):
        """Date of the document the wording follows.

        The Testo Unico IVA citation follows the date printed on the document:
        the invoice date, or the accounting date for a self-invoice, because the
        e-invoice uses the accounting date for those documents. The wording
        follows the document that is issued, not the operation it refers to: a
        credit note dated 2027 for a 2026 invoice cites the Testo Unico IVA, as
        the Agenzia delle Entrate asks for the documents issued from 1 January
        2027. The accounting date is only a fallback when the invoice date is
        missing.
        """
        self.ensure_one()
        if self.l10n_it_edi_is_self_invoice:
            return self.date or fields.Date.context_today(self)
        return self.invoice_date or self.date or fields.Date.context_today(self)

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
        tax = tax_data["tax"]
        if tax.l10n_it_tu_iva_updated or tax.l10n_it_law_reference_until_2026:
            res["l10n_it_law_reference"] = tax.l10n_it_law_reference_until_2026 or False
        return res
