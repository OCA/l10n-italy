# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tests import tagged

from odoo.addons.l10n_it_edi.tests.common import TestItEdi

OLD_REFERENCE = "Art. 15 DPR 633/1972"
NEW_REFERENCE = "Art. 29, c. 1, D.Lgs. 10/2026"


@tagged("post_install_l10n", "post_install", "-at_install")
class TestRegistroIvaTuIva(TestItEdi):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        chart = cls.env["account.chart.template"].with_company(cls.company)
        # Taxes of the Italian chart citing the decree replaced by the Testo
        # Unico IVA, updated by the dependency, and the ordinary rate of the
        # same chart, which has no law reference.
        cls.decree_tax = chart.ref("00v")
        cls.purchase_decree_tax = chart.ref("00art15a")
        cls.plain_tax = chart.ref("22v")
        cls.plain_purchase_tax = chart.ref("22am")
        cls.sale_registry = cls._create_registry("sale_registry", "customer")
        cls.purchase_registry = cls._create_registry("purchase_registry", "supplier")

    @classmethod
    def _create_registry(cls, name, layout_type):
        journal = (
            cls.company_data_2["default_journal_sale"]
            if layout_type == "customer"
            else cls.company_data_2["default_journal_purchase"]
        )
        return (
            cls.env["account.tax.registry"]
            .with_company(cls.company)
            .create(
                {
                    "name": name,
                    "layout_type": layout_type,
                    "journal_ids": [Command.set(journal.ids)],
                }
            )
        )

    def _create_invoice(self, move_type, invoice_date, booking_date):
        """Document with a tax citing the decree and a tax without reference.

        The booking date is passed explicitly: a document dated 2026 can be
        booked in 2027.
        """
        purchase = move_type == "in_invoice"
        decree_tax = self.purchase_decree_tax if purchase else self.decree_tax
        plain_tax = self.plain_purchase_tax if purchase else self.plain_tax
        invoice = (
            self.env["account.move"]
            .with_company(self.company)
            .create(
                {
                    "move_type": move_type,
                    "invoice_date": invoice_date,
                    "date": booking_date,
                    "partner_id": self.italian_partner_a.id,
                    "invoice_line_ids": [
                        Command.create(
                            {
                                "name": "Line citing the decree",
                                "quantity": 1.0,
                                "price_unit": 100.0,
                                "tax_ids": [Command.set(decree_tax.ids)],
                            }
                        ),
                        Command.create(
                            {
                                "name": "Line without law reference",
                                "quantity": 1.0,
                                "price_unit": 100.0,
                                "tax_ids": [Command.set(plain_tax.ids)],
                            }
                        ),
                    ],
                }
            )
        )
        invoice.action_post()
        return invoice

    def _render_registry(self, registry, date_start, date_end, only_totals=False):
        wizard = (
            self.env["wizard.registro.iva"]
            .with_company(self.company)
            .create(
                {
                    "from_date": date_start,
                    "to_date": date_end,
                    "tax_registry_id": registry.id,
                    "layout_type": registry.layout_type,
                    "fiscal_page_base": 0,
                    "only_totals": only_totals,
                }
            )
        )
        wizard.on_change_tax_registry_id()
        data = wizard.print_registro()["context"]["report_action"]["data"]
        report = self.env["ir.actions.report"].search(
            [("report_name", "=", "l10n_it_vat_registries.report_registro_iva")]
        )
        html, _report_type = report.with_company(self.company)._render_qweb_html(
            "l10n_it_vat_registries.report_registro_iva", data["ids"], data
        )
        return html.decode()

    def test_rows_cite_the_reference_of_the_document(self):
        """Each row of the registry cites the reference of its document."""
        # A sale and a purchase document dated in 2026 and booked in 2027: only
        # the date of the document can print the decree in the row.
        self._create_invoice("out_invoice", "2026-12-20", "2027-01-01")
        self._create_invoice("in_invoice", "2026-12-20", "2027-01-01")

        html = self._render_registry(self.sale_registry, "2027-01-01", "2027-01-01")
        self.assertIn(OLD_REFERENCE, html)

        # The purchase registry follows the same rule, even if the reference is
        # not required in the electronic invoice of the received document.
        html = self._render_registry(self.purchase_registry, "2027-01-01", "2027-01-01")
        self.assertIn(OLD_REFERENCE, html)

    def test_totals_cite_the_reference_of_the_last_day(self):
        """The totals cite the reference of the last day of the period."""
        # The period starts in 2026 and ends in 2027: neither the documents nor
        # the first day of the period can print the Testo Unico IVA reference.
        self._create_invoice("out_invoice", "2026-12-20", "2026-12-31")
        self._create_invoice("in_invoice", "2026-12-20", "2026-12-31")

        html = self._render_registry(
            self.sale_registry, "2026-12-31", "2027-01-01", only_totals=True
        )
        self.assertIn(NEW_REFERENCE, html)
        self.assertNotIn(OLD_REFERENCE, html)
        # A tax without a law reference keeps its name.
        self.assertIn(self.plain_tax.name, html)

        html = self._render_registry(
            self.purchase_registry, "2026-12-31", "2027-01-01", only_totals=True
        )
        self.assertIn(NEW_REFERENCE, html)
        self.assertNotIn(OLD_REFERENCE, html)
        self.assertIn(self.plain_purchase_tax.name, html)
