# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tests import tagged

from odoo.addons.l10n_it_edi.tests.common import TestItEdi

OLD_REFERENCE = "Art. 15 DPR 633/1972"
NEW_REFERENCE = "Art. 29, c. 1, D.Lgs. 10/2026"


@tagged("post_install_l10n", "post_install", "-at_install")
class TestVatStatementTuIva(TestItEdi):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # A sale and a purchase tax with a VAT account and a law reference: the
        # taxes of the chart with a law reference are the 0% ones, whose
        # settlement lines carry no VAT account and are not printed.
        cls.decree_tax = cls.company_data_2["default_tax_sale"].copy(
            {
                "name": "Test sale tax citing the decree",
                "l10n_it_law_reference": NEW_REFERENCE,
                "l10n_it_law_reference_until_2026": OLD_REFERENCE,
                "l10n_it_tu_iva_updated": True,
            }
        )
        cls.purchase_decree_tax = cls.company_data_2["default_tax_purchase"].copy(
            {
                "name": "Test purchase tax citing the decree",
                "l10n_it_law_reference": NEW_REFERENCE,
                "l10n_it_law_reference_until_2026": OLD_REFERENCE,
                "l10n_it_tu_iva_updated": True,
            }
        )
        cls.empty_previous_tax = cls.company_data_2["default_tax_sale"].copy(
            {
                "name": "Test sale tax without previous reference",
                "l10n_it_law_reference": NEW_REFERENCE,
                "l10n_it_law_reference_until_2026": False,
                "l10n_it_tu_iva_updated": True,
            }
        )
        cls.period_type = cls.env["date.range.type"].create(
            {"name": "Test VAT period", "allow_overlap": True}
        )

    def _create_period(self, date_start, date_end):
        return self.env["date.range"].create(
            {
                "name": date_start,
                "type_id": self.period_type.id,
                "date_start": date_start,
                "date_end": date_end,
            }
        )

    def _create_invoice(self, move_type, tax, invoice_date):
        invoice = (
            self.env["account.move"]
            .with_company(self.company)
            .create(
                {
                    "move_type": move_type,
                    "invoice_date": invoice_date,
                    "date": invoice_date,
                    "partner_id": self.italian_partner_a.id,
                    "invoice_line_ids": [
                        Command.create(
                            {
                                "name": "Line citing the decree",
                                "quantity": 1.0,
                                "price_unit": 100.0,
                                "tax_ids": [Command.set(tax.ids)],
                            }
                        )
                    ],
                }
            )
        )
        invoice.action_post()

    def _create_statement(self, period, invoice_date):
        # The reference is printed in the sale and in the purchase section, the
        # same logic applies to both.
        self._create_invoice("out_invoice", self.decree_tax, invoice_date)
        self._create_invoice("in_invoice", self.purchase_decree_tax, invoice_date)
        statement = (
            self.env["account.vat.period.end.statement"]
            .with_company(self.company)
            .create(
                {
                    "journal_id": self.company_data_2["default_journal_misc"].id,
                    "date": period.date_end,
                }
            )
        )
        period.vat_statement_id = statement
        statement.compute_amounts()
        return statement

    def _render_statement(self, statement):
        html, _report_type = (
            self.env["ir.actions.report"]
            .with_company(self.company)
            ._render_qweb_html(
                "l10n_it_account_vat_period_end_settlement.report_vat_statement",
                statement.ids,
            )
        )
        return html.decode()

    def test_settlement_up_to_2026(self):
        """A settlement of 2026 cites the decree used before 2027."""
        period = self._create_period("2026-12-01", "2026-12-31")
        statement = self._create_statement(period, "2026-12-15")

        html = self._render_statement(statement)
        # One sale and one purchase tax, both citing the same decree.
        self.assertEqual(html.count(OLD_REFERENCE), 2)
        self.assertNotIn(NEW_REFERENCE, html)

    def test_settlement_from_2027(self):
        """A settlement of 2027 cites the Testo Unico IVA."""
        period = self._create_period("2027-01-01", "2027-01-31")
        statement = self._create_statement(period, "2027-01-15")

        html = self._render_statement(statement)
        # One sale and one purchase tax, both citing the Testo Unico IVA.
        self.assertEqual(html.count(NEW_REFERENCE), 2)
        self.assertNotIn(OLD_REFERENCE, html)

    def test_settlement_without_previous_reference(self):
        """A tax without previous reference keeps its name up to 2026."""
        for date_start, date_end, invoice_date, expected in (
            ("2026-12-01", "2026-12-31", "2026-12-15", False),
            ("2027-01-01", "2027-01-31", "2027-01-15", True),
        ):
            period = self._create_period(date_start, date_end)
            self._create_invoice("out_invoice", self.empty_previous_tax, invoice_date)
            statement = (
                self.env["account.vat.period.end.statement"]
                .with_company(self.company)
                .create(
                    {
                        "journal_id": self.company_data_2["default_journal_misc"].id,
                        "date": period.date_end,
                    }
                )
            )
            period.vat_statement_id = statement
            statement.compute_amounts()
            html = self._render_statement(statement)
            if expected:
                self.assertIn(NEW_REFERENCE, html)
            else:
                self.assertNotIn(NEW_REFERENCE, html)
                self.assertIn(self.empty_previous_tax.name, html)
