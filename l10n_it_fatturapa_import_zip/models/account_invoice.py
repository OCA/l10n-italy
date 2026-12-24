#  License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class AccountInvoice(models.Model):
    _inherit = "account.invoice"

    attachment_in_import_zip_id = fields.Many2one(
        "fatturapa.attachment.import.zip",
        "E-bills ZIP import",
        readonly=True,
        related="fatturapa_attachment_in_id.attachment_import_zip_id",
        store=True,
    )
