# Copyright 2026 Openindustry.it
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import json
from unittest.mock import patch

import requests
from freezegun import freeze_time

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tools import file_open, mute_logger

from odoo.addons.l10n_it_edi.tests.common import TestItEdi

REQUEST = "odoo.addons.l10n_it_edi_openapi.models.res_company.requests.request"
LOGGER = "odoo.addons.l10n_it_edi_openapi.models.account_move"
FILENAME = "IT01234567890_FPR01.xml"


@tagged("post_install_l10n", "post_install", "-at_install")
class TestOpenapi(TestItEdi):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company.write(
            {
                "l10n_it_edi_use_openapi": True,
                "l10n_it_edi_openapi_mode": "test",
                "l10n_it_edi_openapi_token": "token",
                "l10n_it_edi_openapi_receive_from": "2026-01-01",
            }
        )
        cls.proxy_user.unlink()
        with file_open(f"l10n_it_edi/tests/import_xmls/{FILENAME}", "rb") as file:
            cls.bill_content = file.read()

    def setUp(self):
        super().setUp()
        # l10n_it_edi commits after updating the state of each invoice
        patcher = patch.object(self.env.cr, "commit")
        patcher.start()
        self.addCleanup(patcher.stop)

    def _create_invoice(self, partner=None):
        return self.init_invoice(
            "out_invoice",
            partner=partner or self.italian_partner_a,
            company=self.company,
            amounts=[1000],
            taxes=self.default_tax,
            post=True,
        )

    def _mock(self, answers):
        """Answer to each path with (status, content), or 404 if not expected."""

        def request(method, url, params=None, **kwargs):
            self.assertEqual(kwargs["headers"]["Authorization"], "Bearer token")
            path = url.removeprefix("https://test.sdi.openapi.it/")
            status, content = answers.get(path, (404, "Not found"))
            if path == "invoices" and params and status == 200:
                # One invoice in each page
                page = params["page"]
                has_more = page < len(content)
                content = {"data": content[page - 1 : page], "hasMore": has_more}
            response = requests.Response()
            response.status_code = status
            response._content = (
                content if isinstance(content, bytes) else json.dumps(content).encode()
            )
            return response

        return patch(REQUEST, side_effect=request)

    def _send(self, invoice, status=200, content=None):
        if content is None:
            content = {"data": {"uuid": "sent"}, "success": True}
        with self._mock({"invoices": (status, content)}) as request:
            invoice.action_l10n_it_edi_send()
        return request

    def _check(self, invoice, marking, notice=None, notifications=()):
        invoice_data = {"marking": marking, "notice": notice}
        answers = {
            "invoices/sent": (200, {"data": invoice_data}),
            "invoices_notifications/sent": (200, {"data": list(notifications)}),
        }
        with self._mock(answers):
            invoice.action_check_l10n_it_edi()

    def _receive(self, content, *others):
        answers = {
            "invoices": (
                200,
                [*others, {"uuid": "received", "sdi_file_name": FILENAME}],
            ),
            "invoices_download/received": (200, content),
        }
        with self._mock(answers) as request:
            self.env["account.move"].cron_l10n_it_edi_download_and_update()
        return request

    def _received(self):
        return self.env["account.move"].search(
            [
                ("company_id", "=", self.company.id),
                ("l10n_it_edi_transaction", "=", "received"),
            ]
        )

    def test_send(self):
        invoice = self._create_invoice()
        self.assertFalse(invoice._l10n_it_edi_export_data_check())
        request = self._send(invoice)
        self.assertEqual(
            request.call_args.args, ("POST", "https://test.sdi.openapi.it/invoices")
        )
        self.assertEqual(
            request.call_args.kwargs["data"], invoice.l10n_it_edi_attachment_id.raw
        )
        self.assertEqual(invoice.l10n_it_edi_state, "processing")
        self.assertEqual(invoice.l10n_it_edi_transaction, "sent")

    def test_send_error(self):
        invoice = self._create_invoice()
        cases = [
            (402, {"message": "Insufficient Credit"}, "Insufficient Credit"),
            (200, {"data": None, "error": 230, "message": "Bad file"}, "Bad file"),
            (200, b"<html/>", "not valid"),
        ]
        for status, content, error in cases:
            with self.subTest(error=error):
                self._send(invoice, status, content)
                self.assertFalse(invoice.l10n_it_edi_state)
                self.assertIn(error, invoice.l10n_it_edi_header)

    def test_export_check(self):
        key = "l10n_it_edi_openapi_settings"
        self.company.l10n_it_edi_openapi_token = False
        self.assertIn(key, self.company._l10n_it_edi_export_check())
        self.company.l10n_it_edi_use_openapi = False
        self.assertEqual(
            list(self.company._l10n_it_edi_export_check()),
            ["l10n_it_edi_settings_l10n_it_edi_proxy_user_id"],
        )

    def test_status(self):
        for marking, state in [
            ("waiting", "processing"),
            ("quarantena", "processing"),
            ("not-delivered", "forward_failed"),
            ("delivered", "forwarded"),
        ]:
            with self.subTest(marking=marking):
                invoice = self._create_invoice()
                self._send(invoice)
                self._check(invoice, marking)
                self.assertEqual(invoice.l10n_it_edi_state, state)

    def test_status_pa(self):
        for marking, state in [
            ("accepted-pa", "accepted_by_pa_partner"),
            ("rejected-pa", "rejected_by_pa_partner"),
            ("deadline-terms", "accepted_by_pa_partner_after_expiry"),
        ]:
            with self.subTest(marking=marking):
                invoice = self._create_invoice(partner=self.italian_partner_b)
                invoice.l10n_it_origin_document_type = "contract"
                self._send(invoice)
                self._check(invoice, "delivered-pa")
                self.assertEqual(invoice.l10n_it_edi_state, "forwarded")
                self._check(invoice, marking)
                self.assertEqual(invoice.l10n_it_edi_state, state)

    def test_status_rejected(self):
        error = {"Codice": "00100", "Descrizione": "Certificato di firma scaduto"}
        for errors in (error, [error]):
            invoice = self._create_invoice()
            self._send(invoice)
            message = {"lista_errori": {"Errore": errors}}
            self._check(
                invoice, "rejected", notifications=[{"type": "NS", "message": message}]
            )
            self.assertEqual(invoice.l10n_it_edi_state, "rejected")
            self.assertIn(error["Descrizione"], invoice.l10n_it_edi_header)

    def test_status_not_transmitted(self):
        invoice = self._create_invoice()
        self._send(invoice)
        self._check(invoice, "invoice-error", notice="Ultimo tentativo fallito")
        self.assertEqual(invoice.l10n_it_edi_state, "rejected")
        self.assertIn("Ultimo tentativo fallito", invoice.l10n_it_edi_header)

    def test_status_error(self):
        invoice = self._create_invoice()
        self._send(invoice)
        with self._mock({}), self.assertRaisesRegex(UserError, "HTTP 404"):
            invoice.action_check_l10n_it_edi()
        # An error on one invoice does not stop the scheduled action
        with self._mock({"invoices": (200, [])}), mute_logger(LOGGER):
            invoice.cron_l10n_it_edi_download_and_update()
        self.assertEqual(invoice.l10n_it_edi_state, "processing")

    @freeze_time("2026-02-10")
    def test_receive_invoice(self):
        self._create_invoice().l10n_it_edi_transaction = "sent"
        request = self._receive(self.bill_content)
        params = request.call_args_list[0].kwargs["params"]
        self.assertEqual(params["recipient"], "01234560157")
        self.assertEqual(params["createdAt[after]"], "2026-01-01")
        self.assertEqual(
            self.company.l10n_it_edi_openapi_receive_from,
            fields.Date.to_date("2026-02-09"),
        )
        # The bill is found in the second page, but it was already received
        self._receive(self.bill_content, {"uuid": "sent"})
        bill = self._received()
        self.assertEqual(len(bill), 1)
        self.assertEqual(bill.move_type, "in_invoice")
        self.assertEqual(bill.l10n_it_edi_attachment_id.raw, self.bill_content)
        self.assertTrue(bill.invoice_line_ids)

    def test_receive_error(self):
        with self._mock({"invoices": (500, "Error")}), mute_logger(LOGGER):
            self.env["account.move"].cron_l10n_it_edi_download_and_update()
        self.assertEqual(
            self.company.l10n_it_edi_openapi_receive_from,
            fields.Date.to_date("2026-01-01"),
        )

    def test_sent_self_invoice_is_not_received(self):
        invoice = self._create_invoice()
        self._send(invoice)
        content = (
            "<FatturaElettronica><DatiGeneraliDocumento>"
            "<TipoDocumento>TD17</TipoDocumento>"
            f"<Numero>{invoice.name}</Numero>"
            "</DatiGeneraliDocumento></FatturaElettronica>"
        ).encode()
        invoice.l10n_it_edi_state = "forwarded"
        self._receive(content)
        self.assertFalse(self._received())
