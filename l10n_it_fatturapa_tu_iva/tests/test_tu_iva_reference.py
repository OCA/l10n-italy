# Copyright 2026 Odoo Community Association (OCA)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from datetime import date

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
        self.company = self.env.company
        self.company.country_id = self.env.ref("base.it")
        # The fiscal country is only computed when it is not set yet, and the
        # chart template of the test company already set it.
        self.company.account_fiscal_country_id = self.env.ref("base.it")
        self.tax_n1 = self._create_tax()
        self.tax_n21 = self._create_tax(kind="n2_1", law_reference=OLD_N21_REFERENCE)
        self.tax_n22 = self._create_tax(kind="n2_2", law_reference=OLD_N22_REFERENCE)
        self.tax_n7 = self._create_tax(kind="n7", law_reference=OLD_N7_REFERENCE)
        # The references of the taxes existing in the database are updated at
        # the installation of the module.
        self.env["account.tax"]._l10n_it_tu_iva_update_law_references(
            self.tax_n1 | self.tax_n21 | self.tax_n22 | self.tax_n7
        )

    def _create_tax(self, kind="n1", law_reference=OLD_N1_REFERENCE, **values):
        """Tax with a reference of the repealed VAT decrees, as in the DB."""
        repartition_lines = [
            (0, 0, {"repartition_type": "base", "factor_percent": 100}),
            (0, 0, {"repartition_type": "tax", "factor_percent": 100}),
        ]
        vals = {
            "name": "VAT 0% custom",
            "amount": 0.0,
            "amount_type": "percent",
            "type_tax_use": "sale",
            "law_reference": law_reference,
            "invoice_repartition_line_ids": repartition_lines,
            "refund_repartition_line_ids": repartition_lines,
        }
        if kind:
            vals["kind_id"] = self.env.ref("l10n_it_account_tax_kind.%s" % kind).id
        vals.update(values)
        return self.env["account.tax"].create(vals)

    def _create_invoice(self, invoice_date, taxes, **values):
        """Invoice with one line per tax."""
        taxes = taxes if isinstance(taxes, list | tuple) else [taxes]
        return self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "invoice_date": invoice_date,
                "date": invoice_date,
                "partner_id": self.partner_a.id,
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product_a.id,
                            "name": "line",
                            "quantity": 1.0,
                            "price_unit": 100.0,
                            "tax_ids": [(6, 0, tax.ids)],
                        },
                    )
                    for tax in taxes
                ],
                **values,
            }
        )

    def _get_references(self, invoice):
        """Return the RiferimentoNormativo values of the e-invoice."""
        taxes = self.env["wizard.export.fatturapa"].getAllTaxes(invoice)
        return [
            tax_data.get("RiferimentoNormativo", False) for tax_data in taxes.values()
        ]

    def _get_invoice_html(self, invoice):
        """Return the HTML of the printed invoice."""
        content = self.env["ir.actions.report"]._render_qweb_html(
            "account.account_invoices", invoice.ids
        )[0]
        if isinstance(content, bytes):
            content = content.decode()
        return content

    def test_post_init_hook(self):
        """The installation updates the existing taxes, archived ones too."""
        tax = self._create_tax()
        tax.active = False
        post_init_hook(self.env.cr, None)
        self.assertEqual(tax.law_reference, NEW_N1_REFERENCE)
        self.assertEqual(tax.law_reference_until_2026, OLD_N1_REFERENCE)
        # A second run keeps the reference already moved, so it is idempotent.
        post_init_hook(self.env.cr, None)
        self.assertEqual(tax.law_reference, NEW_N1_REFERENCE)
        self.assertEqual(tax.law_reference_until_2026, OLD_N1_REFERENCE)

    def test_tax_without_exoneration_is_not_updated(self):
        """The exoneration kind of a tax that does not declare it is ignored."""
        tax = self._create_tax(kind=False)
        self.env["account.tax"]._l10n_it_tu_iva_update_law_references(tax)
        self.assertEqual(tax.law_reference, OLD_N1_REFERENCE)
        self.assertFalse(tax.law_reference_until_2026)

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
        invoice.action_post()
        credit_note = invoice._reverse_moves(
            [{"invoice_date": date(2027, 2, 1), "date": date(2027, 2, 1)}],
            cancel=False,
        )
        self.assertEqual(credit_note.move_type, "out_refund")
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

    def test_user_reference_from_2027(self):
        """The reference of a tax created by the user is used as it is."""
        tax = self._create_tax(
            law_reference="Art. 22, D.Lgs. 10/2026",
            law_reference_until_2026="Custom reference",
        )
        invoice = self._create_invoice(date(2027, 1, 15), tax)
        self.assertEqual(self._get_references(invoice), ["Art. 22, D.Lgs. 10/2026"])
        invoice = self._create_invoice(date(2026, 12, 31), tax)
        self.assertEqual(self._get_references(invoice), ["Custom reference"])

    def test_user_reference_kept(self):
        """A wording the module does not know is never changed."""
        tax = self._create_tax(law_reference="Custom reference")
        invoice = self._create_invoice(date(2027, 1, 15), tax)
        self.assertEqual(self._get_references(invoice), ["Custom reference"])
        # Without a reference of its own for the previous years, the document
        # dated before 2027 cites the same wording, as the e-invoice does.
        invoice = self._create_invoice(date(2026, 12, 31), tax)
        self.assertEqual(self._get_references(invoice), ["Custom reference"])

    def test_non_italian_company_is_not_updated(self):
        """The reference of a foreign company is left as the e-invoice writes it."""
        self.company.country_id = self.env.ref("base.us")
        self.company.account_fiscal_country_id = self.env.ref("base.us")
        # The taxes of an invoice must belong to the fiscal country of the
        # company, so the tax is created after the fiscal country is changed.
        tax = self._create_tax()
        self.env["account.tax"]._l10n_it_tu_iva_update_law_references(tax)
        invoice = self._create_invoice(date(2026, 12, 31), tax)
        self.assertEqual(self._get_references(invoice), [NEW_N1_REFERENCE])

    def test_printed_fiscal_position_note(self):
        """The printed invoice cites the decree of the document date."""
        fiscal_position = self.env["account.fiscal.position"].create(
            {
                "name": "Intra",
                "note": "Fattura emessa ai sensi dell’art. 17, comma 2 del DPR "
                "26/10/1972 n. 633, l’applicazione dell’IVA è a carico del "
                "destinatario.",
            }
        )
        invoice = self._create_invoice(
            date(2026, 12, 31),
            self.tax_n1,
            fiscal_position_id=fiscal_position.id,
        )
        self.assertIn("art. 17, comma 2", invoice.l10n_it_tu_iva_note)
        invoice = self._create_invoice(
            date(2027, 1, 15),
            self.tax_n1,
            fiscal_position_id=fiscal_position.id,
        )
        html = self._get_invoice_html(invoice)
        self.assertIn("art. 64, comma 2, del D.Lgs. 10/2026", html)
        self.assertNotIn("art. 17, comma 2", html)
