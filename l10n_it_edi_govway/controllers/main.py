# Copyright 2024 Sergio Corato <https://github.com/sergiocorato>
# Copyright 2024 Marco Colombo <https://github.com/TheMule71>
# Copyright 2026 Openindustry.it
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import logging

from werkzeug.exceptions import BadRequest, NotFound, Unauthorized

from odoo import SUPERUSER_ID, http
from odoo.http import request
from odoo.tools import consteq

_logger = logging.getLogger(__name__)


class GovWayController(http.Controller):
    def _authenticate(self, company_id):
        """Return the company, if the request has its GovWay delivery password."""
        request.update_env(user=SUPERUSER_ID)
        company = request.env["res.company"].browse(company_id).exists()
        token = company.l10n_it_edi_use_govway and company.l10n_it_edi_govway_token
        auth = request.httprequest.authorization
        password = auth and auth.type == "basic" and auth.password
        if not token or not password or not consteq(password.encode(), token.encode()):
            raise Unauthorized()
        request.update_context(allowed_company_ids=company.ids)
        return company.with_env(request.env)

    def _get_header(self, name):
        value = request.httprequest.headers.get(f"GovWay-SDI-{name}")
        if not value:
            raise BadRequest(f"Missing header GovWay-SDI-{name}")
        return value

    @http.route(
        "/l10n_it_edi_govway/<int:company_id>/invoice",
        type="http",
        auth="public",
        methods=["POST"],
        csrf=False,
        save_session=False,
    )
    def receive_invoice(self, company_id, **kwargs):
        company = self._authenticate(company_id)
        content = request.httprequest.get_data()
        # A signed file can be Base64 encoded by its sender
        headers = request.httprequest.headers
        if headers.get("GovWay-SDI-FormatoArchivioBase64") == "true":
            content = base64.b64decode(content)
        request.env["account.move"]._l10n_it_edi_govway_receive_invoice(
            company,
            self._get_header("IdentificativoSdI"),
            self._get_header("NomeFile"),
            content,
        )
        return request.make_response("")

    @http.route(
        "/l10n_it_edi_govway/<int:company_id>/notification",
        type="http",
        auth="public",
        methods=["POST"],
        csrf=False,
        save_session=False,
    )
    def receive_notification(self, company_id, **kwargs):
        company = self._authenticate(company_id)
        sdi_identifier = self._get_header("IdentificativoSdI")
        move = request.env["account.move"]._l10n_it_edi_govway_find_move(
            company, sdi_identifier
        )
        if not move:
            # The sending transaction may still be open: an error makes SdI retry
            _logger.info("No invoice with SdI identifier %s", sdi_identifier)
            raise NotFound()
        move._l10n_it_edi_govway_receive_notification(request.httprequest.get_data())
        return request.make_response("")
