# Copyright 2018 Sergio Corato (https://efatto.it)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, exceptions, fields, models
from odoo.exceptions import UserError

from odoo.addons.base.models.ir_mail_server import (
    MailDeliveryException,
    extract_rfc2822_addresses,
)


class SdiChannel(models.Model):
    _inherit = "sdi.channel"

    channel_type = fields.Selection(
        selection_add=[("pec", "PEC")], ondelete={"pec": "cascade"}
    )

    # SdiChannelPEC
    pec_server_id = fields.Many2one(
        "ir.mail_server",
        string="Outgoing PEC server",
        required=False,
        domain=[("is_fatturapa_pec", "=", True)],
    )
    # This is only used in configuration, to force the user to create one
    fetch_pec_server_id = fields.Many2one(
        "fetchmail.server",
        string="Incoming PEC server",
        required=False,
        domain=[("is_fatturapa_pec", "=", True)],
    )
    email_exchange_system = fields.Char(
        "Exchange System Email Address",
        help="The first time you send a PEC to SDI, you must use the address "
        "sdi01@pec.fatturapa.it.\n"
        "Odoo will automatically set this address "
        "the first time you send an e-invoice to SdI using this channel.\n"
        "The system, with the first response "
        "or notification, communicates the PEC address to be used for "
        "future messages",
    )
    first_invoice_sent = fields.Boolean(
        "SDI already assigned a PEC address to my company",
        help="This is set after having sent the first e-invoice to SDI",
    )

    @api.constrains("fetch_pec_server_id")
    def check_fetch_pec_server_id(self):
        pec_channels = self.filtered(lambda c: c.channel_type == "pec")
        for channel in pec_channels:
            domain = [
                ("fetch_pec_server_id", "=", channel.fetch_pec_server_id.id),
                ("id", "in", pec_channels.ids),
            ]
            elements = self.search(domain)
            if len(elements) > 1:
                raise exceptions.ValidationError(
                    _(
                        "The channel %(name)s with pec server "
                        "%(server_name)s already exists"
                    )
                    % {
                        "name": channel.name,
                        "server_name": channel.fetch_pec_server_id.name,
                    }
                )

    @api.constrains("pec_server_id")
    def check_pec_server_id(self):
        pec_channels = self.filtered(lambda c: c.channel_type == "pec")
        for channel in pec_channels:
            domain = [
                ("pec_server_id", "=", channel.pec_server_id.id),
                ("id", "in", pec_channels.ids),
            ]
            elements = self.search(domain)
            if len(elements) > 1:
                raise exceptions.ValidationError(
                    _(
                        "The channel %(name)s with pec server "
                        "%(server_name)s already exists"
                    )
                    % {
                        "name": channel.name,
                        "server_name": channel.pec_server_id.name,
                    }
                )

    @api.constrains("email_exchange_system")
    def check_email_validity(self):
        if self.env.context.get("skip_check_email_validity"):
            return
        pec_channels = self.filtered(lambda c: c.channel_type == "pec")
        for channel in pec_channels:
            if not extract_rfc2822_addresses(channel.email_exchange_system):
                raise exceptions.ValidationError(
                    _("Email %s is not valid") % channel.email_exchange_system
                )

    def check_first_pec_sending(self):
        if not self.first_invoice_sent:
            sdi_address = self.env["ir.config_parameter"].get_param(
                "sdi.pec.first.address",
            )
            self.email_exchange_system = sdi_address
        else:
            if not self.email_exchange_system:
                raise exceptions.UserError(
                    _(
                        "SDI PEC address not set. Please update it with the "
                        "address indicated by SDI after the first sending"
                    )
                )

    def update_after_first_pec_sending(self):
        if not self.first_invoice_sent:
            self.first_invoice_sent = True
            self.with_context(
                skip_check_email_validity=True
            ).email_exchange_system = False

    @api.model
    def _check_fetchmail(self):
        server = self.env["fetchmail.server"].search(
            [("is_fatturapa_pec", "=", True), ("state", "=", "done")]
        )
        if not server:
            raise UserError(_("No incoming PEC server found. Please configure it."))

    def _create_pec_mail_message(
        self,
        attachment_out_ids,
        subject,
        body,
        mail_attachments,
        res_id,
    ):
        """Create the message that will be sent through PEC.

        `mail_attachments` are attached to the message,
        while `attachment_out_ids` are the e-invoices it refers to.
        """
        company = attachment_out_ids[0].company_id
        channel = attachment_out_ids[0].channel_id
        return self.env["mail.message"].create(
            {
                "model": attachment_out_ids._name,
                "res_id": res_id,
                "subject": subject,
                "body": body,
                "attachment_ids": [(6, 0, mail_attachments.ids)],
                "email_from": company.email_from_for_fatturaPA,
                "reply_to": company.email_from_for_fatturaPA,
                "mail_server_id": channel.pec_server_id.id,
            }
        )

    def _create_pec_mail(self, mail_message, company):
        return self.env["mail.mail"].create(
            {
                "mail_message_id": mail_message.id,
                "body_html": mail_message.body,
                "email_to": company.email_exchange_system,
                "headers": {"Return-Path": company.email_from_for_fatturaPA},
            }
        )

    def _send_pec_mail(self, mail, attachment_out_ids):
        """Send `mail` and update `attachment_out_ids` accordingly."""
        try:
            mail.send(raise_exception=True)
            attachment_out_ids.write(
                {
                    "state": "sent",
                    "sending_date": fields.Datetime.now(),
                    "sending_user": self.env.user.id,
                }
            )
            channel = attachment_out_ids[0].company_id.sdi_channel_id
            channel.update_after_first_pec_sending()
        except MailDeliveryException as e:
            attachment_out_ids.write({"state": "sender_error"})
            mail.body = str(e)
        return True

    def _send_via_pec_zip(self, attachment_out_ids):
        """Send all `attachment_out_ids` in a single ZIP archive."""
        zip_attachment = self._prepare_sdi_zip(attachment_out_ids)
        company = attachment_out_ids[0].company_id
        attachment_names = ", ".join(attachment_out_ids.mapped("name"))
        body = _(
            "XML files for FatturaPA %(attachment_names)s sent to Exchange System "
            "in ZIP archive %(zip_name)s to the email address %(email)s."
        ) % {
            "attachment_names": attachment_names,
            "zip_name": zip_attachment.name,
            "email": company.email_exchange_system,
        }
        mail_message = self._create_pec_mail_message(
            attachment_out_ids,
            zip_attachment.name,
            body,
            zip_attachment,
            res_id=attachment_out_ids[0].id,
        )
        attachment_out_ids.write(
            {
                "sending_mail_message_id": mail_message.id,
                "sending_zip_id": zip_attachment.id,
            }
        )
        mail = self._create_pec_mail(mail_message, company)
        return self._send_pec_mail(mail, attachment_out_ids)

    def _send_via_pec_attachments(self, attachment_out_ids):
        """Send each e-invoice in `attachment_out_ids` in its own PEC message."""
        for attachment in attachment_out_ids:
            company = attachment.company_id
            if not attachment.datas or not attachment.name:
                raise UserError(_("File content and file name are mandatory"))
            body = (
                f"XML file for FatturaPA {attachment.name} sent to Exchange System to "
                f"the email address {company.email_exchange_system}."
            )
            mail_message = self._create_pec_mail_message(
                attachment,
                attachment.name,
                body,
                attachment.ir_attachment_id,
                res_id=attachment.id,
            )
            attachment.sending_mail_message_id = mail_message
            attachment.sending_zip_id = False
            mail = self._create_pec_mail(mail_message, company)
            self._send_pec_mail(mail, attachment)
        return True

    def send_via_pec(self, attachment_out_ids):
        self._check_fetchmail()
        self.check_first_pec_sending()
        send_as_zip = self.env.context.get(
            "send_as_zip",
            len(attachment_out_ids) > 1,
        )
        if send_as_zip:
            return self._send_via_pec_zip(attachment_out_ids)
        return self._send_via_pec_attachments(attachment_out_ids)
