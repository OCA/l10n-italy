# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from datetime import date

from lxml import etree

from odoo import Command
from odoo.tests import tagged

from odoo.addons.l10n_it_edi.tests.common import TestItEdi
from odoo.addons.l10n_it_edi_tu_iva.hooks import post_init_hook

OLD_N1_REFERENCE = "Art. 15 DPR 633/1972"
NEW_N1_REFERENCE = "Art. 29, c. 1, D.Lgs. 10/2026"
OLD_N21_REFERENCE = "Art. 7ter, DPR 633/1972"
OLD_N7_REFERENCE = "Fuori dall'Unione Europea"


@tagged("post_install_l10n", "post_install", "-at_install")
class TestTuIvaReference(TestItEdi):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        chart = cls.env["account.chart.template"].with_company(cls.company)
        # 00v is N1, 00eus N2.1, 00ex N2.2, 00ex7 N7, 0rc_n65 N6.5.
        cls.tax_n1 = chart.ref("00v")
        cls.tax_n21 = chart.ref("00eus")
        cls.tax_n22 = chart.ref("00ex")
        cls.tax_n7 = chart.ref("00ex7")
        cls.tax_n65 = chart.ref("0rc_n65")

    def _create_invoice(self, invoice_date, taxes, **values):
        """Invoice with one line per tax, as the SdI requires."""
        taxes = taxes if isinstance(taxes, list | tuple) else [taxes]
        move = (
            self.env["account.move"]
            .with_company(self.company)
            .create(
                {
                    "move_type": "out_invoice",
                    "invoice_date": invoice_date,
                    "invoice_date_due": invoice_date,
                    "partner_id": self.italian_partner_a.id,
                    "invoice_line_ids": [
                        Command.create(
                            {
                                "name": "line",
                                "quantity": 1.0,
                                "price_unit": 100.0,
                                "tax_ids": [Command.set(tax.ids)],
                            }
                        )
                        for tax in taxes
                    ],
                    **values,
                }
            )
        )
        move.action_post()
        return move

    def _create_custom_tax(self, **values):
        """Tax created by the user, with a wording of its own."""
        return (
            self.env["account.tax"]
            .with_company(self.company)
            .create(
                {
                    "name": "VAT 0% custom",
                    "amount": 0.0,
                    "amount_type": "percent",
                    "type_tax_use": "sale",
                    "l10n_it_exempt_reason": "N2.2",
                    "l10n_it_law_reference": "Custom reference",
                    **values,
                }
            )
        )

    def _get_summaries(self, move):
        """Return the DatiRiepilogo nodes of the generated e-invoice."""
        tree = self._remove_all_namespaces(
            etree.fromstring(move._l10n_it_edi_render_xml())
        )
        return tree.findall(".//DatiRiepilogo")

    def _get_references(self, move):
        """Return the RiferimentoNormativo values of the generated e-invoice."""
        tree = self._remove_all_namespaces(
            etree.fromstring(move._l10n_it_edi_render_xml())
        )
        return [node.text for node in tree.iter("RiferimentoNormativo")]

    def test_chart_load_updates_the_law_reference(self):
        """The references of the Italian chart move to the Testo Unico IVA."""
        self.assertEqual(self.tax_n1.l10n_it_law_reference, NEW_N1_REFERENCE)
        self.assertEqual(self.tax_n1.l10n_it_law_reference_until_2026, OLD_N1_REFERENCE)
        self.assertEqual(self.tax_n21.l10n_it_law_reference, OLD_N21_REFERENCE)
        self.assertFalse(self.tax_n21.l10n_it_law_reference_until_2026)
        self.assertEqual(self.tax_n22.l10n_it_law_reference, OLD_N7_REFERENCE)
        self.assertFalse(self.tax_n22.l10n_it_law_reference_until_2026)
        self.assertEqual(self.tax_n7.l10n_it_law_reference, OLD_N7_REFERENCE)
        self.assertFalse(self.tax_n7.l10n_it_law_reference_until_2026)

    def test_reference_before_2027(self):
        """A document dated 2026 cites the reference used before 2027."""
        invoice = self._create_invoice("2026-12-31", self.tax_n1)
        self.assertEqual(self._get_references(invoice), [OLD_N1_REFERENCE])

    def test_reference_from_2027(self):
        """An invoice dated 01/01/2027 cites the Testo Unico IVA."""
        invoice = self._create_invoice("2027-01-01", self.tax_n1)
        self.assertEqual(self._get_references(invoice), [NEW_N1_REFERENCE])

    def test_credit_note_follows_its_own_date(self):
        """A 2027 credit note for a 2026 invoice cites the Testo Unico IVA."""
        invoice = self._create_invoice("2026-12-31", self.tax_n1)
        credit_note = self._create_invoice(
            "2027-02-01",
            self.tax_n1,
            move_type="out_refund",
            reversed_entry_id=invoice.id,
        )
        self.assertEqual(self._get_references(credit_note), [NEW_N1_REFERENCE])
        credit_note = self._create_invoice(
            "2026-12-31",
            self.tax_n1,
            move_type="out_refund",
            reversed_entry_id=invoice.id,
        )
        self.assertEqual(self._get_references(credit_note), [OLD_N1_REFERENCE])

    def test_self_invoice_follows_its_date(self):
        """A self-invoice cites the decree of its accounting date."""
        tax = (
            self.env["account.tax"]
            .with_company(self.company)
            .create(
                {
                    "name": "VAT 0% N1 external reverse charge",
                    "amount": 0.0,
                    "amount_type": "percent",
                    "type_tax_use": "purchase",
                    "l10n_it_exempt_reason": "N1",
                    "l10n_it_law_reference": OLD_N1_REFERENCE,
                    "invoice_repartition_line_ids": self.repartition_lines(
                        self.RepartitionLine(100, "base", ("+03", "+vj3")),
                        self.RepartitionLine(100, "tax", False),
                        self.RepartitionLine(-100, "tax", False),
                    ),
                    "refund_repartition_line_ids": self.repartition_lines(
                        self.RepartitionLine(100, "base", ("-03", "-vj3")),
                        self.RepartitionLine(100, "tax", False),
                        self.RepartitionLine(-100, "tax", False),
                    ),
                }
            )
        )
        self.env["account.tax"]._l10n_it_tu_iva_update_law_references()
        supplier = self.env["res.partner"].create(
            {
                "name": "French supplier",
                "vat": "FR15437982937",
                "country_id": self.env.ref("base.fr").id,
                "is_company": True,
            }
        )
        bill = (
            self.env["account.move"]
            .with_company(self.company)
            .create(
                {
                    "move_type": "in_invoice",
                    "invoice_date": "2026-12-31",
                    "invoice_date_due": "2027-01-01",
                    "date": "2027-01-01",
                    "partner_id": supplier.id,
                    "invoice_line_ids": [
                        Command.create(
                            {
                                "name": "line",
                                "product_id": self.product_a.id,
                                "quantity": 1.0,
                                "price_unit": 100.0,
                                "tax_ids": [Command.set(tax.ids)],
                            }
                        )
                    ],
                }
            )
        )
        bill.action_post()
        self.assertTrue(bill.l10n_it_edi_is_self_invoice)
        # The e-invoice of a self-invoice is dated with the accounting date.
        self.assertEqual(self._get_references(bill), [NEW_N1_REFERENCE])

    def test_fiscal_position_note(self):
        """The note of the fiscal position cites the decree of the date."""
        chart = self.env["account.chart.template"].with_company(self.company)
        fiscal_position = chart.ref("intra")
        invoice = self._create_invoice(
            "2026-12-31", self.tax_n1, fiscal_position_id=fiscal_position.id
        )
        self.assertIn("Article 17, Paragraph 2", invoice.l10n_it_tu_iva_note)
        invoice = self._create_invoice(
            "2027-01-15", self.tax_n1, fiscal_position_id=fiscal_position.id
        )
        self.assertIn("Article 64, Paragraph 2", invoice.l10n_it_tu_iva_note)
        self.assertNotIn("Article 17, Paragraph 2", invoice.l10n_it_tu_iva_note)
        split_payment = chart.ref("split_payment_fiscal_position")
        invoice = self._create_invoice(
            "2027-01-15", self.tax_n1, fiscal_position_id=split_payment.id
        )
        self.assertIn("art. 65 of the D.Lgs. 10/2026", invoice.l10n_it_tu_iva_note)
        self.assertNotIn("17-ter", invoice.l10n_it_tu_iva_note)
        construction = chart.ref("construction_fiscal_position")
        invoice = self._create_invoice(
            "2027-01-15", self.tax_n1, fiscal_position_id=construction.id
        )
        self.assertIn(
            "art. 64, comma 6, letter a, D.Lgs. 10/2026",
            invoice.l10n_it_tu_iva_note,
        )
        self.assertNotIn("17, comma 6, letter a", invoice.l10n_it_tu_iva_note)

    def test_reference_of_unmapped_code(self):
        """The codes without a single article keep their reference."""
        old_n65_reference = "art.17, comma 6, lett. b, D.P.R. 633/1972"
        old_n36_reference = "art. 38-quater D.P.R. 633/1972"
        unmapped_n36 = self._create_custom_tax(
            name="VAT 0% N3.6",
            l10n_it_exempt_reason="N3.6",
            l10n_it_law_reference=old_n36_reference,
        )
        for tax, reference in (
            (self.tax_n21, OLD_N21_REFERENCE),
            (self.tax_n22, OLD_N7_REFERENCE),
            (self.tax_n7, OLD_N7_REFERENCE),
            (self.tax_n65, old_n65_reference),
            (unmapped_n36, old_n36_reference),
        ):
            self.assertEqual(tax.l10n_it_law_reference, reference)
            self.assertFalse(tax.l10n_it_law_reference_until_2026)
            invoice = self._create_invoice("2027-01-15", tax)
            self.assertEqual(self._get_references(invoice), [reference])

    def test_multi_article_codes_cite_all_articles(self):
        """Codes covering several articles cite all of them."""
        for code, reference in (
            ("N3.2", "Artt. 39, 40, 41 e 43, D.Lgs. 10/2026"),
            ("N3.4", "Artt. 48, 49 e 52, D.Lgs. 10/2026"),
            ("N3.5", "Art. 45, c. 1, lett. d) e c. 2, D.Lgs. 10/2026"),
            ("N4", "Artt. 37 e 38, D.Lgs. 10/2026"),
            ("N5", "Artt. 141 e 143-148, D.Lgs. 10/2026"),
            ("N6.9", "Art. 64, cc. 6-7, D.Lgs. 10/2026"),
        ):
            with self.subTest(code=code):
                tax = self._create_custom_tax(
                    name=f"VAT 0% {code}",
                    l10n_it_exempt_reason=code,
                    l10n_it_law_reference="Old reference",
                )
                self.env["account.tax"]._l10n_it_tu_iva_update_law_references()
                self.assertEqual(tax.l10n_it_law_reference, reference)
                self.assertEqual(tax.l10n_it_law_reference_until_2026, "Old reference")

    def test_user_reference_from_2027(self):
        """The reference of a tax created by the user is used as it is."""
        tax = self._create_custom_tax(
            l10n_it_law_reference="Art. 22, D.Lgs. 10/2026",
            l10n_it_law_reference_until_2026="Custom reference",
        )
        invoice = self._create_invoice("2027-01-15", tax)
        self.assertEqual(self._get_references(invoice), ["Art. 22, D.Lgs. 10/2026"])
        invoice = self._create_invoice("2026-12-31", tax)
        self.assertEqual(self._get_references(invoice), ["Custom reference"])

    def test_unmapped_code_reference_kept(self):
        """A tax with an unmapped code keeps its wording."""
        tax = self._create_custom_tax()
        invoice = self._create_invoice("2027-01-15", tax)
        self.assertEqual(self._get_references(invoice), ["Custom reference"])
        # Without a reference of its own for the previous years, the document
        # dated before 2027 cites the same wording, as the e-invoice does.
        invoice = self._create_invoice("2026-12-31", tax)
        self.assertEqual(self._get_references(invoice), ["Custom reference"])

    def test_update_law_references(self):
        """The update keeps the previous reference and is idempotent."""
        tax = self._create_custom_tax(
            l10n_it_exempt_reason="N1",
            l10n_it_law_reference=OLD_N1_REFERENCE,
        )
        self.env["account.tax"]._l10n_it_tu_iva_update_law_references()
        self.assertEqual(tax.l10n_it_law_reference, NEW_N1_REFERENCE)
        self.assertEqual(tax.l10n_it_law_reference_until_2026, OLD_N1_REFERENCE)
        self.env["account.tax"]._l10n_it_tu_iva_update_law_references()
        self.assertEqual(tax.l10n_it_law_reference, NEW_N1_REFERENCE)
        self.assertEqual(tax.l10n_it_law_reference_until_2026, OLD_N1_REFERENCE)

    def test_reference_from_the_exoneration_code(self):
        """The article comes from the code, whatever the current wording is."""
        for tax_type in ("sale", "purchase"):
            with self.subTest(tax_type=tax_type):
                tax = self._create_custom_tax(
                    name=f"VAT 0% {tax_type}",
                    type_tax_use=tax_type,
                    l10n_it_exempt_reason="N1",
                    l10n_it_law_reference="Esenzione art. 15",
                )
                self.env["account.tax"]._l10n_it_tu_iva_update_law_references()
                self.assertEqual(tax.l10n_it_law_reference, NEW_N1_REFERENCE)
                self.assertEqual(
                    tax.l10n_it_law_reference_until_2026, "Esenzione art. 15"
                )

    def test_decree_in_the_tax_name(self):
        """A citation kept in the name of the tax is recognized."""
        name = "Vendite 0% art. 15 DPR 633 del 1972"
        # The reference is required only on the 0% taxes, so a 5% tax can have it empty.
        tax = self._create_custom_tax(
            name=name,
            amount=5.0,
            l10n_it_exempt_reason="N1",
            l10n_it_law_reference=False,
        )
        self.env["account.tax"]._l10n_it_tu_iva_update_law_references()
        self.assertEqual(tax.l10n_it_law_reference, NEW_N1_REFERENCE)
        self.assertEqual(tax.l10n_it_law_reference_until_2026, name)
        # The wording of the document date is the one of the name up to 2026 and
        # the new one from 2027, for the modules that print the tax.
        self.assertEqual(tax._l10n_it_tu_iva_law_reference(date(2026, 12, 31)), name)
        self.assertEqual(
            tax._l10n_it_tu_iva_law_reference(date(2027, 1, 1)), NEW_N1_REFERENCE
        )
        # Idempotent: the tax still cites 633 in its name.
        self.env["account.tax"]._l10n_it_tu_iva_update_law_references()
        self.assertEqual(tax.l10n_it_law_reference, NEW_N1_REFERENCE)
        self.assertEqual(tax.l10n_it_law_reference_until_2026, name)
        for long_name in (
            "Vendite 0% DPR 26/10/1972 n. 633",
            "Vendite 0% D.L. 30 agosto 1993, n. 331",
            "Vendite 0% D.P.R. 633 del 1972",
            "Vendite 0% DPR n. 633 del 26 ottobre 1972",
            "Vendite 0% art. 41 D.L. 331",
            "Vendite 0% art. 15 DPR 633",
        ):
            with self.subTest(name=long_name):
                long_tax = self._create_custom_tax(
                    name=long_name,
                    amount=5.0,
                    l10n_it_exempt_reason="N1",
                    l10n_it_law_reference=False,
                )
                self.env["account.tax"]._l10n_it_tu_iva_update_law_references()
                self.assertEqual(long_tax.l10n_it_law_reference_until_2026, long_name)

    def test_tax_name_without_citation_keeps_empty_previous_reference(self):
        """A tax name that is not a citation is not copied as old reference."""
        tax = self._create_custom_tax(
            name="Vendite 5% N1",
            amount=5.0,
            l10n_it_exempt_reason="N1",
            l10n_it_law_reference=False,
        )
        self.env["account.tax"]._l10n_it_tu_iva_update_law_references()
        self.assertEqual(tax.l10n_it_law_reference, NEW_N1_REFERENCE)
        self.assertFalse(tax.l10n_it_law_reference_until_2026)
        self.assertTrue(tax.l10n_it_tu_iva_updated)
        self.assertFalse(tax._l10n_it_tu_iva_law_reference(date(2026, 12, 31)))
        self.assertEqual(
            tax._l10n_it_tu_iva_law_reference(date(2027, 1, 1)), NEW_N1_REFERENCE
        )
        invoice = self._create_invoice("2026-12-31", tax)
        self.assertEqual(self._get_references(invoice), [])
        invoice = self._create_invoice("2027-01-15", tax)
        self.assertEqual(self._get_references(invoice), [NEW_N1_REFERENCE])
        # Duplicating the tax keeps the empty previous reference.
        copied = tax.copy()
        self.assertFalse(copied._l10n_it_tu_iva_law_reference(date(2026, 12, 31)))
        other = self._create_custom_tax(
            name="Vendite 5% D.L. n. 41/2021",
            amount=5.0,
            l10n_it_exempt_reason="N1",
            l10n_it_law_reference=False,
        )
        self.env["account.tax"]._l10n_it_tu_iva_update_law_references()
        self.assertFalse(other.l10n_it_law_reference_until_2026)

    def test_updated_reference_is_not_rewritten(self):
        """A reference already citing the Testo Unico IVA is kept."""
        for reference in (
            "Art. 8, c. 1, lett. a), D.Lgs. 10/2026",
            # "41" is searched too: the wording cites the Testo Unico IVA already.
            "Art. 41, c. 1, D.Lgs. 10/2026",
            # The repealed decree cited next to it does not move it again.
            "Art. 29, c. 1, D.Lgs. 10/2026 (ex art. 15 DPR 633/1972)",
            # The official long form and the name of the decree are recognized.
            "Art. 29, c. 1, lett. a), D.Lgs. 19 gennaio 2026, n. 10",
            "Art. 29, c. 1, lett. a), D.Lgs. n. 10 del 19 gennaio 2026",
            "Art. 29, c. 1, D.Lgs. 19.01.2026, n. 10",
            "Art. 29, c. 1, D.Lgs.19 gennaio 2026, n. 10",
            "Art. 29, c. 1, D.Lvo 19 gennaio 2026, n. 10",
            "Art. 29, c. 1, del Testo Unico IVA",
            "Art. 29, c. 1, del Testo Unico I.V.A.",
            "Art. 29, c. 1, Testo Unico dell'IVA",
            "Art. 29, c. 1, Testo Unico dell'imposta sul valore aggiunto",
            "Art. 29, c. 1, T.U. IVA 10/2026",
        ):
            tax = self._create_custom_tax(
                name=f"Vendite 0% art. 15 DPR 633/1972 {reference}",
                l10n_it_exempt_reason="N1",
                l10n_it_law_reference=reference,
            )
            self.env["account.tax"]._l10n_it_tu_iva_update_law_references()
            self.assertEqual(tax.l10n_it_law_reference, reference)
            self.assertFalse(tax.l10n_it_law_reference_until_2026)

    def test_non_tu_iva_wording_is_updated(self):
        """Wording that does not cite the Testo Unico IVA is not mistaken for it."""
        for reference_text in (
            "Dich. intento del 05/10/2026",
            "Dich. intento n. 10 del 15/01/2026",
            "Art. 8 DPR 633/72, dich. intento n. 10/2026",
            "Testo Unico Doganale art. 1",
            "Testo Unico Doganale, fuori campo IVA",
        ):
            with self.subTest(reference_text=reference_text):
                tax = self._create_custom_tax(
                    name=f"Custom {reference_text}",
                    l10n_it_exempt_reason="N1",
                    l10n_it_law_reference=reference_text,
                )
                self.env["account.tax"]._l10n_it_tu_iva_update_law_references()
                self.assertEqual(tax.l10n_it_law_reference, NEW_N1_REFERENCE)
                self.assertEqual(tax.l10n_it_law_reference_until_2026, reference_text)

    def test_chart_update_does_not_overwrite_user_reference(self):
        """A chart reload does not touch a tax the module already updated."""
        tax_model = self.env["account.tax"]
        tax = self._create_custom_tax(
            l10n_it_exempt_reason="N1",
            l10n_it_law_reference=OLD_N1_REFERENCE,
        )
        tax_model._l10n_it_tu_iva_update_chart_taxes(self.company)
        self.assertEqual(tax.l10n_it_law_reference, NEW_N1_REFERENCE)
        self.assertTrue(tax.l10n_it_tu_iva_updated)
        tax.write({"l10n_it_law_reference": "User refined reference"})
        tax_model._l10n_it_tu_iva_update_chart_taxes(self.company)
        self.assertEqual(tax.l10n_it_law_reference, "User refined reference")

    def test_tax_of_another_country(self):
        """A tax of a company outside Italy is not updated."""
        company = self.env["res.company"].create(
            {
                "name": "Company outside Italy",
                "country_id": self.env.ref("base.us").id,
                "currency_id": self.env.ref("base.USD").id,
            }
        )
        tax_group = self.env["account.tax.group"].create(
            {"name": "Tax group outside Italy", "company_id": company.id}
        )
        tax_model = self.env["account.tax"].with_company(company)
        tax = tax_model.create(
            {
                "name": "VAT 0% not Italian",
                "amount": 0.0,
                "amount_type": "percent",
                "type_tax_use": "sale",
                "tax_group_id": tax_group.id,
                "l10n_it_exempt_reason": "N1",
                "l10n_it_law_reference": OLD_N1_REFERENCE,
            }
        )
        tax_model._l10n_it_tu_iva_update_law_references()
        self.assertEqual(tax.l10n_it_law_reference, OLD_N1_REFERENCE)
        self.assertFalse(tax.l10n_it_law_reference_until_2026)

    def test_previous_wording_already_stored(self):
        """A wording already stored is kept, and the reference is updated."""
        previous_reference = "Art. 15 DPR 633/1972, esenzione"
        tax = self._create_custom_tax(
            l10n_it_exempt_reason="N1",
            l10n_it_law_reference=OLD_N1_REFERENCE,
            l10n_it_law_reference_until_2026=previous_reference,
        )
        self.env["account.tax"]._l10n_it_tu_iva_update_law_references()
        self.assertEqual(tax.l10n_it_law_reference, NEW_N1_REFERENCE)
        self.assertEqual(tax.l10n_it_law_reference_until_2026, previous_reference)

    def test_post_init_hook(self):
        """The installation updates the taxes already in the database."""
        tax = self._create_custom_tax(
            l10n_it_exempt_reason="N1",
            l10n_it_law_reference=OLD_N1_REFERENCE,
        )
        post_init_hook(self.env)
        self.assertEqual(tax.l10n_it_law_reference, NEW_N1_REFERENCE)
        self.assertEqual(tax.l10n_it_law_reference_until_2026, OLD_N1_REFERENCE)

    def test_archived_tax_is_updated(self):
        """An archived tax is updated too: it can be restored from 2027."""
        tax = self._create_custom_tax(
            l10n_it_exempt_reason="N1",
            l10n_it_law_reference=OLD_N1_REFERENCE,
        )
        tax.active = False
        self.env["account.tax"]._l10n_it_tu_iva_update_law_references()
        self.assertEqual(tax.l10n_it_law_reference, NEW_N1_REFERENCE)
        self.assertEqual(tax.l10n_it_law_reference_until_2026, OLD_N1_REFERENCE)

    def test_user_references_are_not_merged(self):
        """Taxes with the same Natura and different references stay apart."""
        tax_a = self._create_custom_tax(l10n_it_law_reference="Art. 22, D.Lgs. 10/2026")
        tax_b = self._create_custom_tax(
            name="VAT 0% custom 2",
            l10n_it_law_reference="Art. 5, c. 3, D.Lgs. 10/2026",
        )
        invoice = self._create_invoice("2027-01-15", [tax_a, tax_b])
        self.assertCountEqual(
            self._get_references(invoice),
            ["Art. 22, D.Lgs. 10/2026", "Art. 5, c. 3, D.Lgs. 10/2026"],
        )

    def test_same_user_reference_is_merged(self):
        """Taxes citing the same reference share one e-invoice summary."""
        tax_a = self._create_custom_tax(
            l10n_it_law_reference="Art. 22, D.Lgs. 10/2026",
            l10n_it_law_reference_until_2026="Custom A",
        )
        tax_b = self._create_custom_tax(
            name="VAT 0% custom 2",
            l10n_it_law_reference="Art. 22, D.Lgs. 10/2026",
            l10n_it_law_reference_until_2026="Custom B",
        )
        # Before 2027 each tax keeps its own reference, so two summaries.
        invoice = self._create_invoice("2026-12-31", [tax_a, tax_b])
        self.assertEqual(len(self._get_summaries(invoice)), 2)
        # From 2027 the two taxes cite the same reference: one summary.
        invoice = self._create_invoice("2027-01-15", [tax_a, tax_b])
        summaries = self._get_summaries(invoice)
        self.assertEqual(len(summaries), 1)
        self.assertEqual(summaries[0].findtext("ImponibileImporto"), "200.00")
        self.assertEqual(
            summaries[0].findtext("RiferimentoNormativo"),
            "Art. 22, D.Lgs. 10/2026",
        )
