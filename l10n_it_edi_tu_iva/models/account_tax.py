# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import re

from odoo import api, fields, models


class AccountTax(models.Model):
    _inherit = "account.tax"

    l10n_it_law_reference_until_2026 = fields.Char(
        string="Law Reference until 2026",
        size=100,
        help="Reference cited by the documents dated before the Testo Unico IVA "
        "applies. It is filled from the law reference of the tax, or from its "
        "name when that cites a replaced decree, once: a wording already stored "
        "here is kept.",
    )
    l10n_it_tu_iva_updated = fields.Boolean(
        string="TU IVA reference updated",
        readonly=True,
        help="The module moved the law reference of the tax to the Testo Unico "
        "IVA and stored the previous wording in Law Reference until 2026.",
    )

    def _l10n_it_tu_iva_law_reference(self, reference_date):
        """Law reference of the tax to cite on a document of a given date.

        The documents dated before the Testo Unico IVA applies cite the
        reference kept in ``l10n_it_law_reference_until_2026``, because the law
        reference of the tax already cites the Testo Unico IVA. A tax without
        that field (e.g. a tax created after the installation) keeps citing its
        law reference: the module never guesses the previous wording.
        """
        self.ensure_one()
        start_date = self.env["account.move"]._l10n_it_tu_iva_start_date()
        if (
            self.company_id.account_fiscal_country_id.code == "IT"
            and reference_date >= start_date
        ):
            return self.l10n_it_law_reference
        if self.l10n_it_tu_iva_updated or self.l10n_it_law_reference_until_2026:
            return self.l10n_it_law_reference_until_2026 or False
        return self.l10n_it_law_reference

    def _l10n_it_tu_iva_cites_repealed_decree(self, reference_text):
        """Whether ``reference_text`` cites a decree replaced by the Testo Unico IVA."""
        if not reference_text:
            return False
        return bool(
            re.search(
                r"\b(?:633\s*/\s*(?:1972|72)|331\s*/\s*(?:1993|93)"
                r"|41\s*/\s*(?:1995|95))\b"
                r"|\b(?:1972\s*,?\s*n\.?\s*633|1993\s*,?\s*n\.?\s*331"
                r"|1995\s*,?\s*n\.?\s*41)\b"
                r"|\b(?:d\.?\s*p\.?\s*r\.?|decreto\s+del\s+presidente\s+"
                r"della\s+repubblica)\s*(?:n\.?\s*)?633\b"
                r"|\b(?:d\.?\s*l\.?\s*(?:gs\.?)?|decreto\s+legge"
                r"|decreto-legge)\s*(?:n\.?\s*)?331\b"
                r"|\b(?:d\.?\s*l\.?\s*gs\.?|decreto\s+legislativo)\s*"
                r"(?:n\.?\s*)?41\b[^.;]{0,20}\b1995\b",
                reference_text,
                re.IGNORECASE,
            )
        )

    def _l10n_it_tu_iva_cites_tu_iva(self, reference_text):
        """Whether ``reference_text`` already cites the Testo Unico IVA."""
        if not reference_text:
            return False
        decree = (
            r"\b(?:d\.?\s*l\.?\s*(?:gs|vo)\.?|decreto\s+legislativo"
            r"|legislative\s+decree)"
        )
        gap = r"(?:[^.;]|(?<=\d)\.(?=\d))"
        return bool(
            re.search(
                r"testo\s+unico\s+(?:(?:delle\s+disposizioni\s+legislative\s+)?"
                r"(?:in\s+materia\s+di\s+|(?:sull|dell).\s*))?"
                r"(?:i\.?v\.?a\b|imposta\s+sul\s+valore\s+aggiunto)"
                r"|\bt\.?\s*u\.?\s*i\.?v\.?a\b"
                rf"|{decree}\s*(?:n\.?\s*)?10\s*/\s*2026\b"
                rf"|{decree}\s*{gap}{{0,100}}?"
                rf"(?:(?:n\.?|no\.?|num\.?)\s*10\b{gap}{{0,40}}\b2026\b"
                r"|\b2026\b[^.;]{0,40}(?:n\.?|no\.?)?\s*10\b"
                r"|\b10\s+(?:del|of)\s+2026\b)",
                reference_text,
                re.IGNORECASE,
            )
        )

    def _l10n_it_tu_iva_get_tu_iva_reference(self):
        """Testo Unico IVA reference replacing the law reference of the tax.

        The article comes from the exoneration code alone, so it does not depend
        on how the current wording is written. ``None`` when the code has no
        single article, or when the wording cites the Testo Unico IVA already:
        the update was done, or the user refined the reference.
        """
        self.ensure_one()
        # Reference to cite in ``RiferimentoNormativo`` for each exoneration
        # code, from the D.P.R. 633/1972 to the Testo Unico IVA, transcribed from
        # the articles and cross-checked with their published cross-reference
        # tables. They are kept latin-1 and under 100 characters (the limit of
        # ``l10n_it_edi``): hence the short form, without the en dash of the
        # official wordings.
        #
        # ``N2.1``, ``N2.2``, ``N3.6`` and ``N7`` are left to the user: their
        # article depends on the operation. ``N3.2``, ``N3.4``, ``N4`` and
        # ``N5`` cite all the articles of the code, because the operation
        # determines the article among them. ``N6.5``, ``N6.6`` and ``N6.8``
        # are not mapped either: the technical specifications 1.10 still list
        # those codes, and the article of the operation has to be set on the
        # tax.
        references = {
            "N1": "Art. 29, c. 1, D.Lgs. 10/2026",
            "N3.1": "Art. 45, c. 1, D.Lgs. 10/2026",
            "N3.2": "Artt. 39, 40, 41 e 43, D.Lgs. 10/2026",
            "N3.3": "Art. 50, c. 1, D.Lgs. 10/2026",
            "N3.4": "Artt. 48, 49 e 52, D.Lgs. 10/2026",
            "N3.5": "Art. 45, c. 1, lett. d) e c. 2, D.Lgs. 10/2026",
            "N4": "Artt. 37 e 38, D.Lgs. 10/2026",
            "N5": "Artt. 141 e 143-148, D.Lgs. 10/2026",
            "N6.1": "Art. 139, cc. 7-8, D.Lgs. 10/2026",
            "N6.2": "Art. 64, c. 5, D.Lgs. 10/2026",
            "N6.3": "Art. 64, c. 6, lett. a), D.Lgs. 10/2026",
            "N6.4": "Art. 64, c. 6, lett. b), D.Lgs. 10/2026",
            "N6.7": "Art. 64, c. 6, lett. c), D.Lgs. 10/2026",
            "N6.9": "Art. 64, cc. 6-7, D.Lgs. 10/2026",
        }
        reference = references.get(self.l10n_it_exempt_reason)
        if not reference:
            return None
        reference_text = self.l10n_it_law_reference or self.name
        if self._l10n_it_tu_iva_cites_tu_iva(reference_text):
            return None
        return reference

    @api.model
    def _l10n_it_tu_iva_taxes_to_update(self, company=None):
        """Italian taxes with an exoneration code, archived included.

        The citation may be in the name of the tax, with the reference empty.
        """
        domain = [
            ("country_id.code", "=", "IT"),
            ("l10n_it_exempt_reason", "!=", False),
        ]
        if company:
            domain = [*self._check_company_domain(company), *domain]
        return self.with_context(active_test=False).search(domain)

    @api.model
    def _l10n_it_tu_iva_update_chart_taxes(self, company=None):
        """Update the taxes loaded by the Italian chart.

        A tax the module already updated is skipped, so a chart reload does not
        touch a wording refined by the user.
        """
        taxes = self._l10n_it_tu_iva_taxes_to_update(company)
        taxes = taxes.filtered(lambda tax: not tax.l10n_it_tu_iva_updated)
        self._l10n_it_tu_iva_update_law_references(taxes)

    @api.model
    def _l10n_it_tu_iva_update_law_references(self, taxes=None):
        """Cite the Testo Unico IVA in the law reference of the taxes.

        The wording of the documents dated before 2027 is kept, once, in
        ``l10n_it_law_reference_until_2026``. Archived taxes are updated too.
        """
        if taxes is None:
            taxes = self._l10n_it_tu_iva_taxes_to_update()
        for tax in taxes:
            reference = tax._l10n_it_tu_iva_get_tu_iva_reference()
            if not reference:
                continue
            values = {
                "l10n_it_law_reference": reference,
                "l10n_it_tu_iva_updated": True,
            }
            # The wording used before 2027 is copied once: a copy already there,
            # written by a previous run or by the user, is never overwritten.
            if not tax.l10n_it_law_reference_until_2026:
                previous_reference = tax.l10n_it_law_reference
                if not previous_reference and tax._l10n_it_tu_iva_cites_repealed_decree(
                    tax.name
                ):
                    previous_reference = tax.name
                if previous_reference:
                    values["l10n_it_law_reference_until_2026"] = previous_reference
            tax.write(values)
