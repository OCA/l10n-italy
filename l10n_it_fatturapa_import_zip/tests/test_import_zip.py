#  Copyright 2023 Simone Rubino - TAKOBI
#  Copyright 2024 Simone Rubino - Aion Tech
#  Backport 12.0
#  License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import io
import zipfile

from odoo.exceptions import UserError

from odoo.addons.l10n_it_fatturapa_in.tests.fatturapa_common import \
    FatturapaCommon

from ..models.attachment import _same_e_invoice_domain

MODULE = "l10n_it_fatturapa_import_zip"


class TestImportZIP(FatturapaCommon):

    def setUp(self):
        super().setUp()
        # FatturapaCommon shares one transaction among all the tests:
        # isolate each test so that imported files do not leak
        self.cr.execute("SAVEPOINT test_import_zip")
        self.addCleanup(self._rollback_test)
        self.import_zip_model = self.env["fatturapa.attachment.import.zip"]
        self.company = self.env.user.company_id
        # The company issued ITNREGCM80H30D612D_20003.xml:
        # it must be recognized as a customer invoice and skipped
        self.company.partner_id.vat = "IT06948880486"
        self.company.in_invoice_registration_date = "rec_date"
        # Older l10n_it_fatturapa_in (e.g. 12.0.2.2.4) raise on parsing
        # errors instead of keeping the file with the error
        self.parsing_error_kept = "e_invoice_parsing_error" in \
            self.env["fatturapa.attachment.in"]._fields

    def _rollback_test(self):
        self.cr.execute("ROLLBACK TO SAVEPOINT test_import_zip")
        self.env.clear()

    def _create_zip_import(self, file_name="xml_import.zip"):
        return self.import_zip_model.create({
            "datas_fname": file_name,
            "datas": self.getFile(file_name, module_name=MODULE)[1],
        })

    def test_import_zip(self):
        import_zip = self._create_zip_import()
        self.assertEqual(import_zip.name, "xml_import.zip")
        import_zip.action_import()

        self.assertEqual(import_zip.state, "done")
        attachments = import_zip.attachment_in_ids
        # 002, 003, FPR03 (p7m in subfolder), 009 and the broken fake p7m;
        # the customer invoice, the TXT and __MACOSX files are not there
        expected = [
            "IT05979361218_002.xml",
            "IT05979361218_003.xml",
            "IT01234567890_FPR03.xml.p7m",
            "IT05979361218_009.xml",
        ]
        if self.parsing_error_kept:
            expected.append("IT05979361218_fake.xml.p7m")
        self.assertEqual(
            sorted(attachments.mapped("att_name")), sorted(expected))
        self.assertFalse(self.attach_model.search(
            [("att_name", "=", "ITNREGCM80H30D612D_20003.xml")]))

        # FPR03 contains 2 bills
        invoices = import_zip.invoice_in_ids
        self.assertEqual(len(invoices), 4)
        self.assertEqual(import_zip.invoices_in_count, 4)
        self.assertTrue(all(inv.type == "in_invoice" for inv in invoices))
        self.assertTrue(all(inv.state == "draft" for inv in invoices))
        # The received date is unknown: bills are registered
        # on the invoice date and the company setting is restored
        for invoice in invoices:
            self.assertEqual(invoice.date, invoice.date_invoice)
        self.assertEqual(self.company.in_invoice_registration_date, "rec_date")

        log = import_zip.import_log
        self.assertIn("ITNREGCM80H30D612D_20003.xml: issued by the company", log)
        if self.parsing_error_kept:
            self.assertIn(
                "IT05979361218_fake.xml.p7m: could not be parsed", log)
        else:
            self.assertIn(
                "IT05979361218_fake.xml.p7m: cannot be created", log)
        self.assertIn(
            "IT05979361218_009.xml: e-bill file created, but bill not created",
            log)
        # Signed and plain file of the same e-invoice: only the signed one
        self.assertIn(
            "IT01234567890_FPR03.xml: skipped, the same e-invoice is "
            "imported from IT01234567890_FPR03.xml.p7m.",
            log)
        self.assertFalse(self.attach_model.search(
            [("att_name", "=", "IT01234567890_FPR03.xml")]))

        with self.assertRaises(UserError):
            import_zip.action_import()

    def test_plain_after_signed(self):
        """The plain XML is skipped if the signed file was imported before."""
        self._create_zip_import().action_import()
        plain = self._create_zip_import("xml_plain.zip")
        plain.action_import()
        self.assertFalse(plain.attachment_in_ids)
        self.assertFalse(plain.invoice_in_ids)
        self.assertIn(
            "IT01234567890_FPR03.xml: already imported as "
            "IT01234567890_FPR03.xml.p7m, skipped.",
            plain.import_log)

    def test_signed_after_plain(self):
        """The signed file is skipped if the plain XML was imported before."""
        self._create_zip_import("xml_plain.zip").action_import()
        import_zip = self._create_zip_import()
        import_zip.action_import()
        self.assertNotIn(
            "IT01234567890_FPR03.xml.p7m",
            import_zip.attachment_in_ids.mapped("att_name"))
        self.assertIn(
            "IT01234567890_FPR03.xml.p7m: already imported as "
            "IT01234567890_FPR03.xml, skipped.",
            import_zip.import_log)
        self.assertEqual(self.attach_model.search_count(
            [("att_name", "ilike", "IT01234567890_FPR03")]), 1)

    def test_same_e_invoice_key(self):
        """Underscores in the file name are not LIKE wildcards."""
        self._create_zip_import("xml_plain.zip").action_import()
        domain = _same_e_invoice_domain("IT01234567890XFPR03.xml")
        self.assertFalse(self.attach_model.search(domain))
        domain = _same_e_invoice_domain("it01234567890_fpr03.XML.P7M")
        self.assertTrue(self.attach_model.search(domain))

    def test_import_zip_twice(self):
        """Files already imported are skipped."""
        self._create_zip_import().action_import()
        second = self._create_zip_import()
        second.action_import()
        self.assertFalse(second.attachment_in_ids)
        self.assertIn(
            "IT05979361218_003.xml: already imported, skipped.",
            second.import_log)

    def test_no_e_invoice(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as zip_file:
            zip_file.writestr("readme.txt", "nothing to import")
        import_zip = self.import_zip_model.create({
            "datas_fname": "empty.zip",
            "datas": base64.b64encode(buffer.getvalue()),
        })
        with self.assertRaises(UserError):
            import_zip.action_import()

    def test_not_a_zip(self):
        import_zip = self.import_zip_model.create({
            "datas_fname": "fake.zip",
            "datas": base64.b64encode(b"not a zip"),
        })
        with self.assertRaises(UserError):
            import_zip.action_import()

    def test_billing_user(self):
        """A user other than the admin can import a ZIP."""
        billing_user = getattr(self, "billing_user", None)
        if not billing_user:
            billing_user = self.env["res.users"].create({
                "name": "Billing user",
                "login": "zip_billing_user",
                "email": "zip_billing_user@example.com",
                "groups_id": [(6, 0, [
                    # Older l10n-italy versions need the billing manager
                    # to import e-bills, also without this module
                    self.env.ref("account.group_account_manager").id,
                    self.env.ref("base.group_partner_manager").id,
                ])],
            })
        import_zip = self._create_zip_import().sudo(billing_user)
        import_zip.action_import()
        self.assertEqual(len(import_zip.invoice_in_ids), 4)
        self.assertTrue(import_zip.sudo(self.env.user).ir_attachment_id.read())

    def test_issued_by_company_old_version(self):
        """Older l10n_it_fatturapa_in without `xml_supplier_id`:
        the supplier VAT is read from the XML."""
        xml = self.getFile(
            "ITNREGCM80H30D612D_20003.xml",
            module_name="l10n_it_fatturapa_in")[1]

        class OldAttachment:
            _fields = {}

            def get_xml_string(self):
                return base64.b64decode(xml)

        import_zip = self.import_zip_model
        self.assertTrue(
            import_zip._is_issued_by_company(OldAttachment(), self.company))
        self.company.partner_id.vat = "IT05979361218"
        self.assertFalse(
            import_zip._is_issued_by_company(OldAttachment(), self.company))
