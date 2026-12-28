# Copyright 2024 Sergio Corato <https://github.com/sergiocorato>
# Copyright 2024 Marco Colombo <https://github.com/TheMule71>
# Copyright 2026 Openindustry.it
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    l10n_it_edi_use_govway = fields.Boolean(
        string="Use GovWay for e-invoicing",
        help="Exchange electronic invoices with SdI through your own GovWay "
        "instead of the Odoo proxy.",
    )
    l10n_it_edi_govway_url = fields.Char(
        string="GovWay URL",
        help="Base address of GovWay, for example https://govway.example.com",
    )
    l10n_it_edi_govway_subject = fields.Char(
        string="GovWay SDI Subject",
        help="Internal subject configured in the GovWay e-invoicing profile.",
    )
    l10n_it_edi_govway_user = fields.Char(
        string="GovWay User",
        groups="base.group_system",
    )
    l10n_it_edi_govway_password = fields.Char(
        string="GovWay Password",
        groups="base.group_system",
    )
    l10n_it_edi_govway_token = fields.Char(
        string="GovWay Delivery Password",
        groups="base.group_system",
        help="Password that GovWay must use, with HTTP Basic authentication, "
        "to deliver invoices and notifications to Odoo.",
    )

    def _l10n_it_edi_get_govway_company(self):
        """Return the company holding the GovWay settings, empty if not used."""
        self.ensure_one()
        company = self._l10n_it_get_edi_company().sudo()
        return company.filtered("l10n_it_edi_use_govway")

    def _l10n_it_edi_export_check(self):
        errors = super()._l10n_it_edi_export_check()
        proxy_companies = self.browse()
        misconfigured = self.browse()
        for company in self:
            govway = company._l10n_it_edi_get_govway_company()
            if not govway:
                proxy_companies |= company
            elif not (
                govway.l10n_it_edi_govway_url and govway.l10n_it_edi_govway_subject
            ):
                misconfigured |= company
        # The Odoo proxy is only required by companies not using GovWay
        if all(company.l10n_it_edi_proxy_user_id for company in proxy_companies):
            errors.pop("l10n_it_edi_settings_l10n_it_edi_proxy_user_id", None)
        if misconfigured:
            errors["l10n_it_edi_govway_settings"] = {
                "message": _("Please configure the GovWay URL and SDI subject."),
                "action_text": _("View Settings"),
                "action": {
                    "name": _("Settings"),
                    "type": "ir.actions.act_url",
                    "target": "self",
                    "url": "/odoo/settings#l10n_it_edi_govway",
                },
            }
        return errors
