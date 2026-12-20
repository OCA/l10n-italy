#  Copyright 2023 Simone Rubino - Aion Tech
#  Copyright 2025 Simone Rubino
#  License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).


from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestAccountMove(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner.default_transport_condition_id = cls.env.ref(
            "l10n_it_delivery_note.transport_condition_PF"
        )
        cls.partner.default_goods_appearance_id = cls.env.ref(
            "l10n_it_delivery_note.goods_appearance_CAR"
        )
        cls.partner.default_transport_reason_id = cls.env.ref(
            "l10n_it_delivery_note.transport_reason_VEN"
        )
        cls.partner.default_transport_method_id = cls.env.ref(
            "l10n_it_delivery_note.transport_method_MIT"
        )

    def test_propagate_partner_values(self):
        """Create an invoice for a partner,
        shipping values are propagated from the partner to the invoice."""
        # Act
        invoice = self.init_invoice(
            "out_invoice",
            partner=self.partner,
        )

        # Assert
        self.assertEqual(
            invoice.delivery_transport_condition_id,
            self.partner.default_transport_condition_id,
        )
        self.assertEqual(
            invoice.delivery_goods_appearance_id,
            self.partner.default_goods_appearance_id,
        )
        self.assertEqual(
            invoice.delivery_transport_reason_id,
            self.partner.default_transport_reason_id,
        )
        self.assertEqual(
            invoice.delivery_transport_method_id,
            self.partner.default_transport_method_id,
        )

    def test_vendor_bill_skips_partner_shipping_values(self):
        bill = self.init_invoice("in_invoice", partner=self.partner)
        self.assertFalse(bill.delivery_transport_condition_id)
        self.assertFalse(bill.delivery_goods_appearance_id)
        self.assertFalse(bill.delivery_transport_reason_id)
        self.assertFalse(bill.delivery_transport_method_id)
