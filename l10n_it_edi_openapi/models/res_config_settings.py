# Copyright 2026 Openindustry.it
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    l10n_it_edi_use_openapi = fields.Boolean(
        related="company_id.l10n_it_edi_use_openapi",
        readonly=False,
    )
    l10n_it_edi_openapi_mode = fields.Selection(
        related="company_id.l10n_it_edi_openapi_mode",
        readonly=False,
    )
    l10n_it_edi_openapi_token = fields.Char(
        related="company_id.l10n_it_edi_openapi_token",
        readonly=False,
    )
    l10n_it_edi_openapi_receive_from = fields.Date(
        related="company_id.l10n_it_edi_openapi_receive_from",
        readonly=False,
    )
