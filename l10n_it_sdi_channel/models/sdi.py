# Copyright 2018 Sergio Corato (https://efatto.it)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import io
import logging
import random
import re
import string
import zipfile

from lxml import etree

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.fields import first

FATTURAPA_IN_REGEX = (
    "^(IT[a-zA-Z0-9]{11,16}|"
    "(?!IT)[A-Z]{2}[a-zA-Z0-9]{2,28})"
    "_[a-zA-Z0-9]{1,5}"
    "\\.(xml|XML|Xml|zip|ZIP|Zip|p7m|P7M|P7m)"
    "(\\.(p7m|P7M|P7m))?$"
)

fatturapa_regex = re.compile(FATTURAPA_IN_REGEX)

_logger = logging.getLogger(__name__)


class SdiChannel(models.Model):
    _name = "sdi.channel"
    _inherit = "mail.thread"
    _description = "ES channel"

    name = fields.Char(required=True, translate=True)
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        default=lambda self: self.env.company,
    )
    channel_type = fields.Selection(
        string="ES channel type",
        selection=[],
        required=True,
        help="Channels (Pec, Web, Sftp) could be provided by external modules.",
    )

    def send(self, attachment_out_ids, send_as_zip=None):
        """
        Send `attachment_out_ids` to SdI.

        Each channel will define a method send_via_<channel_type>.

        The method will receive a recordset of
        Electronic Invoice (`fatturapa.attachment.out`)
        that have to be sent to SdI.

        The method will take care of updating the state
        of each Electronic Invoice that has managed to send.

        By default, multiple Electronic Invoices are sent in a single ZIP
        archive; set `send_as_zip` to force or prevent this behavior.
        """
        self.ensure_one()
        if send_as_zip is None:
            send_as_zip = self.env.context.get("send_as_zip")
        if send_as_zip is None:
            send_as_zip = len(attachment_out_ids) > 1
        channel = self.with_context(send_as_zip=send_as_zip)
        channel_type = channel.channel_type
        send_method_name = "send_via_" + channel_type
        send_method = getattr(channel, send_method_name)
        return send_method(attachment_out_ids)

    @api.model
    def _get_sdi_zip_file_name(self):
        """Get a unique file name for a ZIP archive of Electronic Invoices."""
        attachment_model = self.env["fatturapa.attachment.out"]
        ir_attachment_model = self.env["ir.attachment"]
        vat = attachment_model.get_file_vat()
        while True:
            progressive = "".join(
                random.choice(string.ascii_uppercase + string.digits)
                for _dummy in range(5)
            )
            zip_name = f"{vat}_{progressive}.zip"
            if not ir_attachment_model.search_count(
                [("name", "=", zip_name)]
            ) and not attachment_model.file_name_exists(progressive):
                return zip_name

    @api.model
    def _prepare_sdi_zip(self, attachment_out_ids):
        """Create a ZIP archive containing `attachment_out_ids`."""
        for attachment in attachment_out_ids:
            if not attachment.datas or not attachment.name:
                raise UserError(_("File content and file name are mandatory"))

        zip_content = io.BytesIO()
        with zipfile.ZipFile(
            zip_content,
            mode="w",
            compression=zipfile.ZIP_DEFLATED,
        ) as zip_file:
            for attachment in attachment_out_ids:
                zip_file.writestr(
                    attachment.name,
                    base64.b64decode(attachment.datas),
                )
        return self.env["ir.attachment"].create(
            {
                "name": self._get_sdi_zip_file_name(),
                "datas": base64.encodebytes(zip_content.getvalue()),
                "mimetype": "application/zip",
                "type": "binary",
            }
        )

    @api.model
    def _prepare_attachment_in_values(
        self,
        file_name,
        file_content,
        **default_values,
    ):
        """
        Get values to create an Electronic Bill (`fatturapa.attachment.in`).

        If this bill is already contained in other Electronic Bills,
        no values are returned.
        """
        attachment_model = self.env["fatturapa.attachment.in"]

        # If a company is specified, attachments are searched
        # using the e-invoice user configured in that company.
        company_id = default_values.get("company_id")
        if company_id:
            company = self.env["res.company"].browse(company_id)
            e_invoice_user = company.e_invoice_user_id
            if e_invoice_user:
                attachment_model = attachment_model.with_user(e_invoice_user.id)
        existing_attachments = attachment_model.search(
            [
                ("name", "=", file_name),
            ]
        )
        if existing_attachments:
            _logger.info(
                "Electronic bill %s already processed"
                % existing_attachments.mapped("name")
            )
            attachment_values = dict()
        else:
            attachment_values = default_values
            attachment_values.update(
                {
                    "name": file_name,
                    "datas": base64.encodebytes(file_content),
                }
            )
        return attachment_values

    @api.model
    def _process_single_fe(
        self,
        file_name,
        file_content,
        **default_values,
    ):
        """
        Extract values from SdI file to create Electronic Bill(s).

        Note that processing a single SdI file
        might produce many Electronic Bills
        when the SdI file is an archive (.zip).
        """
        attachments_values = list()
        is_archive = file_name.lower().endswith(".zip")
        if is_archive:
            # Create one Electronic Bill for each file in the archive
            with zipfile.ZipFile(io.BytesIO(file_content)) as zip_file:
                for compressed_file_name in zip_file.namelist():
                    if fatturapa_regex.match(compressed_file_name):
                        compressed_file = zip_file.open(compressed_file_name)
                        compressed_file_content = compressed_file.read()
                        attachment_values = self._prepare_attachment_in_values(
                            compressed_file_name,
                            compressed_file_content,
                            **default_values,
                        )
                        if attachment_values:
                            attachments_values.append(attachment_values)
        else:
            attachment_values = self._prepare_attachment_in_values(
                file_name,
                file_content,
                **default_values,
            )
            if attachment_values:
                attachments_values.append(attachment_values)

        return attachments_values

    @api.model
    def receive_fe(
        self,
        file_name_content_dict,
        metadata_file_name_content_dict,
        **default_values,
    ):
        """
        Save Electronic Bills received from SdI.

        Note that saving the Electronic Bills
        does not depend on the channel record;
        if any channel-specific value has to be saved in the records,
        it can be added in `default_values`.

        :param file_name_content_dict: Dictionary mapping
            file names to their content for each Electronic Bill.
        :param metadata_file_name_content_dict: Dictionary mapping
            file names to their content for each Metadata file.
        :param default_values: Default values
            for the creation of Electronic Bill.
        :return: the created Electronic Bills (`fatturapa.attachment.in`).
        """
        all_attachments_values = list()
        for file_name, file_content in file_name_content_dict.items():
            attachments_values = self._process_single_fe(
                file_name,
                file_content,
                **default_values,
            )
            if attachments_values:
                all_attachments_values.extend(attachments_values)

        attachment_model = self.env["fatturapa.attachment.in"]
        # Attachments will be created in a specific company:
        # use the configured user to create them.
        company_id = default_values.get("company_id")
        if company_id:
            company = self.env["res.company"].browse(company_id)
            e_invoice_user = company.e_invoice_user_id
            if e_invoice_user:
                attachment_model = attachment_model.with_user(e_invoice_user.id)

        attachments = attachment_model.create(all_attachments_values)
        for attachment in attachments:
            attachment.message_post(
                subject=_("Received new e-bill: {att_name}").format(
                    att_name=attachment.att_name,
                ),
                subtype_xmlid="l10n_it_sdi_channel.e_bill_received",
            )
        return attachments

    @api.model
    def _search_attachment_out_by_notification(
        self,
        response_name,
        response_content,
    ):
        """Search Electronic Invoice referenced by this notification"""
        attachment_model = self.env["fatturapa.attachment.out"]
        attachment = attachment_model.browse()

        root = etree.fromstring(response_content)
        file_name = root.find("NomeFile")

        if file_name is not None:
            file_name = file_name.text
            unsigned_file_name = file_name.replace(".p7m", "")
            attachment = attachment_model.search(
                [
                    "|",
                    ("name", "=", file_name),
                    ("name", "=", unsigned_file_name),
                ]
            )
            if len(attachment) > 1:
                _logger.info("More than 1 out invoice found for incomingmessage")
                attachment = first(attachment)
        return attachment

    def _process_single_notification(
        self,
        attachment,
        notification_type,
        parsed_notification,
    ):
        """
        Update `attachment` based on the content of the notification.
        """
        id_sdi = parsed_notification.find("IdentificativoSdI")
        receipt_dt = parsed_notification.find("DataOraRicezione")
        message_id = parsed_notification.find("MessageId")

        id_sdi = id_sdi.text if id_sdi is not None else False
        receipt_dt = receipt_dt.text if receipt_dt is not None else False
        message_id = message_id.text if message_id is not None else False

        # 2A. Notifica di Scarto
        if notification_type == "NS":
            error_list = parsed_notification.find("ListaErrori")
            error_str = ""
            for error in error_list:
                codice = (
                    error.find("Codice").text
                    if error.find("Codice") is not None
                    else ""
                )
                descrizione = (
                    error.find("Descrizione").text
                    if error.find("Descrizione") is not None
                    else ""
                )
                suggerimento = (
                    error.find("Suggerimento").text
                    if error.find("Suggerimento") is not None
                    else ""
                )
                error_str += f"\n[{codice}] {descrizione} {suggerimento}"
            return attachment.write(
                {
                    "state": "sender_error",
                    "last_sdi_response": f"SdI ID: {id_sdi}; "
                    f"Message ID: {message_id};"
                    f"Receipt date: {receipt_dt}; "
                    f"Error: {error_str}",
                }
            )

        # 3A. Mancata consegna
        if notification_type == "MC":
            missed_delivery_note = parsed_notification.find("Descrizione").text
            return attachment.write(
                {
                    "state": "recipient_error",
                    "last_sdi_response": f"SdI ID: {id_sdi}; "
                    f"Message ID: {message_id}; Receipt date: {receipt_dt}; "
                    f"Missed delivery note: {missed_delivery_note}",
                }
            )

        # 3B. Ricevuta di Consegna
        if notification_type == "RC":
            delivery_dt = parsed_notification.find("DataOraConsegna").text
            return attachment.write(
                {
                    "state": "validated",
                    "delivered_date": fields.Datetime.now(),
                    "last_sdi_response": f"SdI ID: {id_sdi}; "
                    f"Message ID: {message_id}; "
                    f"Receipt date: {receipt_dt}; "
                    f"Delivery date: {delivery_dt}",
                }
            )

        # 4A. Notifica Esito per PA
        if notification_type == "NE":
            esito_committente = parsed_notification.find("EsitoCommittente")
            if esito_committente is not None:
                # more than one esito?
                esito = esito_committente.find("Esito")
                if esito is not None:
                    if esito.text == "EC01":
                        state = "accepted"
                    elif esito.text == "EC02":
                        state = "rejected"
                    return attachment.write(
                        {
                            "state": state,
                            "last_sdi_response": f"SdI ID: {id_sdi}; "
                            f"Message ID: {message_id}; "
                            f"Response: {esito.text}",
                        }
                    )

        # 5. Decorrenza Termini per PA
        if notification_type == "DT":
            description = parsed_notification.find("Descrizione")
            if description is not None:
                return attachment.write(
                    {
                        "state": "validated",
                        "last_sdi_response": f"SdI ID: {id_sdi}; "
                        f"Message ID: {message_id}; "
                        f"Receipt date: {receipt_dt}; "
                        f"Description: {description.text}",
                    }
                )

        # 6. Avvenuta Trasmissione per PA
        if notification_type == "AT":
            description = parsed_notification.find("Descrizione")
            if description is not None:
                return attachment.write(
                    {
                        "state": "accepted",
                        "last_sdi_response": f"SdI ID: {id_sdi}; "
                        f"Message ID: {message_id}; "
                        f"Receipt date: {receipt_dt}; "
                        f"Description: {description.text}",
                    }
                )
        # Notification has not been managed
        return False

    @api.model
    def receive_notification(
        self,
        response_name_content_dict,
    ):
        """
        Find and update the Electronic Invoices referenced by SdI notifications.

        Note that updating the Electronic Invoices
        does not depend on the channel record.

        :param response_name_content_dict: Dictionary mapping
            file names to their content (bytes)
            for each SdI notification.
        :return: the updated Electronic Invoices (`fatturapa.attachment.out`).
        """
        attachments = self.env["fatturapa.attachment.out"].browse()
        for response_name, response_content in response_name_content_dict.items():
            if response_name.lower().endswith(".zip"):
                # not implemented, case of AT, todo
                continue

            message_type = response_name.split("_")[2]
            root = etree.fromstring(response_content)
            file_name = root.find("NomeFile")

            attachment = self._search_attachment_out_by_notification(
                response_name,
                response_content,
            )
            if not attachment:
                # Metadati
                if message_type == "MT":
                    # out invoice not found, so it is an incoming invoice
                    continue
                else:
                    _logger.info(f"Error: FatturaPA {file_name} not found.")
                    # TODO Send a mail warning
                    continue
            else:
                self._process_single_notification(
                    attachment,
                    message_type,
                    root,
                )
                attachments |= attachment
        return attachments
