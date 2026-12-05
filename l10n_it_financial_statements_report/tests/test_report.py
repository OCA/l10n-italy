#  Copyright 2023 Simone Rubino - TAKOBI
#  Copyright 2023 Simone Rubino - Aion Tech
#  License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from datetime import timedelta
from io import BytesIO

import openpyxl

from odoo import tests
from odoo.tools.safe_eval import safe_eval

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tests.tagged("post_install", "-at_install")
class TestReport(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.customer = cls.env["res.partner"].create(
            {
                "name": "Test Customer",
            }
        )

        cls.product = cls.env["product.product"].create(
            {
                "name": "Test Product",
            }
        )

        cls.posted_invoice = cls.init_invoice(
            "out_invoice",
            partner=cls.customer,
            products=cls.product,
            post=True,
        )

        account = cls.posted_invoice.invoice_line_ids.account_id
        # Do not use entire account code, so it does not cause false positives
        # when looking for the account code in the reports
        group_code = account.code[:-1]
        cls.account_group = cls.env["account.account"].create(
            {
                "name": "Test Group",
                "code": group_code,
                "account_type": account.account_type,
            }
        )
        account.parent_id = cls.account_group

    def _get_report_action(self, wizard_values, report_type):
        wizard_action = self.env.ref(
            "l10n_it_financial_statements_report.action_financial_statements_wizard"
        )
        wizard_model = wizard_action.res_model
        wizard_context = safe_eval(wizard_action.context) or {}

        wiz = (
            self.env[wizard_model]
            .with_context(
                discard_logo_check=True,
                **wizard_context,
            )
            .create(wizard_values)
        )
        if report_type == "pdf":
            report_action = wiz.button_export_pdf()
        elif report_type == "xlsx":
            report_action = wiz.button_export_xlsx()
        else:
            raise ValueError(f"Report Type {report_type} not supported")
        return report_action

    def _render_report(self, report, report_data, report_type, wizard_ids):
        if report_type == "pdf":
            report_content, report_type = report._render_qweb_pdf(
                report,
                res_ids=wizard_ids,
                data=report_data,
            )
            report_content = report_content.decode()
        elif report_type == "xlsx":
            report_content, report_type = report._render_xlsx(
                report,
                wizard_ids,
                report_data,
            )
        else:
            raise ValueError(f"Report Type {report_type} not supported")
        return report_content

    def _get_report_content(self, wizard_values, report_type="pdf"):
        """Get the PDF content from the wizard created with `wizard_values`."""
        report_action = self._get_report_action(wizard_values, report_type)

        # Get the Report from the Report Action
        report_name = report_action["report_name"]
        context = report_action["context"]
        wizard_ids = context["active_ids"]
        report = self.env["ir.actions.report"]._get_report_from_name(report_name)
        report = report.with_context(**context)
        report_data = report_action["data"]

        report_content = self._render_report(
            report, report_data, report_type, wizard_ids
        )

        return report_content

    def test_hide_accounts_codes(self):
        """The Account Code is hidden
        when `hide_accounts_codes` is enabled.
        """
        # Arrange
        invoice = self.posted_invoice
        account = invoice.invoice_line_ids.account_id
        # pre-condition: An Invoice is posted
        self.assertEqual(invoice.state, "posted")

        # Act: Print the Report containing the Invoice,
        # enabling `hide_accounts_codes`
        one_day = timedelta(days=1)
        report_content = self._get_report_content(
            {
                "financial_statements_report_type": "profit_loss",
                "hide_accounts_codes": True,
                "date_from": invoice.invoice_date - one_day,
                "date_to": invoice.invoice_date + one_day,
            }
        )

        # Assert: The Account Code is hidden
        self.assertNotIn(account.code, report_content)
        self.assertIn(account.name, report_content)

    def test_show_accounts_codes(self):
        """The Account Code is shown
        when `hide_accounts_codes` is disabled (default value).
        """
        # Arrange
        invoice = self.posted_invoice
        account = invoice.invoice_line_ids.account_id
        # pre-condition: An Invoice is posted
        self.assertEqual(invoice.state, "posted")

        # Act: Print the Report containing the Invoice
        one_day = timedelta(days=1)
        report_content = self._get_report_content(
            {
                "financial_statements_report_type": "profit_loss",
                "date_from": invoice.invoice_date - one_day,
                "date_to": invoice.invoice_date + one_day,
            }
        )

        # Assert: The Account Code is shown
        self.assertIn(account.code, report_content)
        self.assertIn(account.name, report_content)

    def test_xlsx(self):
        # Arrange
        invoice = self.posted_invoice
        # pre-condition: An Invoice is posted
        self.assertEqual(invoice.state, "posted")

        # Act: Print the XLSX Report containing the Invoice
        one_day = timedelta(days=1)
        report_content = self._get_report_content(
            {
                "financial_statements_report_type": "profit_loss",
                "date_from": invoice.invoice_date - one_day,
                "date_to": invoice.invoice_date + one_day,
            },
            report_type="xlsx",
        )
        workbook = openpyxl.load_workbook(BytesIO(report_content))
        sheet = workbook.worksheets[0]

        # Assert
        account_group = self.account_group
        # openpyxl rows and columns start from 1
        code_column_index, name_column_index, amount_column_index = 4, 5, 6
        # Group line
        group_row_index = 12
        self.assertEqual(
            sheet.cell(group_row_index, code_column_index).value,
            account_group.code,
        )
        self.assertEqual(
            sheet.cell(group_row_index, name_column_index).value, account_group.name
        )
        self.assertEqual(
            sheet.cell(group_row_index, amount_column_index).value,
            invoice.amount_untaxed,
        )
        # Account line
        account_row_index = 13
        account = invoice.invoice_line_ids.account_id
        self.assertEqual(account_group, account.parent_id)
        self.assertEqual(
            sheet.cell(account_row_index, code_column_index).value, account.code
        )
        self.assertEqual(
            sheet.cell(account_row_index, name_column_index).value, account.name
        )
        self.assertEqual(
            sheet.cell(account_row_index, amount_column_index).value,
            invoice.amount_untaxed,
        )
        # Totals line
        totals_row_index = 15
        account = invoice.invoice_line_ids.account_id
        self.assertEqual(account_group, account.parent_id)
        total_string = sheet.cell(totals_row_index, code_column_index).value
        self.assertIn(str(invoice.amount_untaxed), total_string)
