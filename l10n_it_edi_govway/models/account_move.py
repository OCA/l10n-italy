# Copyright 2024 Sergio Corato <https://github.com/sergiocorato>
# Copyright 2024 Marco Colombo <https://github.com/TheMule71>
# Copyright 2026 Openindustry.it
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
from urllib.parse import quote

import requests
from lxml import etree

from odoo import _, api, models

from odoo.addons.account_edi_proxy_client.models.account_edi_proxy_user import (
    AccountEdiProxyError,
)

TIMEOUT = 60

# Root element of the SdI messages (FatturaPA and B2B) -> l10n_it_edi SdI state
NOTIFICATION_STATES = {
    "RicevutaConsegna": "ricevutaConsegna",
    "NotificaScarto": "notificaScarto",
    "RicevutaScarto": "notificaScarto",
    "NotificaMancataConsegna": "notificaMancataConsegna",
    "RicevutaImpossibilitaRecapito": "notificaMancataConsegna",
    "NotificaEsito": "notificaEsito",
    "NotificaDecorrenzaTermini": "notificaDecorrenzaTermini",
}


class AccountMove(models.Model):
    _inherit = "account.move"

    def _l10n_it_edi_base_export_check(self):
        errors = super()._l10n_it_edi_base_export_check()
        # PA invoices must be signed: the Odoo proxy does it, GovWay does not
        if moves := self.filtered(
            lambda m: m.commercial_partner_id._l10n_it_edi_is_public_administration()
            and m.company_id._l10n_it_edi_get_govway_company()
        ):
            errors["l10n_it_edi_govway_pa_signature"] = (
                self._l10n_it_edi_build_move_error(
                    message=_(
                        "Invoices to the Public Administration must be digitally "
                        "signed, which is not supported when sending through GovWay."
                    ),
                    records=moves,
                )
            )
        return errors

    def _l10n_it_edi_upload_single(self, file):
        company = self.company_id._l10n_it_edi_get_govway_company()
        if not company:
            return super()._l10n_it_edi_upload_single(file)
        content = base64.b64decode(file["xml"])
        root = etree.fromstring(content)
        subject = quote(company.l10n_it_edi_govway_subject, safe="")
        url = (
            f"{company.l10n_it_edi_govway_url.rstrip('/')}/govway/sdi/out/xml2soap/"
            f"{subject}/CentroServiziFatturaPA/SdIRiceviFile/v1"
        )
        try:
            response = requests.post(
                url,
                data=content,
                params={
                    "Versione": root.get("versione"),
                    "TipoFile": "XML",
                    "IdPaese": root.findtext(".//IdTrasmittente/IdPaese"),
                    "IdCodice": root.findtext(".//IdTrasmittente/IdCodice"),
                    # Only used if GovWay is configured not to generate the name
                    "NomeFile": file["filename"],
                },
                auth=(
                    company.l10n_it_edi_govway_user or "",
                    company.l10n_it_edi_govway_password or "",
                ),
                headers={"Content-Type": "application/xml"},
                timeout=TIMEOUT,
            )
        except requests.RequestException as e:
            raise AccountEdiProxyError("GovWay", message=str(e)) from e
        if not response.ok:
            raise AccountEdiProxyError(
                "GovWay", message=f"HTTP {response.status_code}: {response.text[:500]}"
            )
        sdi_identifier = response.headers.get("GovWay-SDI-IdentificativoSdI")
        if not sdi_identifier:
            raise AccountEdiProxyError(
                "GovWay",
                message=_(
                    "The SdI identifier is missing in the response. "
                    "Check the transaction in GovWay before sending again."
                ),
            )
        return {"id_transaction": sdi_identifier}

    def _l10n_it_edi_update_send_state(self):
        # GovWay delivers the notifications to Odoo, there is nothing to poll
        moves = self.filtered(
            lambda m: not m.company_id._l10n_it_edi_get_govway_company()
        )
        if moves:
            return super(AccountMove, moves)._l10n_it_edi_update_send_state()

    @api.model
    def _l10n_it_edi_govway_find_move(self, company, sdi_identifier):
        return self.search(
            [
                ("company_id", "child_of", company.id),
                ("l10n_it_edi_transaction", "=", sdi_identifier),
            ],
            limit=1,
        )

    @api.model
    def _l10n_it_edi_govway_receive_invoice(
        self, company, sdi_identifier, filename, content
    ):
        """Create the vendor bill, unless SdI has already delivered this file."""
        # This also skips self-invoices, which SdI sends back to the sender
        if self._l10n_it_edi_govway_find_move(company, sdi_identifier):
            return
        MailThread = self.env["mail.thread"]
        MailThread._l10n_it_edi_sdi_process_incoming_invoices(
            {"Message-Id": sdi_identifier},
            [MailThread._Attachment(filename, content, {})],
            company,
        )
        move = MailThread._l10n_it_edi_sdi_find_move_by_attachment_name(
            filename, company=company
        )
        if not move.l10n_it_edi_transaction:
            move.l10n_it_edi_transaction = sdi_identifier

    def _l10n_it_edi_govway_receive_notification(self, content):
        """Update the SdI state of the invoice from an SdI message."""
        self.ensure_one()
        sdi_state = NOTIFICATION_STATES.get(
            etree.QName(etree.fromstring(content)).localname
        )
        if not sdi_state:
            return
        parsed = self._l10n_it_edi_parse_notification(
            {"state": sdi_state, "xml_content": content}
        )
        transformed = self._l10n_it_edi_transform_notification(parsed)
        message = self._l10n_it_edi_get_message(transformed)
        self._l10n_it_edi_write_send_state(transformed, message)
