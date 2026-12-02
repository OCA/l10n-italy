#  Copyright 2022 Simone Rubino - TAKOBI
#  License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, fields, models
from odoo.exceptions import UserError

STATE_SUBTYPE_MAPPING = {
    "ready": "l10n_it_sdi_channel.e_invoice_ready",
    "sent": "l10n_it_sdi_channel.e_invoice_sent",
    "sender_error": "l10n_it_sdi_channel.e_invoice_sender_error",
    "recipient_error": "l10n_it_sdi_channel.e_invoice_recipient_error",
    "rejected": "l10n_it_sdi_channel.e_invoice_rejected",
    "validated": "l10n_it_sdi_channel.e_invoice_validated",
    "accepted": "l10n_it_sdi_channel.e_invoice_accepted",
}
#: Map each state of fatturapa.attachment.out to
#: the mail.message.subtype that should be used to notify the user.
# This should be an attribute docstring
# but fails pre-commit hook check-docstring-first
# due to https://github.com/pre-commit/pre-commit-hooks/issues/159


class FatturaPAAttachmentOut(models.Model):
    _inherit = "fatturapa.attachment.out"

    last_sdi_response = fields.Text(
        string="Last Response from Exchange System",
        default="No response yet",
        readonly=True,
    )
    sending_mail_message_id = fields.Many2one(
        comodel_name="mail.message",
        string="Sending Message",
        readonly=True,
        copy=False,
        help="Message used to send this e-invoice to the Exchange System.",
    )
    sending_zip_id = fields.Many2one(
        comodel_name="ir.attachment",
        string="Sending ZIP Archive",
        readonly=True,
        copy=False,
        help="ZIP archive used to send this e-invoice to the Exchange System.",
    )

    def send_to_sdi(self, send_as_zip=None):
        states = self.mapped("state")
        if set(states) != {"ready"}:
            raise UserError(_("You can only send files in 'Ready to Send' state."))
        channel_ids = self.mapped("channel_id")
        if len(channel_ids) > 1:
            raise UserError(_("You can only send files with the same channel."))

        sdi_channel = self.channel_id
        send_result = sdi_channel.send(self, send_as_zip=send_as_zip)
        return send_result

    def _track_subtype(self, init_values):
        self.ensure_one()
        if "state" in init_values:
            state_subtype = STATE_SUBTYPE_MAPPING.get(self.state)
            if state_subtype:
                return self.env.ref(state_subtype)
        return super()._track_subtype(init_values)
