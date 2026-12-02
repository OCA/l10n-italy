# Copyright 2018 Simone Rubino - Agile Business Group
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

import base64
import io
import zipfile

from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .e_invoice_common import EInvoiceCommon


@tagged("post_install", "-at_install")
class TestEInvoiceSend(EInvoiceCommon):
    def test_send_check_fetchmail(self):
        """Sending e-invoice when there is no
        PEC server configured raises UserError"""
        e_invoice = self._create_e_invoice()

        # Remove PEC server
        self.sdi_channel_id.fetch_pec_server_id.is_fatturapa_pec = False

        # There is no PEC server configured
        with self.assertRaises(UserError):
            e_invoice.send_to_sdi()

        # Add PEC server
        self.sdi_channel_id.fetch_pec_server_id.is_fatturapa_pec = True

    @mute_logger("odoo.addons.mail.models.mail_mail")
    def test_sender_error(self):
        """Sending e-invoice without configuring email_from_for_fatturaPA
        fails to send the email"""
        e_invoice = self._create_e_invoice()

        self._create_fetchmail_pec_server()
        self.env.company.sdi_channel_id.pec_server_id.email_from_for_fatturaPA = False

        e_invoice.send_to_sdi()
        self.assertEqual(e_invoice.state, "sender_error")

    def test_send(self):
        """Sending e-invoice changes its state to 'sent'"""
        e_invoice = self._create_e_invoice()

        self._create_fetchmail_pec_server()
        e_invoice.send_to_sdi()
        self.assertEqual(e_invoice.state, "sent")

    def test_send_empty_file(self):
        """Sending e-invoice without file content must be blocked"""
        e_invoice = self._create_e_invoice()

        self._create_fetchmail_pec_server()
        e_invoice.datas = False
        with self.assertRaises(UserError):
            e_invoice.send_to_sdi()

    def test_wizard_send(self):
        """Sending e-invoice with wizard changes its state to 'sent'"""
        e_invoice = self._create_e_invoice()

        self._create_fetchmail_pec_server()
        wiz = self.env["wizard.fatturapa.send_to_sdi"].create({})
        wiz.with_context(active_ids=e_invoice.ids).send_to_sdi()
        self.assertEqual(e_invoice.state, "sent")

    def _get_zip_mails(self):
        return self.env["mail.mail"].search(
            [
                (
                    "mail_message_id.attachment_ids.mimetype",
                    "=",
                    "application/zip",
                ),
            ]
        )

    def _assert_sent_in_zip(self, e_invoices):
        """Assert that `e_invoices` have been sent in a single ZIP archive."""
        self.assertEqual(set(e_invoices.mapped("state")), {"sent"})
        zip_mails = self._get_zip_mails()
        self.assertEqual(len(zip_mails), 1)
        zip_attachment = zip_mails.mail_message_id.attachment_ids
        self.assertEqual(len(zip_attachment), 1)
        self.assertRegex(zip_attachment.name, r"^IT[0-9]+_[A-Z0-9]{5}\.zip$")
        self.assertEqual(
            e_invoices.mapped("sending_mail_message_id"),
            zip_mails.mail_message_id,
        )
        self.assertEqual(e_invoices.mapped("sending_zip_id"), zip_attachment)
        with zipfile.ZipFile(
            io.BytesIO(base64.b64decode(zip_attachment.datas))
        ) as zip_file:
            self.assertEqual(
                set(zip_file.namelist()),
                set(e_invoices.mapped("name")),
            )

    def test_send_multiple_as_zip(self):
        """Multiple e-invoices are sent in a single ZIP archive by default."""
        e_invoices = self._create_e_invoice() | self._create_e_invoice()

        self._create_fetchmail_pec_server()
        e_invoices.send_to_sdi()

        self._assert_sent_in_zip(e_invoices)
        found_attachments = self.env["mail.thread"].find_attachment_by_subject(
            "CONSEGNA: " + e_invoices[0].sending_zip_id.name
        )
        self.assertEqual(found_attachments, e_invoices)

    def test_send_single_as_zip(self):
        """An e-invoice can be explicitly sent in a ZIP archive."""
        e_invoice = self._create_e_invoice()

        self._create_fetchmail_pec_server()
        e_invoice.send_to_sdi(send_as_zip=True)

        self._assert_sent_in_zip(e_invoice)

    def test_send_multiple_without_zip(self):
        """Multiple e-invoices can be sent in separate PEC messages."""
        e_invoices = self._create_e_invoice() | self._create_e_invoice()

        self._create_fetchmail_pec_server()
        e_invoices.send_to_sdi(send_as_zip=False)

        self.assertEqual(set(e_invoices.mapped("state")), {"sent"})
        self.assertFalse(self._get_zip_mails())
        for e_invoice in e_invoices:
            self.assertEqual(
                e_invoice.sending_mail_message_id.attachment_ids,
                e_invoice.ir_attachment_id,
            )

    def test_wizard_send_multiple_as_zip(self):
        """The wizard defaults to sending multiple e-invoices in one ZIP."""
        e_invoices = self._create_e_invoice() | self._create_e_invoice()

        self._create_fetchmail_pec_server()
        wiz = (
            self.env["wizard.fatturapa.send_to_sdi"]
            .with_context(active_ids=e_invoices.ids)
            .create({})
        )
        self.assertTrue(wiz.send_as_zip)
        wiz.with_context(active_ids=e_invoices.ids).send_to_sdi()

        self._assert_sent_in_zip(e_invoices)

    def test_resend_reset(self):
        """Re-sending e-invoice raises UserError"""
        e_invoice = self._create_e_invoice()

        self._create_fetchmail_pec_server()
        e_invoice.send_to_sdi()
        self.assertEqual(e_invoice.state, "sent")

        # Cannot re-send e-invoice whose state is 'sent'
        with self.assertRaises(UserError):
            e_invoice.send_to_sdi()

        # Cannot reset e-invoice whose state is 'sent'
        with self.assertRaises(UserError):
            e_invoice.reset_to_ready()

    def test_resend_after_regenerate(self):
        """Re-sending e-invoice raises UserError"""
        invoice = self._create_invoice()
        invoice.action_post()

        wizard = self._get_export_wizard(invoice)
        action = wizard.exportFatturaPA()
        e_invoice = self.env[action["res_model"]].browse(action["res_id"])

        self._create_fetchmail_pec_server()
        e_invoice.send_to_sdi()
        self.assertEqual(e_invoice.state, "sent")

        # Set the e_invoice to error
        e_invoice.state = "sender_error"

        wizard.with_context(active_id=invoice.id).exportFatturaPARegenerate()
        self.assertEqual(e_invoice.state, "ready")

        e_invoice.state = "sender_error"
        invoice.button_draft()
        invoice.action_post()

        action = wizard.with_context(active_id=invoice.id).exportFatturaPARegenerate()

        e_invoice = self.env[action["res_model"]].browse(action["res_id"])

        # set SDI address after first sending
        self.env.company.sdi_channel_id.email_exchange_system = "sdi01@pec.fatturapa.it"
        # Send it again
        e_invoice.send_to_sdi()
        self.assertEqual(e_invoice.state, "sent")

    def test_action_open_export_send_sdi(self):
        """
        Check that the "Validate, export and send to SdI" button
        sends the e-invoice.
        """
        # Arrange: create a draft invoice with no attachment
        invoice = self._create_invoice()
        self._create_fetchmail_pec_server()
        self.assertEqual(invoice.state, "draft")
        self.assertFalse(invoice.fatturapa_attachment_out_id)

        # Act: open, export and send the invoice
        invoice.action_open_export_send_sdi()
        e_invoice = invoice.fatturapa_attachment_out_id

        self.assertEqual(e_invoice.state, "sent")
