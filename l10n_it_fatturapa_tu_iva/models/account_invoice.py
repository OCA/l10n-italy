# Copyright 2026 Odoo Community Association (OCA)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from datetime import date

from odoo import api, fields, models

#: First date whose documents must cite the Testo Unico IVA
#: (D.Lgs. 19 January 2026, n. 10), in force from 1 January 2027.
TU_IVA_START_DATE = date(2027, 1, 1)


class AccountInvoice(models.Model):
    _inherit = "account.invoice"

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
        invoice = self
        visited = self.browse()
        while invoice.refund_invoice_id and invoice.refund_invoice_id not in visited:
            visited |= invoice
            invoice = invoice.refund_invoice_id
        # The dates are optional on a draft, where the document is dated today.
        return (
            invoice.date_invoice
            or invoice.date
            or fields.Date.context_today(invoice)
        )

    def _l10n_it_tu_iva_is_italian(self):
        """Whether the documents of this company follow the Italian VAT law."""
        self.ensure_one()
        # 12.0 has no account_tax_fiscal_country_id: the fiscal country is the
        # country of the company partner, or Italy for a foreign company that
        # issues its documents through an Italian tax representative or a
        # stable organisation in Italy.
        company = self.company_id
        return bool(
            company.partner_id.country_id.code == "IT"
            or company.fatturapa_tax_representative
            or company.fatturapa_stabile_organizzazione
        )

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
