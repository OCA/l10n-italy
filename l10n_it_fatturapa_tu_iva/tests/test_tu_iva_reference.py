# Copyright 2026 Odoo Community Association (OCA)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
from datetime import date

from lxml import etree

from odoo.tests import tagged

from odoo.addons.l10n_it_fatturapa_out.tests.fatturapa_common import FatturaPACommon
from odoo.addons.l10n_it_fatturapa_tu_iva.hooks import post_init_hook

OLD_N1_REFERENCE = "Art. 15 DPR 633/1972"
NEW_N1_REFERENCE = "Art. 29, c. 1, D.Lgs. 10/2026"
OLD_N21_REFERENCE = "Art. 7 DPR 633/1972"
OLD_N22_REFERENCE = "Art. 9 DPR 633/1972"
OLD_N7_REFERENCE = "Art. 40, c. 3, DPR 633/1972"


@tagged("post_install", "-at_install")
class TestTuIvaReference(FatturaPACommon):
    def setUp(self):
        super().setUp()
        self.company = self.env.ref("base.main_company")
        self.company.partner_id.country_id = self.env.ref("base.it")
        self.tax_count = 0
        self.tax_n1 = self._create_tax()
        self.tax_n21 = self._create_tax(kind="n2_1", law_reference=OLD_N21_REFERENCE)
        self.tax_n22 = self._create_tax(kind="n2_2", law_reference=OLD_N22_REFERENCE)
        self.tax_n7 = self._create_tax(kind="n7", law_reference=OLD_N7_REFERENCE)
        # The references of the taxes existing in the database are updated at
        # the installation of the module.
        post_init_hook(self.env.cr, None)

    def _create_tax(self, kind="n1", law_reference=OLD_N1_REFERENCE):
        """Tax with a reference of the repealed VAT decrees, as in the DB."""
        # The name of a tax is unique for company and scope in this version.
        self.tax_count += 1
        vals = {
            "name": "VAT 0%% custom %s" % self.tax_count,
            "amount": 0.0,
            "amount_type": "percent",
            "type_tax_use": "sale",
            "law_reference": law_reference,
            "account_id": self.a_sale.id,
            "refund_account_id": self.a_sale.id,
        }
        if kind:
            vals["kind_id"] = self.env.ref("l10n_it_account_tax_kind.%s" % kind).id
        return self.env["account.tax"].create(vals)

    def _create_invoice(self, invoice_date, taxes):
        """Invoice with one line per tax."""
        taxes = taxes if isinstance(taxes, (list, tuple)) else [taxes]
        return self.env["account.invoice"].create(
            {
                "type": "out_invoice",
                "date_invoice": invoice_date,
                "date": invoice_date,
                "partner_id": self.res_partner_fatturapa_0.id,
                "journal_id": self.sales_journal.id,
                "account_id": self.a_recv.id,
                "payment_term_id": self.account_payment_term.id,
                "currency_id": self.EUR.id,
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "account_id": self.a_sale.id,
                            "product_id": self.product_product_10.id,
                            "name": "line",
                            "quantity": 1.0,
                            "uom_id": self.product_uom_unit.id,
                            "price_unit": 100.0,
                            "invoice_line_tax_ids": [(6, 0, tax.ids)],
                        },
                    )
                    for tax in taxes
                ],
            }
        )

    def _get_references(self, invoice):
        """Return the RiferimentoNormativo values of the e-invoice."""
        invoice.action_invoice_open()
        action = self.run_wizard(invoice.id)
        attachment = self.env[action["res_model"]].browse(action["res_id"])
        xml = etree.fromstring(base64.decodebytes(attachment.datas))
        return [element.text for element in xml.findall(".//RiferimentoNormativo")]

    def test_post_init_hook(self):
        """The installation updates the existing taxes, archived ones too."""
        tax = self._create_tax()
        tax.active = False
        custom_tax = self._create_tax(law_reference="Custom reference")
        no_kind_tax = self._create_tax(kind=False)
        post_init_hook(self.env.cr, None)
        self.assertEqual(tax.law_reference, NEW_N1_REFERENCE)
        self.assertEqual(tax.law_reference_until_2026, OLD_N1_REFERENCE)
        # A wording the module does not know and a tax without an exoneration
        # kind are kept: the module cannot choose an article for them.
        self.assertEqual(custom_tax.law_reference, "Custom reference")
        self.assertFalse(custom_tax.law_reference_until_2026)
        self.assertEqual(no_kind_tax.law_reference, OLD_N1_REFERENCE)
        self.assertFalse(no_kind_tax.law_reference_until_2026)
        # A second run keeps the reference already moved, so it is idempotent.
        post_init_hook(self.env.cr, None)
        self.assertEqual(tax.law_reference, NEW_N1_REFERENCE)
        self.assertEqual(tax.law_reference_until_2026, OLD_N1_REFERENCE)

    def test_reference_before_2027(self):
        """A document dated 2026 cites the reference used before 2027."""
        invoice = self._create_invoice(date(2026, 12, 31), self.tax_n1)
        self.assertEqual(self._get_references(invoice), [OLD_N1_REFERENCE])

    def test_reference_from_2027(self):
        """An invoice dated 2027 cites the Testo Unico IVA."""
        invoice = self._create_invoice(date(2027, 1, 1), self.tax_n1)
        self.assertEqual(self._get_references(invoice), [NEW_N1_REFERENCE])

    def test_credit_note_follows_corrected_invoice(self):
        """A 2027 credit note for a 2026 invoice keeps the old wording."""
        invoice = self._create_invoice(date(2026, 12, 31), self.tax_n1)
        invoice.action_invoice_open()
        credit_note = invoice.refund(
            date_invoice=date(2027, 2, 1), date=date(2027, 2, 1)
        )
        self.assertEqual(self._get_references(credit_note), [OLD_N1_REFERENCE])

    def test_reference_of_unmapped_code(self):
        """The codes without a single article keep their reference."""
        for tax, reference in (
            (self.tax_n21, OLD_N21_REFERENCE),
            (self.tax_n22, OLD_N22_REFERENCE),
            (self.tax_n7, OLD_N7_REFERENCE),
        ):
            self.assertEqual(tax.law_reference, reference)
            self.assertFalse(tax.law_reference_until_2026)
            invoice = self._create_invoice(date(2027, 1, 15), tax)
            self.assertEqual(self._get_references(invoice), [reference])

    def test_non_italian_company_cites_tax_reference(self):
        """The reference of a foreign company is left as the e-invoice writes it."""
        self.company.partner_id.country_id = self.env.ref("base.us")
        invoice = self._create_invoice(date(2026, 12, 31), self.tax_n1)
        self.assertEqual(self._get_references(invoice), [NEW_N1_REFERENCE])

    def test_italian_establishment_of_a_foreign_company(self):
        """A foreign company with an Italian establishment follows the law."""
        self.company.partner_id.country_id = self.env.ref("base.us")
        for field, partner in (
            ("fatturapa_tax_representative", self.intermediario),
            ("fatturapa_stabile_organizzazione", self.stabile_organizzazione),
        ):
            self.company.write(
                {
                    "fatturapa_tax_representative": False,
                    "fatturapa_stabile_organizzazione": False,
                    field: partner.id,
                }
            )
            invoice = self._create_invoice(date(2026, 12, 31), self.tax_n1)
            self.assertEqual(self._get_references(invoice), [OLD_N1_REFERENCE])
