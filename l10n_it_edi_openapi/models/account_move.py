# Copyright 2026 Openindustry.it
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import logging
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.osv import expression

from odoo.addons.account_edi_proxy_client.models.account_edi_proxy_user import (
    AccountEdiProxyError,
)
from odoo.addons.l10n_it_edi.models.account_move import WAITING_STATES

_logger = logging.getLogger(__name__)

PAGE_SIZE = 30

# Openapi marking of the invoice -> l10n_it_edi SdI state and PA outcome
MARKING_STATES = {
    "rejected": ("notificaScarto", False),
    "invoice-error": ("notificaScarto", False),
    "delivered": ("ricevutaConsegna", False),
    "delivered-pa": ("ricevutaConsegna", False),
    "not-delivered": ("notificaMancataConsegna", False),
    "accepted-pa": ("notificaEsito", "EC01"),
    "rejected-pa": ("notificaEsito", "EC02"),
    "deadline-terms": ("notificaDecorrenzaTermini", False),
}

# Documents issued by the customer, that SdI also delivers to the customer itself
SELF_DOCUMENT_TYPES = (
    "TD16",
    "TD17",
    "TD18",
    "TD19",
    "TD20",
    "TD21",
    "TD22",
    "TD23",
    "TD27",
    "TD28",
)


class AccountMove(models.Model):
    _inherit = "account.move"

    def _l10n_it_edi_upload_single(self, file):
        company = self.company_id._l10n_it_edi_get_openapi_company()
        if not company:
            return super()._l10n_it_edi_upload_single(file)
        result = company._l10n_it_edi_openapi_request_json(
            "POST",
            "invoices",
            data=base64.b64decode(file["xml"]),
            headers={"Content-Type": "application/xml"},
        )
        uuid = (result.get("data") or {}).get("uuid")
        if not uuid:
            raise AccountEdiProxyError(
                "Openapi",
                message=result.get("message")
                or _("The invoice identifier is missing in the response."),
            )
        return {"id_transaction": uuid}

    def _l10n_it_edi_update_send_state(self):
        openapi_moves = self.filtered(
            lambda m: m.company_id._l10n_it_edi_get_openapi_company()
        )
        for move in openapi_moves:
            move._l10n_it_edi_openapi_update_send_state()
        if moves := self - openapi_moves:
            return super(AccountMove, moves)._l10n_it_edi_update_send_state()

    def _l10n_it_edi_openapi_update_send_state(self):
        """Update the SdI state from the status of the invoice in Openapi."""
        self.ensure_one()
        company = self.company_id._l10n_it_edi_get_openapi_company()
        uuid = self.l10n_it_edi_transaction
        try:
            result = company._l10n_it_edi_openapi_request_json(
                "GET", f"invoices/{uuid}"
            )
            invoice = result.get("data") or {}
            if invoice.get("marking") not in MARKING_STATES:
                return
            errors = []
            if invoice["marking"] == "rejected":
                errors = self._l10n_it_edi_openapi_get_errors(company, uuid)
        except AccountEdiProxyError as e:
            raise UserError(
                _("Error while reading the invoice status: %s", e.message)
            ) from e
        sdi_state, outcome = MARKING_STATES[invoice["marking"]]
        transformed = self._l10n_it_edi_transform_notification(
            {
                "sdi_state": sdi_state,
                "outcome": outcome,
                "errors": errors or [(False, invoice.get("notice") or "")],
            }
        )
        if transformed["l10n_it_edi_state"] != self.l10n_it_edi_state:
            message = self._l10n_it_edi_get_message(transformed)
            self._l10n_it_edi_write_send_state(transformed, message)

    @api.model
    def _l10n_it_edi_openapi_get_errors(self, company, uuid):
        """Return the (code, description) errors of the SdI rejection."""
        result = company._l10n_it_edi_openapi_request_json(
            "GET", f"invoices_notifications/{uuid}"
        )
        errors = []
        for notification in result.get("data") or []:
            if notification["type"] == "NS":
                error = (notification["message"].get("lista_errori") or {}).get(
                    "Errore", []
                )
                errors += error if isinstance(error, list) else [error]
        return [(e.get("Codice"), e.get("Descrizione") or "") for e in errors]

    def cron_l10n_it_edi_download_and_update(self):
        result = super().cron_l10n_it_edi_download_and_update()
        companies = self.env["res.company"].search(
            [("l10n_it_edi_use_openapi", "=", True)]
        )
        for company in companies:
            moves = self.with_company(company)
            for move in moves.search(moves._l10n_it_edi_openapi_waiting_domain()):
                try:
                    move._l10n_it_edi_update_send_state()
                except UserError as e:
                    _logger.error("Openapi, invoice %s: %s", move.name, e)
            try:
                moves._l10n_it_edi_openapi_receive_invoices(company)
            except AccountEdiProxyError as e:
                _logger.error("Openapi, vendor bills of %s: %s", company.name, e)
        return result

    @api.model
    def _l10n_it_edi_openapi_waiting_domain(self):
        # Invoices to the PA (6 characters code) also wait for the customer outcome
        return [
            ("company_id", "child_of", self.env.company.id),
            ("l10n_it_edi_transaction", "!=", False),
            *expression.OR(
                [
                    [("l10n_it_edi_state", "in", WAITING_STATES)],
                    [
                        ("l10n_it_edi_state", "=", "forwarded"),
                        ("commercial_partner_id.l10n_it_pa_index", "=ilike", "_" * 6),
                    ],
                ]
            ),
        ]

    @api.model
    def _l10n_it_edi_openapi_receive_invoices(self, company):
        """Create the vendor bills that reached Openapi since the last reception."""
        today = fields.Date.today()
        date_from = company.l10n_it_edi_openapi_receive_from or today
        fiscal_ids = {
            (company.vat or "").removeprefix("IT"),
            company.partner_id._l10n_it_edi_normalized_codice_fiscale() or "",
        }
        params = {
            "type": 1,
            "recipient": ",".join(sorted(filter(None, fiscal_ids))),
            "createdAt[after]": fields.Date.to_string(date_from),
        }
        page, has_more = 1, True
        while has_more:
            result = company._l10n_it_edi_openapi_request_json(
                "GET",
                "invoices",
                params={**params, "page": page, "itemsPerPage": PAGE_SIZE},
            )
            invoices = result.get("data") or []
            for invoice in invoices:
                self._l10n_it_edi_openapi_receive_invoice(company, invoice)
            has_more = bool(invoices) and result.get("hasMore")
            page += 1
        # Keep one day of margin, bills already received are skipped
        company.l10n_it_edi_openapi_receive_from = max(
            date_from, today - timedelta(days=1)
        )

    @api.model
    def _l10n_it_edi_openapi_receive_invoice(self, company, invoice):
        uuid = invoice["uuid"]
        domain = [("company_id", "child_of", company.id)]
        if self.search_count([*domain, ("l10n_it_edi_transaction", "=", uuid)]):
            return
        content = company._l10n_it_edi_openapi_request(
            "GET", f"invoices_download/{uuid}", accept="application/octet-stream"
        ).content
        if self._l10n_it_edi_openapi_is_sent_self_invoice(domain, content):
            return
        filename = invoice.get("sdi_file_name") or f"{uuid}.xml"
        MailThread = self.env["mail.thread"]
        MailThread._l10n_it_edi_sdi_process_incoming_invoices(
            {"Message-Id": uuid},
            [MailThread._Attachment(filename, content, {})],
            company,
        )
        move = MailThread._l10n_it_edi_sdi_find_move_by_attachment_name(
            filename, company=company
        )
        if not move.l10n_it_edi_transaction:
            move.l10n_it_edi_transaction = uuid

    @api.model
    def _l10n_it_edi_openapi_is_sent_self_invoice(self, domain, content):
        """Openapi gives a new identifier to self-invoices when they come back."""
        root = self.env["ir.attachment"]._parse_xml_with_recovery(content)
        if root is None:
            return False
        document_type = root.findtext(".//DatiGeneraliDocumento/TipoDocumento")
        number = root.findtext(".//DatiGeneraliDocumento/Numero")
        return bool(
            document_type in SELF_DOCUMENT_TYPES
            and number
            and self.search_count(
                [
                    *domain,
                    ("name", "=", number),
                    ("l10n_it_edi_transaction", "!=", False),
                ]
            )
        )
