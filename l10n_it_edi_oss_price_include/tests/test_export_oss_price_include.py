# Copyright 2026 Nextev Srl
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from unittest.mock import patch

from lxml import etree

from odoo import Command
from odoo.tests import tagged

from odoo.addons.l10n_it_edi.models.account_move import (
    AccountMove as ItEdiAccountMove,
)
from odoo.addons.l10n_it_edi.tests.common import TestItEdi


@tagged("post_install_l10n", "post_install", "-at_install")
class TestExportOssPriceInclude(TestItEdi):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.module = "l10n_it_edi_oss_price_include"
        cls.be_partner = cls.env["res.partner"].create(
            {
                "name": "Alessi",
                "vat": "BE0477472701",
                "country_id": cls.env.ref("base.be").id,
                "is_company": True,
            }
        )
        cls.oss_tax = cls._create_oss_tax(20.0, "tax_excluded")
        cls.oss_tax_included = cls._create_oss_tax(20.0, "tax_included")
        cls.oss_tax_19_included = cls._create_oss_tax(19.0, "tax_included")

    @classmethod
    def _create_oss_tax(cls, amount, price_include_override):
        oss_tag = cls.env.ref("l10n_eu_oss.tag_oss")
        return cls.env["account.tax"].create(
            {
                "name": f"OSS {amount}% {price_include_override}",
                "type_tax_use": "sale",
                "amount": amount,
                "price_include_override": price_include_override,
                "country_id": cls.company.account_fiscal_country_id.id,
                "company_id": cls.company.id,
                "invoice_repartition_line_ids": [
                    Command.create({"repartition_type": "base"}),
                    Command.create(
                        {
                            "repartition_type": "tax",
                            "tag_ids": [Command.set(oss_tag.ids)],
                        }
                    ),
                ],
                "refund_repartition_line_ids": [
                    Command.create({"repartition_type": "base"}),
                    Command.create(
                        {
                            "repartition_type": "tax",
                            "tag_ids": [Command.set(oss_tag.ids)],
                        }
                    ),
                ],
            }
        )

    def _create_posted_invoice(self, lines, move_type="out_invoice"):
        invoice = (
            self.env["account.move"]
            .with_company(self.company)
            .create(
                {
                    "move_type": move_type,
                    "invoice_date": "2022-03-24",
                    "invoice_date_due": "2022-03-24",
                    "partner_id": self.be_partner.id,
                    "invoice_line_ids": [
                        Command.create(
                            {
                                "name": f"Product {index}",
                                "price_unit": price_unit,
                                "quantity": line.get("quantity", 1.0),
                                "discount": line.get("discount", 0.0),
                                "tax_ids": [Command.set(tax.ids)],
                            }
                        )
                        for index, (price_unit, tax, line) in enumerate(lines)
                    ],
                }
            )
        )
        invoice.action_post()
        return invoice

    def _get_xml_amounts(self, invoice):
        """Return the line totals by Natura and the document total."""
        tree = etree.fromstring(invoice._l10n_it_edi_render_xml())
        totals = {}
        for line in tree.xpath("//DettaglioLinee"):
            natura = line.findtext("Natura")
            totals.setdefault(natura, 0.0)
            totals[natura] += float(line.findtext("PrezzoTotale"))
        summary = {
            node.findtext("Natura"): float(node.findtext("ImponibileImporto"))
            for node in tree.xpath("//DatiRiepilogo")
        }
        document_total = float(tree.findtext(".//ImportoTotaleDocumento"))
        return totals, summary, document_total

    def _assert_xml_matches_invoice(self, invoice):
        totals, summary, document_total = self._get_xml_amounts(invoice)
        self.assertAlmostEqual(totals["N7"], invoice.amount_untaxed, places=2)
        self.assertAlmostEqual(totals["N2.2"], invoice.amount_tax, places=2)
        self.assertAlmostEqual(summary["N7"], invoice.amount_untaxed, places=2)
        self.assertAlmostEqual(summary["N2.2"], invoice.amount_tax, places=2)
        self.assertAlmostEqual(document_total, invoice.amount_total, places=2)

    def test_oss_tax_included(self):
        """120 tax included at 20%: N7 line 100, N2.2 line 20, total 120."""
        invoice = self._create_posted_invoice([(120.0, self.oss_tax_included, {})])
        self.assertAlmostEqual(invoice.amount_total, 120.0)
        totals, summary, document_total = self._get_xml_amounts(invoice)
        self.assertAlmostEqual(totals["N7"], 100.0)
        self.assertAlmostEqual(totals["N2.2"], 20.0)
        self.assertAlmostEqual(document_total, 120.0)
        self._assert_xml_matches_invoice(invoice)

    def test_oss_tax_excluded_unchanged(self):
        """Taxes excluded from price keep the standard behaviour."""
        invoice = self._create_posted_invoice([(100.0, self.oss_tax, {})])
        totals, summary, document_total = self._get_xml_amounts(invoice)
        self.assertAlmostEqual(totals["N7"], 100.0)
        self.assertAlmostEqual(totals["N2.2"], 20.0)
        self.assertAlmostEqual(document_total, 120.0)

    def test_oss_tax_included_quantity_discount(self):
        """Amounts that need rounding still match the invoice."""
        invoice = self._create_posted_invoice(
            [
                (122.0, self.oss_tax_19_included, {"quantity": 3, "discount": 10}),
                (9.99, self.oss_tax_19_included, {"quantity": 7}),
                (35.0, self.oss_tax_included, {"quantity": 2}),
                (50.0, self.oss_tax, {}),
            ]
        )
        self._assert_xml_matches_invoice(invoice)

    def test_oss_tax_included_refund(self):
        invoice = self._create_posted_invoice(
            [(122.0, self.oss_tax_19_included, {})], move_type="out_refund"
        )
        self._assert_xml_matches_invoice(invoice)

    def test_oss_tax_included_fixed_upstream(self):
        """When Odoo removes the VAT from the price itself (as in
        https://github.com/odoo/odoo/pull/311430), the VAT is not removed
        twice."""
        original_method = ItEdiAccountMove._l10n_it_edi_get_oss_line_values

        def upstream_fixed_method(self, aml, base_line, vat_tax, n7_tax, n22_tax):
            base_line["price_unit"] = self.env[
                "account.tax"
            ]._adapt_price_unit_to_another_taxes(
                base_line["price_unit"],
                base_line["product_id"],
                base_line["tax_ids"],
                n7_tax,
                product_uom=base_line["product_uom_id"],
            )
            return original_method(self, aml, base_line, vat_tax, n7_tax, n22_tax)

        invoice = self._create_posted_invoice([(120.0, self.oss_tax_included, {})])
        with patch.object(
            ItEdiAccountMove,
            "_l10n_it_edi_get_oss_line_values",
            upstream_fixed_method,
        ):
            totals, summary, document_total = self._get_xml_amounts(invoice)
        self.assertAlmostEqual(totals["N7"], 100.0)
        self.assertAlmostEqual(totals["N2.2"], 20.0)
        self.assertAlmostEqual(document_total, 120.0)
