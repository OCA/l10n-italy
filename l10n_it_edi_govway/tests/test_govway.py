# Copyright 2024 Sergio Corato <https://github.com/sergiocorato>
# Copyright 2024 Marco Colombo <https://github.com/TheMule71>
# Copyright 2026 Openindustry.it
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
from unittest.mock import patch

import requests

from odoo.tests import HttpCase, tagged
from odoo.tools import file_open

from odoo.addons.account_edi_proxy_client.models.account_edi_proxy_user import (
    AccountEdiProxyError,
)
from odoo.addons.l10n_it_edi.tests.common import TestItEdi

FILENAME = "IT01234567890_FPR01.xml"
POST = "odoo.addons.l10n_it_edi_govway.models.account_move.requests.post"


@tagged("post_install_l10n", "post_install", "-at_install")
class TestGovWay(TestItEdi, HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company.write(
            {
                "l10n_it_edi_use_govway": True,
                "l10n_it_edi_govway_url": "https://govway.example.com/",
                "l10n_it_edi_govway_subject": "Ente",
                "l10n_it_edi_govway_user": "user",
                "l10n_it_edi_govway_password": "password",
                "l10n_it_edi_govway_token": "token",
            }
        )
        cls.proxy_user.unlink()

    def _create_invoice(self, partner=None):
        return self.init_invoice(
            "out_invoice",
            partner=partner or self.italian_partner_a,
            company=self.company,
            amounts=[1000],
            taxes=self.default_tax,
            post=True,
        )

    def _send(self, invoice, status=200, sdi_identifier="111"):
        response = requests.Response()
        response.status_code = status
        response._content = b"GovWay answer"
        if sdi_identifier:
            response.headers["GovWay-SDI-IdentificativoSdI"] = sdi_identifier
        with patch(POST, return_value=response) as post:
            invoice.action_l10n_it_edi_send()
        return post

    def _deliver(self, kind, content, sdi_identifier="111", token="token", **headers):
        return self.url_open(
            f"/l10n_it_edi_govway/{self.company.id}/{kind}",
            data=content,
            headers={
                "Content-Type": "text/xml",
                "Authorization": "Basic "
                + base64.b64encode(f"govway:{token}".encode()).decode(),
                "GovWay-SDI-IdentificativoSdI": sdi_identifier,
                "GovWay-SDI-NomeFile": FILENAME,
                **headers,
            },
        )

    def _notification(self, root, body=""):
        return (
            f'<n:{root} xmlns:n="http://example.com/messaggi">'
            f"<IdentificativoSdI>111</IdentificativoSdI><NomeFile>{FILENAME}</NomeFile>"
            f"{body}</n:{root}>"
        ).encode()

    def _received(self):
        return self.env["account.move"].search(
            [
                ("company_id", "=", self.company.id),
                ("move_type", "=", "in_invoice"),
                ("l10n_it_edi_transaction", "=", "222"),
            ]
        )

    def test_send(self):
        invoice = self._create_invoice()
        self.assertFalse(invoice._l10n_it_edi_export_data_check())
        post = self._send(invoice)
        self.assertEqual(
            post.call_args.args[0],
            "https://govway.example.com/govway/sdi/out/xml2soap/Ente/"
            "CentroServiziFatturaPA/SdIRiceviFile/v1",
        )
        params = post.call_args.kwargs["params"]
        self.assertEqual(params["Versione"], "FPR12")
        self.assertEqual(params["IdPaese"], "IT")
        self.assertEqual(params["IdCodice"], "01234560157")
        self.assertEqual(
            post.call_args.kwargs["data"], invoice.l10n_it_edi_attachment_id.raw
        )
        self.assertEqual(invoice.l10n_it_edi_state, "processing")
        self.assertEqual(invoice.l10n_it_edi_transaction, "111")
        # Nothing is asked to the Odoo proxy, which is not configured
        invoice._l10n_it_edi_update_send_state()
        self.assertEqual(invoice.l10n_it_edi_state, "processing")

    def test_send_error(self):
        invoice = self._create_invoice()
        self._send(invoice, status=500)
        self.assertFalse(invoice.l10n_it_edi_state)
        self.assertIn("HTTP 500: GovWay answer", invoice.l10n_it_edi_header)
        self._send(invoice, sdi_identifier=None)
        self.assertFalse(invoice.l10n_it_edi_state)
        file = {"filename": FILENAME, "xml": base64.b64encode(b"<xml/>")}
        with (
            patch(POST, side_effect=requests.ConnectionError),
            self.assertRaises(AccountEdiProxyError),
        ):
            invoice._l10n_it_edi_upload([file])

    def test_export_check(self):
        invoice = self._create_invoice(partner=self.italian_partner_b)
        errors = invoice._l10n_it_edi_export_data_check()
        self.assertIn("l10n_it_edi_govway_pa_signature", errors)
        self.company.l10n_it_edi_govway_subject = False
        errors = self.company._l10n_it_edi_export_check()
        self.assertIn("l10n_it_edi_govway_settings", errors)
        self.company.l10n_it_edi_use_govway = False
        errors = self.company._l10n_it_edi_export_check()
        self.assertEqual(
            list(errors), ["l10n_it_edi_settings_l10n_it_edi_proxy_user_id"]
        )

    def test_notifications(self):
        invoice = self._create_invoice()
        self._send(invoice)
        cases = [
            ("AttestazioneTrasmissioneFattura", "", "processing"),
            ("RicevutaImpossibilitaRecapito", "", "forward_failed"),
            ("RicevutaConsegna", "", "forwarded"),
            (
                "RicevutaScarto",
                "<ListaErrori><Errore><Codice>00404</Codice>"
                "<Descrizione>Duplicata</Descrizione></Errore></ListaErrori>",
                "rejected",
            ),
        ]
        for root, body, state in cases:
            with self.subTest(root=root):
                response = self._deliver("notification", self._notification(root, body))
                self.assertEqual(response.status_code, 200)
                self.assertEqual(invoice.l10n_it_edi_state, state)
        self.assertIn("Duplicata", invoice.l10n_it_edi_header)

    def test_notification_unknown_invoice(self):
        response = self._deliver("notification", self._notification("RicevutaConsegna"))
        self.assertEqual(response.status_code, 404)

    def test_receive_invoice(self):
        path = f"l10n_it_edi/tests/import_xmls/{FILENAME}"
        with file_open(path, "rb") as file:
            content = file.read()
        for _delivery in range(2):
            response = self._deliver("invoice", content, sdi_identifier="222")
            self.assertEqual(response.status_code, 200)
        bill = self._received()
        self.assertEqual(len(bill), 1)
        self.assertEqual(bill.l10n_it_edi_attachment_id.raw, content)
        self.assertTrue(bill.invoice_line_ids)

    def test_receive_signed_base64_invoice(self):
        name = "IT01234567890_FPR01.xml.p7m"
        with file_open(f"l10n_it_edi/tests/import_xmls/{name}", "rb") as file:
            content = file.read()
        response = self._deliver(
            "invoice",
            base64.b64encode(content),
            sdi_identifier="222",
            **{
                "GovWay-SDI-NomeFile": name,
                "GovWay-SDI-FormatoArchivioBase64": "true",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(self._received().invoice_line_ids)

    def test_self_invoice_is_not_received_twice(self):
        invoice = self._create_invoice()
        self._send(invoice, sdi_identifier="222")
        self._deliver("invoice", b"<xml/>", sdi_identifier="222")
        self.assertFalse(self._received())

    def test_delivery_refused(self):
        response = self._deliver("invoice", b"<xml/>", token="wrong")
        self.assertEqual(response.status_code, 401)
        self.company.l10n_it_edi_govway_token = False
        response = self._deliver("invoice", b"<xml/>", token="")
        self.assertEqual(response.status_code, 401)
        self.company.l10n_it_edi_govway_token = "token"
        response = self._deliver("invoice", b"<xml/>", **{"GovWay-SDI-NomeFile": None})
        self.assertEqual(response.status_code, 400)
