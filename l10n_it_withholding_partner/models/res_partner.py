# Copyright 2026 LorenzoC0, Innovyou
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import api, fields, models

from odoo.addons.l10n_it_edi_withholding.models.account_tax import (
    WITHHOLDING_REASON_SELECTION,
)


class ResPartner(models.Model):
    _inherit = "res.partner"

    l10n_it_withholding_reason = fields.Selection(
        WITHHOLDING_REASON_SELECTION,
        string="Withholding Reason",
        help="Reason of the withholdings on the payments to the partner, when "
        "it depends on the partner rather than on the tax, e.g. Q for the "
        "single-firm agents and R for the multi-firm agents.",
    )

    @api.model
    def _commercial_fields(self):
        return super()._commercial_fields() + ["l10n_it_withholding_reason"]
