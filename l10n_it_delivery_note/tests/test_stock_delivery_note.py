# Copyright 2021 Alex Comba - Agile Business Group
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from datetime import date, datetime

from freezegun import freeze_time

from odoo.exceptions import UserError
from odoo.fields import Command
from odoo.tests import Form, new_test_user

from odoo.addons.l10n_it_delivery_note.mixins.delivery_mixin import (
    _domain_delivery_carrier_partner,
)

from .delivery_note_common import StockDeliveryNoteCommon


class StockDeliveryNote(StockDeliveryNoteCommon):
    # ⇒ "Ordine singolo: consegna parziale"
    def test_partial_delivering_single_so(self):
        #
        #     SO ┐         ┌ DdT
        #        ├ Picking ┘
        #        │
        #        └ Picking ┐
        #                  └ DdT
        #

        user = new_test_user(
            self.env,
            login="test",
            groups="stock.group_stock_manager",
        )
        self.env.user = user
        StockPicking = self.env["stock.picking"]

        sales_order = self.create_sales_order(
            [
                self.large_desk_line,  # 1
                self.desk_combination_line,  # 1
            ],
        )
        self.assertEqual(len(sales_order.order_line), 2)
        sales_order.action_confirm()
        self.assertEqual(len(sales_order.picking_ids), 1)
        picking = sales_order.picking_ids
        self.assertEqual(len(picking.move_ids), 2)

        # deliver only the first product
        picking.move_ids.quantity = False
        picking.move_ids[0].quantity = 1

        wizard = Form.from_action(self.env, picking.button_validate()).save()
        self.assertEqual(wizard._name, "stock.backorder.confirmation")
        wizard.process()

        dn = Form.from_action(self.env, picking.action_delivery_note_create()).save()
        dn.confirm()
        self.assertTrue(picking.delivery_note_id)
        picking_backorder = StockPicking.search([("backorder_id", "=", picking.id)])
        self.assertEqual(len(picking_backorder.move_ids), 1)
        picking_backorder.move_ids.quantity = False
        picking_backorder.move_ids[0].quantity = 1
        picking_backorder.button_validate()
        dn = Form.from_action(
            self.env, picking_backorder.action_delivery_note_create()
        ).save()
        dn.confirm()
        self.assertTrue(picking_backorder.delivery_note_id)

    # ⇒ "Consegna senza ordine"
    def test_delivery_without_so(self):
        #
        #     Picking ┐
        #             └ DdT
        #
        user = new_test_user(
            self.env,
            login="test",
            groups="stock.group_stock_manager",
        )
        self.env.user = user

        picking = self.create_picking()

        self.assertEqual(len(picking.move_ids), 1)

        # deliver product
        picking.move_ids.quantity = False
        picking.move_ids.quantity = 1
        picking.button_validate()

        dn = Form.from_action(self.env, picking.action_delivery_note_create()).save()
        dn.confirm()
        self.assertTrue(picking.delivery_note_id)
        picking.delivery_note_id.action_confirm()
        self.assertEqual(picking.delivery_note_id.state, "confirm")
        self.assertEqual(picking.delivery_note_id.invoice_status, "no")
        self.assertEqual(picking.delivery_note_id.packages, 1)

        test_company = self.env["res.company"].create({"name": "Test Company"})
        with self.assertRaises(UserError) as exc:
            picking.delivery_note_id.write({"company_id": test_company.id})
        exc_message = exc.exception.args[0]
        self.assertIn("type_id", exc_message)
        self.assertIn("picking_ids", exc_message)
        self.assertIn("belongs to another company", exc_message)

    def test_delivery_action_confirm(self):
        user = new_test_user(
            self.env,
            login="test",
            groups="stock.group_stock_manager",
        )
        self.env.user = user

        picking = self.create_picking(
            carrier_id=self.env.ref("delivery.delivery_carrier").id
        )

        picking.move_ids.quantity = False
        picking.move_ids.quantity = 1
        picking.button_validate()

        dn = Form.from_action(self.env, picking.action_delivery_note_create()).save()
        dn.confirm()

        delivery_note_id = picking.delivery_note_id
        carrier_partner_id = self.env["res.partner"].name_create(
            "Test carrier partner"
        )[0]
        carrier_domain = _domain_delivery_carrier_partner(
            self.env["stock.delivery.note"]
        )
        self.assertNotIn(
            carrier_partner_id, self.env["res.partner"].search(carrier_domain).ids
        )
        delivery_note_id.delivery_method_id.partner_id = carrier_partner_id
        carrier_domain = _domain_delivery_carrier_partner(
            self.env["stock.delivery.note"]
        )
        self.assertIn(
            carrier_partner_id, self.env["res.partner"].search(carrier_domain).ids
        )
        product_product_delivery_normal = self.env["product.product"].create(
            {
                "name": "Normal Delivery Charges",
                "default_code": "Delivery_008",
                "type": "service",
                "categ_id": self.env.ref("delivery.product_category_deliveries").id,
                "sale_ok": False,
                "purchase_ok": False,
                "invoice_policy": "order",
                "list_price": 10.0,
            }
        )
        normal_delivery_carrier = self.env["delivery.carrier"].create(
            {
                "name": "Normal Delivery Charges",
                "fixed_price": 10.0,
                "sequence": 3,
                "delivery_type": "fixed",
                "product_id": product_product_delivery_normal.id,
            }
        )
        new_picking = self.create_picking(carrier_id=normal_delivery_carrier.id)
        picking.move_ids.quantity = False
        picking.move_ids.quantity = 1
        new_picking.button_validate()

        delivery_note_id.write({"picking_ids": [(4, new_picking.id)]})

        self.assertEqual(delivery_note_id.carrier_id.id, carrier_partner_id)
        warning_context = delivery_note_id.action_confirm().get("context")
        self.assertTrue(warning_context)
        self.assertIn(
            "contains pickings related to different delivery methods",
            warning_context.get("default_warning_message"),
        )

        picking.carrier_id = self.env.ref("delivery.free_delivery_carrier").id
        new_picking.carrier_id = self.env.ref("delivery.free_delivery_carrier").id
        delivery_note_id.carrier_id = self.env.ref(
            "l10n_it_delivery_note.partner_carrier_2"
        ).id

        warning_context = delivery_note_id.action_confirm().get("context")
        self.assertTrue(warning_context)
        self.assertIn(
            "The carrier set in Delivery Note is "
            "different from the carrier set in picking(s)",
            warning_context.get("default_warning_message"),
        )

        delivery_note_id.delivery_method_id = self.env.ref(
            "delivery.free_delivery_carrier"
        ).id
        picking.carrier_id = self.env.ref("delivery.delivery_carrier").id
        new_picking.carrier_id = self.env.ref("delivery.free_delivery_carrier").id
        warning_context = delivery_note_id.action_confirm().get("context")
        self.assertTrue(warning_context)
        self.assertIn(
            "contains pickings related to different "
            "delivery methods from the same transporter",
            warning_context.get("default_warning_message"),
        )

        new_picking.carrier_id = self.env.ref("delivery.delivery_carrier").id
        delivery_note_id.delivery_method_id = self.env.ref(
            "delivery.free_delivery_carrier"
        ).id
        delivery_note_id.carrier_id = self.env.ref(
            "l10n_it_delivery_note.partner_carrier_1"
        ).id
        warning_context = delivery_note_id.action_confirm().get("context")
        self.assertTrue(warning_context)
        self.assertIn(
            "The shipping method set in Delivery Note is "
            "different from the shipping method set in picking(s)",
            warning_context.get("default_warning_message"),
        )

    def test_delivery_action_confirm_without_ref(self):
        user = new_test_user(
            self.env,
            login="test",
            groups="stock.group_stock_manager,"
            "l10n_it_delivery_note.group_required_partner_ref",
        )
        self.env.user = user

        picking = self.create_picking(
            picking_type_id=self.env.ref("stock.picking_type_in").id,
            carrier_id=self.env.ref("delivery.delivery_carrier").id,
        )
        picking.move_ids.quantity = False
        picking.move_ids.quantity = 1
        picking.button_validate()

        dn = Form.from_action(self.env, picking.action_delivery_note_create()).save()
        dn.confirm()

        delivery_note_id = picking.delivery_note_id

        with self.assertRaises(UserError) as exc:
            delivery_note_id.action_confirm()
        exc_message = exc.exception.args[0]
        self.assertIn("The field 'Partner reference' is mandatory", exc_message)

        delivery_note_id.partner_ref = "Reference #1234"
        delivery_note_id.action_confirm()

    def test_ddt_line_amount(self):
        user = new_test_user(
            self.env,
            login="test",
            groups="stock.group_stock_manager",
        )

        self.env.user = user

        sales_order = self.create_sales_order(
            [
                self.large_desk_line,  # 1
                self.desk_combination_line,  # 1
            ],
        )

        tax_id = self.env["account.tax"].search(
            [("type_tax_use", "=", "sale")], limit=1
        )

        for line in sales_order.order_line:
            line.tax_id = [Command.set(tax_id.ids)]

        sales_order.action_confirm()
        picking = sales_order.picking_ids

        # deliver all the products
        for move_line in picking.move_ids:
            move_line.quantity = 1

        picking.button_validate()
        dn_form = Form(
            self.env["stock.delivery.note.create.wizard"].with_context(
                **{"active_id": picking.id, "active_ids": picking.ids}
            )
        )
        dn = dn_form.save()
        dn.confirm()

        delivery_note_id = picking.delivery_note_id
        for note_line in delivery_note_id.line_ids:
            self.assertEqual(
                note_line.price_unit * note_line.product_qty, note_line.untaxed_amount
            )
            self.assertNotEqual(note_line.untaxed_amount, note_line.amount)

    def test_split_transfer_with_delivery_note(self):
        #
        #     Picking ┐
        #             ├ DdT
        #     Picking ┘ (backorder, no DdT)
        #
        # `action_split_transfer` calls `_create_backorder(backorder_moves=...)`:
        # the override must accept the keyword argument.
        user = new_test_user(
            self.env,
            login="test",
            groups="stock.group_stock_manager",
        )
        self.env.user = user
        StockPicking = self.env["stock.picking"]

        picking = self.create_picking()
        picking.move_ids.product_uom_qty = 2
        picking.action_confirm()

        delivery_note = self.create_delivery_note()
        picking.delivery_note_id = delivery_note
        self.assertEqual(delivery_note.line_ids.move_id, picking.move_ids)

        # process only a part of the demand and split the rest in a backorder
        picking.move_ids.quantity = 1
        picking.action_split_transfer()

        picking_backorder = StockPicking.search([("backorder_id", "=", picking.id)])
        self.assertEqual(len(picking_backorder), 1)
        self.assertFalse(picking_backorder.delivery_note_id)

        # the delivery note still details the moves left on the original picking
        self.assertEqual(delivery_note.line_ids.move_id, picking.move_ids)
        self.assertNotIn(
            picking_backorder.move_ids, delivery_note.mapped("line_ids.move_id")
        )

    def test_dates_in_user_timezone(self):
        """Draft name and default dates follow the time zone of the user."""
        delivery_note = self.create_delivery_note()
        self.env.cr.execute(
            "UPDATE stock_delivery_note SET create_date = %s WHERE id = %s",
            (datetime(2026, 12, 1, 23, 30), delivery_note.id),
        )
        delivery_note.invalidate_recordset()
        self.assertTrue(
            delivery_note.with_context(tz="UTC").display_name.endswith(
                "01/12/2026 23:30:00"
            )
        )
        self.assertTrue(
            delivery_note.with_context(tz="Europe/Rome").display_name.endswith(
                "02/12/2026 00:30:00"
            )
        )

        wizard_model = self.env["stock.delivery.note.create.wizard"]
        with freeze_time("2026-12-01 23:30:00"):
            self.assertEqual(
                wizard_model.with_context(tz="UTC")._default_date(),
                date(2026, 12, 1),
            )
            self.assertEqual(
                wizard_model.with_context(tz="Europe/Rome")._default_date(),
                date(2026, 12, 2),
            )

    def test_confirm_date_in_user_timezone(self):
        """Confirming a note without date uses the date in the user time zone."""
        note_utc = self.create_delivery_note()
        note_rome = self.create_delivery_note()
        with freeze_time("2026-12-01 23:30:00"):
            note_utc.with_context(tz="UTC")._action_confirm()
            note_rome.with_context(tz="Europe/Rome")._action_confirm()
        self.assertEqual(note_utc.date, date(2026, 12, 1))
        self.assertEqual(note_rome.date, date(2026, 12, 2))

    def test_confirm_date_falls_back_to_user_tz(self):
        """Without a tz in the context, the time zone of the user is used."""
        user = new_test_user(
            self.env,
            login="tz_user",
            groups="stock.group_stock_manager",
            tz="Europe/Rome",
        )
        note = self.create_delivery_note()
        with freeze_time("2026-12-01 23:30:00"):
            note.with_user(user).sudo().with_context(tz=None)._action_confirm()
        self.assertEqual(note.date, date(2026, 12, 2))

    def test_confirm_keeps_existing_date(self):
        """A date already set on the note is not overwritten on confirm."""
        note = self.create_delivery_note(date=date(2026, 11, 15))
        with freeze_time("2026-12-01 23:30:00"):
            note.with_context(tz="Europe/Rome")._action_confirm()
        self.assertEqual(note.date, date(2026, 11, 15))

    def test_display_name_confirmed_note_ignores_timezone(self):
        """Once the note has a name, the display name does not depend on tz."""
        note = self.create_delivery_note()
        note._action_confirm()
        self.assertTrue(note.name)
        self.assertEqual(
            note.with_context(tz="UTC").display_name,
            note.with_context(tz="Europe/Rome").display_name,
        )
        self.assertEqual(note.with_context(tz="Europe/Rome").display_name, note.name)
