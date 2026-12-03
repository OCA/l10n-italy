# Copyright 2023 Simone Rubino - Aion Tech
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.fields import Command


class AccountMove(models.Model):
    _inherit = "account.move"

    l10n_it_account_stamp_is_stamp_duty_applied = fields.Boolean(
        string="Stamp Duty Applied",
        help="Stamp duty is applied to this invoice.",
        readonly=False,
        compute="_compute_l10n_it_account_stamp_is_stamp_duty_applied",
        store=True,
    )
    l10n_it_account_stamp_is_stamp_duty_invoice_line_present = fields.Boolean(
        string="Stamp line is present in invoice",
        compute="_compute_l10n_it_account_stamp_is_stamp_duty_invoice_line_present",
    )
    l10n_it_account_stamp_auto_compute_stamp_duty = fields.Boolean(
        related="company_id.l10n_it_account_stamp_stamp_duty_product_id.l10n_it_account_stamp_auto_compute",
    )
    l10n_it_account_stamp_manually_apply_stamp_duty = fields.Boolean(
        string="Apply stamp duty",
    )
    l10n_it_stamp_duty = fields.Float(
        compute="_compute_l10n_it_stamp_duty",
        store=True,
    )

    @api.depends(
        "l10n_it_account_stamp_is_stamp_duty_applied",
        "company_id.l10n_it_account_stamp_stamp_duty_product_id.list_price",
        "state",
    )
    def _compute_l10n_it_stamp_duty(self):
        for invoice in self:
            if invoice.state != "draft":
                continue
            elif invoice.l10n_it_account_stamp_is_stamp_duty_applied:
                stamp_product = (
                    invoice.company_id.l10n_it_account_stamp_stamp_duty_product_id
                )
                stamp_duty_amount = stamp_product.list_price
            else:
                stamp_duty_amount = 0
            invoice.l10n_it_stamp_duty = stamp_duty_amount

    def is_stamp_duty_applicable(self):
        stamp_product_id = self.company_id.with_context(
            lang=self.partner_id.lang
        ).l10n_it_account_stamp_stamp_duty_product_id
        if not stamp_product_id:
            raise UserError(
                self.env._("Missing stamp duty product in company settings!")
            )
        total_tax_base = sum(
            (
                self.currency_id._convert(
                    inv_tax.price_subtotal,
                    self.env.ref("base.EUR"),
                    self.company_id,
                    inv_tax.date,
                )
                for inv_tax in self.invoice_line_ids.filtered(
                    lambda line: (
                        set(line.tax_ids.ids)
                        & set(
                            stamp_product_id.l10n_it_account_stamp_stamp_duty_apply_tax_ids.ids
                        )
                    )
                )
            ),
            0.0,
        )
        return (
            total_tax_base
            >= stamp_product_id.l10n_it_account_stamp_tax_apply_min_total_base
        )

    @api.depends(
        "invoice_line_ids.price_subtotal",
        "line_ids.price_total",
        "currency_id",
        "company_id",
        "invoice_date",
        "move_type",
        "l10n_it_account_stamp_manually_apply_stamp_duty",
        "invoice_line_ids.tax_ids",
        "state",
    )
    def _compute_l10n_it_account_stamp_is_stamp_duty_applied(self):
        for invoice in self:
            if invoice.state != "draft":
                continue
            invoice.l10n_it_account_stamp_is_stamp_duty_applied = False
            if invoice.l10n_it_account_stamp_auto_compute_stamp_duty:
                invoice.l10n_it_account_stamp_is_stamp_duty_applied = (
                    invoice.is_stamp_duty_applicable()
                )
            else:
                if invoice.l10n_it_account_stamp_manually_apply_stamp_duty:
                    invoice.l10n_it_account_stamp_is_stamp_duty_applied = True

    def add_stamp_duty_invoice_line(self):
        for inv in self:
            if not inv.l10n_it_account_stamp_is_stamp_duty_applied:
                raise UserError(self.env._("Stamp duty is not applicable"))
            stamp_product_id = inv.company_id.with_context(
                lang=inv.partner_id.lang
            ).l10n_it_account_stamp_stamp_duty_product_id
            if not stamp_product_id:
                raise UserError(
                    self.env._("Missing stamp duty product in company settings!")
                )
            for line in inv.invoice_line_ids:
                if line.product_id and line.product_id.l10n_it_account_stamp_is_stamp:
                    raise UserError(
                        self.env._(
                            "Stamp duty line %s already present. Remove it first.",
                            line.name,
                        )
                    )
            stamp_account = stamp_product_id.property_account_income_id
            if not stamp_account:
                raise UserError(
                    self.env._(
                        "Missing account income configuration for %s",
                        stamp_product_id.name,
                    )
                )
            currency_id = stamp_product_id.currency_id or inv.company_currency_id
            price_unit = currency_id._convert(
                stamp_product_id.list_price, inv.currency_id, inv.company_id, inv.date
            )
            invoice_line_vals = {
                "move_id": inv.id,
                "product_id": stamp_product_id.id,
                "name": stamp_product_id.description_sale,
                "sequence": 99999,
                "account_id": stamp_account.id,
                "price_unit": price_unit,
                "quantity": 1,
                "display_type": "product",
                "product_uom_id": stamp_product_id.uom_id.id,
                "tax_ids": [Command.set(stamp_product_id.taxes_id.ids)],
            }
            inv.write({"invoice_line_ids": [Command.create(invoice_line_vals)]})

    def is_stamp_duty_line_present(self):
        self.ensure_one()
        for line in self.line_ids:
            if line.is_stamp_line:
                return True
        return False

    @api.depends(
        "invoice_line_ids",
        "invoice_line_ids.product_id",
        "invoice_line_ids.product_id.l10n_it_account_stamp_is_stamp",
    )
    def _compute_l10n_it_account_stamp_is_stamp_duty_invoice_line_present(self):
        for invoice in self:
            invoice.l10n_it_account_stamp_is_stamp_duty_invoice_line_present = (
                invoice.is_stamp_duty_product_present()
            )

    def is_stamp_duty_product_present(self):
        product_stamp = self.invoice_line_ids.filtered(
            lambda line: line.product_id.l10n_it_account_stamp_is_stamp
        )
        return bool(product_stamp)

    def _build_stamp_duty_lines(self, product):
        if (
            not product.property_account_income_id
            or not product.property_account_expense_id
        ):
            raise UserError(
                self.env._(
                    "Product %s must have income and expense accounts", product.name
                )
            )

        income_vals = {
            "name": self.env._("Stamp Duty Income"),
            "is_stamp_line": True,
            "partner_id": self.partner_id.id,
            "account_id": product.property_account_income_id.id,
            "journal_id": self.journal_id.id,
            "date": self.invoice_date,
            "debit": 0,
            "credit": product.list_price,
            "display_type": "cogs",
            "currency_id": self.currency_id.id,
        }
        if self.move_type == "out_refund":
            income_vals["debit"] = product.list_price
            income_vals["credit"] = 0

        expense_vals = {
            "name": self.env._("Stamp Duty Expense"),
            "is_stamp_line": True,
            "partner_id": self.partner_id.id,
            "account_id": product.property_account_expense_id.id,
            "journal_id": self.journal_id.id,
            "date": self.invoice_date,
            "debit": product.list_price,
            "credit": 0,
            "display_type": "cogs",
            "currency_id": self.currency_id.id,
        }
        if self.move_type == "out_refund":
            income_vals["debit"] = 0
            income_vals["credit"] = product.list_price

        return income_vals, expense_vals

    def _post(self, soft=True):
        drafts = self.filtered(lambda move: move.state == "draft")
        drafts.flush_recordset(
            [
                "l10n_it_account_stamp_is_stamp_duty_applied",
                "l10n_it_stamp_duty",
            ]
        )
        res = super()._post(soft=soft)
        for inv in self:
            posted = False
            if (
                inv.l10n_it_account_stamp_is_stamp_duty_applied
                and not inv.is_stamp_duty_line_present()
                and not inv.is_stamp_duty_product_present()
            ):
                if inv.state == "posted":
                    posted = True
                    inv.state = "draft"
                stamp_product_id = inv.company_id.with_context(
                    lang=inv.partner_id.lang
                ).l10n_it_account_stamp_stamp_duty_product_id
                if not stamp_product_id:
                    raise UserError(
                        self.env._("Missing stamp duty product in company settings!")
                    )
                income_vals, expense_vals = inv._build_stamp_duty_lines(
                    stamp_product_id
                )

                inv.line_ids = [
                    Command.create(income_vals),
                    Command.create(expense_vals),
                ]

                if posted:
                    inv.state = "posted"
        return res

    def button_draft(self):
        res = super().button_draft()
        for account_move in self:
            move_line_stamp_duty_ids = account_move.line_ids.filtered(
                lambda line: line.is_stamp_line
            )
            move_line_stamp_duty_ids.unlink()
        return res


class AccountInvoiceLine(models.Model):
    _inherit = "account.move.line"

    is_stamp_line = fields.Boolean(
        readonly=True
    )  # used only with automatic stamp duty active
