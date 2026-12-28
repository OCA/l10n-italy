# Copyright 2024 Sergio Corato <https://github.com/sergiocorato>
# Copyright 2024 Marco Colombo <https://github.com/TheMule71>
# Copyright 2026 Openindustry.it
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    l10n_it_edi_use_govway = fields.Boolean(
        related="company_id.l10n_it_edi_use_govway",
        readonly=False,
    )
    l10n_it_edi_govway_url = fields.Char(
        related="company_id.l10n_it_edi_govway_url",
        readonly=False,
    )
    l10n_it_edi_govway_subject = fields.Char(
        related="company_id.l10n_it_edi_govway_subject",
        readonly=False,
    )
    l10n_it_edi_govway_user = fields.Char(
        related="company_id.l10n_it_edi_govway_user",
        readonly=False,
    )
    l10n_it_edi_govway_password = fields.Char(
        related="company_id.l10n_it_edi_govway_password",
        readonly=False,
    )
    l10n_it_edi_govway_token = fields.Char(
        related="company_id.l10n_it_edi_govway_token",
        readonly=False,
    )
    l10n_it_edi_govway_invoice_endpoint = fields.Char(
        string="Invoice Endpoint",
        compute="_compute_l10n_it_edi_govway_endpoints",
    )
    l10n_it_edi_govway_notification_endpoint = fields.Char(
        string="Notification Endpoint",
        compute="_compute_l10n_it_edi_govway_endpoints",
    )

    @api.depends("company_id")
    def _compute_l10n_it_edi_govway_endpoints(self):
        for config in self:
            base = f"{config.get_base_url()}/l10n_it_edi_govway/{config.company_id.id}"
            config.l10n_it_edi_govway_invoice_endpoint = f"{base}/invoice"
            config.l10n_it_edi_govway_notification_endpoint = f"{base}/notification"
