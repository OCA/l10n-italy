#  Copyright 2022 Simone Rubino - TAKOBI
#  License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class SendToSdI(models.TransientModel):
    _name = "wizard.fatturapa.send_to_sdi"
    _description = "Wizard to send multiple e-invoice to SdI"

    @api.model
    def _default_send_as_zip(self):
        return len(self.env.context.get("active_ids", [])) > 1

    send_as_zip = fields.Boolean(
        string="Send as a single ZIP archive",
        default=_default_send_as_zip,
        help="Send all the selected e-invoices in a single ZIP archive "
        "instead of sending one email for each e-invoice.",
    )

    def send_to_sdi(self):
        if self.env.context.get("active_ids"):
            attachments = self.env["fatturapa.attachment.out"].browse(
                self.env.context["active_ids"]
            )
            attachments.send_to_sdi(send_as_zip=self.send_as_zip)
