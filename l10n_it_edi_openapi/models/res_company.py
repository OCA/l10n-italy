# Copyright 2026 Openindustry.it
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import requests

from odoo import _, fields, models

from odoo.addons.account_edi_proxy_client.models.account_edi_proxy_user import (
    AccountEdiProxyError,
)

TIMEOUT = 60
URLS = {
    "test": "https://test.sdi.openapi.it",
    "prod": "https://sdi.openapi.it",
}


class ResCompany(models.Model):
    _inherit = "res.company"

    l10n_it_edi_use_openapi = fields.Boolean(
        string="Use Openapi for e-invoicing",
        help="Exchange electronic invoices with SdI through Openapi "
        "instead of the Odoo proxy.",
    )
    l10n_it_edi_openapi_mode = fields.Selection(
        selection=[("test", "Sandbox"), ("prod", "Production")],
        string="Openapi Environment",
        default="test",
    )
    l10n_it_edi_openapi_token = fields.Char(
        string="Openapi Token",
        groups="base.group_system",
        help="Token of the selected environment, enabled for the SDI service.",
    )
    l10n_it_edi_openapi_receive_from = fields.Date(
        string="Receive Vendor Bills From",
        help="Vendor bills that reached Openapi before this date are not received. "
        "It moves forward at each successful reception.",
    )

    def _l10n_it_edi_get_openapi_company(self):
        """Return the company holding the Openapi settings, empty if not used."""
        self.ensure_one()
        company = self._l10n_it_get_edi_company().sudo()
        return company.filtered("l10n_it_edi_use_openapi")

    def _l10n_it_edi_openapi_request(self, method, path, accept=None, **kwargs):
        """Call Openapi and return its response, or raise AccountEdiProxyError."""
        self.ensure_one()
        headers = {
            "Authorization": f"Bearer {self.l10n_it_edi_openapi_token}",
            "Accept": accept or "application/json",
            **kwargs.pop("headers", {}),
        }
        url = f"{URLS[self.l10n_it_edi_openapi_mode]}/{path}"
        try:
            response = requests.request(
                method, url, headers=headers, timeout=TIMEOUT, **kwargs
            )
        except requests.RequestException as e:
            raise AccountEdiProxyError("Openapi", message=str(e)) from e
        if not response.ok:
            raise AccountEdiProxyError(
                "Openapi",
                message=f"HTTP {response.status_code}: {response.text[:500]}",
            )
        return response

    def _l10n_it_edi_openapi_request_json(self, method, path, **kwargs):
        response = self._l10n_it_edi_openapi_request(method, path, **kwargs)
        try:
            return response.json()
        except ValueError as e:
            raise AccountEdiProxyError(
                "Openapi", message=_("The response is not valid.")
            ) from e

    def _l10n_it_edi_export_check(self):
        errors = super()._l10n_it_edi_export_check()
        proxy_companies = self.browse()
        misconfigured = self.browse()
        for company in self:
            openapi = company._l10n_it_edi_get_openapi_company()
            if not openapi:
                proxy_companies |= company
            elif not (
                openapi.l10n_it_edi_openapi_mode and openapi.l10n_it_edi_openapi_token
            ):
                misconfigured |= company
        # The Odoo proxy is only required by companies not using Openapi
        if all(company.l10n_it_edi_proxy_user_id for company in proxy_companies):
            errors.pop("l10n_it_edi_settings_l10n_it_edi_proxy_user_id", None)
        if misconfigured:
            errors["l10n_it_edi_openapi_settings"] = {
                "message": _("Please configure the Openapi environment and token."),
                "action_text": _("View Settings"),
                "action": {
                    "name": _("Settings"),
                    "type": "ir.actions.act_url",
                    "target": "self",
                    "url": "/odoo/settings#l10n_it_edi_openapi",
                },
            }
        return errors
