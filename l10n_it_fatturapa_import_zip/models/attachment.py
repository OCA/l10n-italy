#  Copyright 2023 Simone Rubino - TAKOBI
#  Copyright 2024 Simone Rubino - Aion Tech
#  Backport 12.0
#  License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import logging
import zipfile
from io import BytesIO
from posixpath import basename

from lxml import etree

from odoo import _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

# Only these files are considered inside the ZIP, also in subdirectories
ACCEPTED_EXTENSIONS = (".xml", ".p7m")


class _SkipFile(Exception):
    """Raised inside a savepoint to roll back a file that must be skipped."""


def _iter_zip_files(datas):
    """Yield (file name, content) of every e-invoice file in the ZIP.

    Files are read in memory, without extracting anything to disk:
    directories, hidden files (e.g. ``__MACOSX/._foo.xml``) and
    files with extensions other than XML and P7M are ignored.
    """
    zip_data = base64.b64decode(datas)
    try:
        zip_file = zipfile.ZipFile(BytesIO(zip_data))
    except zipfile.BadZipFile:
        raise UserError(_("The uploaded file is not a valid ZIP file."))
    with zip_file:
        for info in sorted(zip_file.infolist(), key=lambda i: i.filename):
            path = info.filename
            # ZipInfo.is_dir() is not available in Python 3.5
            if path.endswith("/"):
                continue
            name = basename(path)
            if (
                not name
                or name.startswith(".")
                or "__MACOSX" in path.split("/")
                or not name.lower().endswith(ACCEPTED_EXTENSIONS)
            ):
                continue
            yield name, zip_file.read(info)


def _get_field(record, field_name, default=False):
    """Value of a field that may not exist in older versions of the
    l10n_it_fatturapa_in module."""
    if field_name in record._fields:
        return record[field_name]
    return default


def _e_invoice_key(name):
    """Name of the e-invoice without the signature extension.

    ``IT01234567890_FPR03.xml.p7m`` and ``IT01234567890_FPR03.xml``
    are the same e-invoice: both have key ``it01234567890_fpr03.xml``.
    """
    key = name.lower()
    if key.endswith(".p7m"):
        key = key[:-len(".p7m")]
    return key


def _like_escape(value):
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _same_e_invoice_domain(name):
    """Domain of the e-bill files that are `name`, signed or not."""
    key = _like_escape(_e_invoice_key(name))
    return [
        "|",
        ("att_name", "=ilike", key),
        ("att_name", "=ilike", key + ".p7m"),
    ]


def _prefer_signed_files(files):
    """Keep only one file for each e-invoice, preferring the signed one.

    Return the files to import and, for every skipped file,
    the pair (skipped name, imported name).
    """
    by_key = {}
    for name, content in files:
        by_key.setdefault(_e_invoice_key(name), []).append((name, content))
    to_import, skipped = [], []
    for name, content in files:
        same = by_key[_e_invoice_key(name)]
        signed = [f for f in same if f[0].lower().endswith(".p7m")]
        chosen = (signed or same)[0]
        if chosen[0] == name and chosen not in to_import:
            to_import.append(chosen)
        elif chosen[0] != name:
            skipped.append((name, chosen[0]))
    return to_import, skipped


class FatturaPAAttachmentImportZIP(models.Model):
    _name = "fatturapa.attachment.import.zip"
    _description = "E-bill ZIP import"
    _inherits = {"ir.attachment": "ir_attachment_id"}
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"

    ir_attachment_id = fields.Many2one(
        "ir.attachment", "Attachment", required=True, ondelete="cascade"
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("done", "Completed"),
        ],
        string="State",
        default="draft",
        required=True,
        readonly=True,
    )
    import_log = fields.Text(
        "Import Log",
        readonly=True,
        help="Files that were skipped or could not be imported.",
    )
    messages = fields.Text(
        "Import Inconsistencies", readonly=True,
        compute="_compute_invoices_data"
    )
    xml_in_count = fields.Integer(
        string="XML In Count", compute="_compute_invoices_data"
    )
    invoices_in_count = fields.Integer(
        string="Invoices In Count", compute="_compute_invoices_data"
    )
    attachment_in_ids = fields.One2many(
        "fatturapa.attachment.in",
        "attachment_import_zip_id",
        string="Attachments In",
        readonly=True,
    )
    invoice_in_ids = fields.One2many(
        "account.invoice", "attachment_in_import_zip_id",
        string="Invoices In", readonly=True,
    )

    @api.model
    def create(self, vals):
        # ir.attachment in 12.0 keeps the file name in `datas_fname`
        if vals.get("datas_fname") and not vals.get("name"):
            vals["name"] = vals["datas_fname"]
        elif vals.get("name") and not vals.get("datas_fname"):
            vals["datas_fname"] = vals["name"]
        return super().create(vals)

    @api.onchange("datas_fname")
    def _onchange_datas_fname(self):
        if self.datas_fname:
            self.name = self.datas_fname

    @api.multi
    @api.depends(
        "attachment_in_ids",
        "invoice_in_ids",
        "invoice_in_ids.inconsistencies",
    )
    def _compute_invoices_data(self):
        for import_zip in self:
            import_zip.xml_in_count = len(import_zip.attachment_in_ids)
            import_zip.invoices_in_count = len(import_zip.invoice_in_ids)
            import_zip.messages = "\n\n".join(
                "{}:\n{}".format(inv.display_name, inv.inconsistencies)
                for inv in import_zip.invoice_in_ids
                if inv.inconsistencies
            )

    @api.multi
    def action_view_xml(self):
        self.ensure_one()
        action = self.env.ref(
            "l10n_it_fatturapa_in.action_fattura_pa_in"
        ).read()[0]
        action["context"] = {}
        action["domain"] = [("id", "in", self.attachment_in_ids.ids)]
        return action

    @api.multi
    def action_view_invoices(self):
        self.ensure_one()
        action = self.env.ref("account.action_vendor_bill_template").read()[0]
        action["context"] = {
            "default_type": "in_invoice",
            "type": "in_invoice",
            "journal_type": "purchase",
        }
        action["domain"] = [("id", "in", self.invoice_in_ids.ids)]
        return action

    @api.model
    def _is_issued_by_company(self, attachment, company):
        """True if the supplier (cedente) of the e-invoice is the company."""
        if "xml_supplier_id" in attachment._fields:
            return attachment.xml_supplier_id == company.partner_id
        # Older l10n_it_fatturapa_in: read the VAT of the supplier
        company_vat = (company.partner_id.vat or "").upper().replace(" ", "")
        if not company_vat:
            return False
        root = etree.fromstring(attachment.get_xml_string())
        id_fiscale = root.xpath(
            "//*[local-name()='CedentePrestatore']"
            "/*[local-name()='DatiAnagrafici']"
            "/*[local-name()='IdFiscaleIVA']")
        if not id_fiscale:
            return False
        supplier_vat = "".join(
            id_fiscale[0].xpath("*[local-name()='IdPaese']/text()")
            + id_fiscale[0].xpath("*[local-name()='IdCodice']/text()")
        ).upper().replace(" ", "")
        return supplier_vat == company_vat

    def _import_file(self, name, content, company):
        """Create the `fatturapa.attachment.in` for one file and import it.

        Return a log message if the file was skipped or failed, else None.
        """
        attachment_model = self.env["fatturapa.attachment.in"]
        existing = attachment_model.search(
            _same_e_invoice_domain(name), limit=1)
        if existing:
            if existing.att_name == name:
                return _("%s: already imported, skipped.") % name
            return _(
                "%s: already imported as %s, skipped."
            ) % (name, existing.att_name)

        # 1. Create the e-bill file; roll back if it is not a vendor bill
        try:
            with self.env.cr.savepoint():
                attachment = attachment_model.create({
                    "name": name,
                    "datas_fname": name,
                    "datas": base64.b64encode(content),
                    "attachment_import_zip_id": self.id,
                    "company_id": company.id,
                })
                parsing_error = _get_field(
                    attachment, "e_invoice_parsing_error")
                if parsing_error:
                    # Keep it: the user can fix and import it manually
                    return _("%s: could not be parsed: %s") % (
                        name, parsing_error)
                if self._is_issued_by_company(attachment, company):
                    raise _SkipFile()
        except _SkipFile:
            self.env.clear()
            return _(
                "%s: issued by the company itself (customer invoice), "
                "skipped: only vendor bills are imported."
            ) % name
        except Exception as e:
            self.env.clear()
            _logger.exception("ZIP import: cannot create e-bill %s", name)
            return _("%s: cannot be created: %s") % (name, e)

        # 2. Create the draft bills; on error keep the e-bill file
        try:
            with self.env.cr.savepoint():
                wizard = self.env["wizard.import.fatturapa"].with_context(
                    active_ids=attachment.ids,
                    active_model=attachment._name,
                ).create({})
                wizard.importFatturaPA()
        except Exception as e:
            self.env.clear()
            _logger.warning("ZIP import: cannot import e-bill %s: %s", name, e)
            return _(
                "%s: e-bill file created, but bill not created: %s"
            ) % (name, e)
        return None

    @api.multi
    def action_import(self):
        self.ensure_one()
        if self.state != "draft":
            raise UserError(_("This ZIP file has already been imported."))
        if not self.datas:
            raise UserError(_("Please upload a ZIP file."))
        company = self.company_id or self.env.user.company_id
        files = list(_iter_zip_files(self.datas))
        if not files:
            raise UserError(_("No XML or P7M file found in the ZIP file."))

        # The received date is unknown when importing from a ZIP:
        # register the bills on the invoice date
        # (only if the installed l10n_it_fatturapa_in has the setting)
        sudo_company = company.sudo()
        has_registration_date = \
            "in_invoice_registration_date" in sudo_company._fields
        if has_registration_date:
            original_registration_date = \
                sudo_company.in_invoice_registration_date
            sudo_company.in_invoice_registration_date = "inv_date"
        files_count = len(files)
        files, skipped = _prefer_signed_files(files)
        log = [
            _("%s: skipped, the same e-invoice is imported from %s.")
            % (name, chosen_name)
            for name, chosen_name in skipped
        ]
        try:
            for name, content in files:
                message = self._import_file(name, content, company)
                if message:
                    log.append(message)
        finally:
            if has_registration_date:
                sudo_company.in_invoice_registration_date = \
                    original_registration_date

        # No tracking: logging in the chatter fails when the user
        # has no email address, and that must not undo the import
        self.with_context(tracking_disable=True).write({
            "state": "done",
            "import_log": "\n".join(log) or False,
        })
        summary = _(
            "Imported %d files: %d e-bill files, %d bills, %d warnings."
        ) % (files_count, len(self.attachment_in_ids),
             len(self.invoice_in_ids), len(log))
        try:
            with self.env.cr.savepoint():
                self.message_post(body=summary)
        except UserError as e:
            self.env.clear()
            _logger.warning("ZIP import: summary not posted: %s", e)
        return True


class FatturaPAAttachmentIn(models.Model):
    _inherit = "fatturapa.attachment.in"

    attachment_import_zip_id = fields.Many2one(
        "fatturapa.attachment.import.zip",
        "E-bill ZIP import",
        readonly=True,
        ondelete="restrict",
    )
