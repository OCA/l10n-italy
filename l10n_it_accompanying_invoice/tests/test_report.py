# Copyright 2020 Simone Vanin - Agile Business Group
# Copyright 2023 Simone Rubino - Aion Tech
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestReport(AccountTestInvoicingCommon):
    def test_report(self):
        invoice = self.init_invoice(
            "out_invoice",
        )

        html = self.env["ir.actions.report"]._render_qweb_html(
            "l10n_it_accompanying_invoice.shipping_invoice_template",
            [invoice.id],
        )
        self.assertTrue(html)

    def test_report_only_on_customer_invoices(self):
        """The shipping invoice is printed only from customer invoices,
        by the same users as the standard invoice."""
        report = self.env.ref("l10n_it_accompanying_invoice.shipping_invoice_report")
        moves = {
            move_type: self.init_invoice(move_type, products=self.product_a)
            for move_type in ("out_invoice", "out_refund", "in_invoice", "in_refund")
        }
        moves["entry"] = self.env["account.move"].create({"move_type": "entry"})
        for move_type, move in moves.items():
            with self.subTest(move_type=move_type):
                valid_reports = report.get_valid_action_reports(
                    "account.move", move.ids
                )
                self.assertEqual(
                    bool(valid_reports), move_type in ("out_invoice", "out_refund")
                )
        self.assertEqual(
            report.groups_id,
            self.env.ref("account.group_account_invoice")
            | self.env.ref("account.group_account_readonly"),
        )
