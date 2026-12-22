# Copyright 2014-2019 Dinamiche Aziendali srl
# (http://www.dinamicheaziendali.it/)
# @author: Marco Calcagni <mcalcagni@dinamicheaziendali.it>
# @author: Gianmarco Conte <gconte@dinamicheaziendali.it>
# Copyright (c) 2019, Link IT Europe Srl
# @author: Matteo Bilotta <mbilotta@linkeurope.it>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from collections import defaultdict

from odoo import fields, models
from odoo.fields import Domain
from odoo.tools import config

from .stock_delivery_note import DATE_FORMAT, DOMAIN_INVOICE_STATUSES


class AccountInvoice(models.Model):
    _inherit = "account.move"

    delivery_note_ids = fields.Many2many(
        "stock.delivery.note",
        "stock_delivery_note_account_invoice_rel",
        "invoice_id",
        "delivery_note_id",
        string="Delivery Notes",
        copy=False,
    )

    delivery_note_count = fields.Integer(compute="_compute_delivery_note_count")

    def _compute_delivery_note_count(self):
        for invoice in self:
            invoice.delivery_note_count = len(invoice.delivery_note_ids)

    def goto_delivery_notes(self, **kwargs):
        delivery_notes = self.mapped("delivery_note_ids")
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "l10n_it_delivery_note.stock_delivery_note_action"
        )
        action.update(kwargs)

        if len(delivery_notes) > 1:
            action["domain"] = Domain("id", "in", delivery_notes.ids)

        elif len(delivery_notes) == 1:
            action["views"] = [
                (
                    self.env.ref(
                        "l10n_it_delivery_note.stock_delivery_note_form_view"
                    ).id,
                    "form",
                )
            ]
            action["res_id"] = delivery_notes.id

        else:
            action = {"type": "ir.actions.act_window_close"}

        return action

    def goto_invoice(self, **kwargs):
        self.ensure_one()

        if self.move_type.startswith("out"):
            view_id = self.env.ref("account.view_move_form").id

        else:
            view_id = False

        return {
            "type": "ir.actions.act_window",
            "res_model": "account.move",
            "res_id": self.id,
            "views": [(view_id, "form")],
            "view_mode": "form",
            "target": "current",
            **kwargs,
        }

    def _prepare_note_dn_value(self, sequence, delivery_note_id):
        return {
            "sequence": sequence,
            "display_type": "line_note",
            "name": self.env._(
                """Delivery Note "%(ddt_name)s" of %(ddt_date)s""",
                ddt_name=delivery_note_id.name,
                ddt_date=delivery_note_id.date.strftime(DATE_FORMAT),
            ),
            "note_dn": True,
            "delivery_note_id": delivery_note_id.id,
            "quantity": 0,
        }

    def update_delivery_note_lines(self):
        context = {}

        for invoice in self.filtered(lambda i: i.delivery_note_ids):
            new_lines = []
            old_lines = invoice.invoice_line_ids.filtered(lambda line: line.note_dn)
            old_lines.unlink()

            #
            # TODO: Come bisogna comportarsi nel caso in
            #        cui il DdT non sia un DdT "valido"?
            #       Al momento, potrebbe essere possibile avere
            #       sia sei DdT senza numero (non ancora confermati)
            #       così come è possibile avere dei DdT senza, necessariamente,
            #       data di trasporto (non è un campo obbligatorio).
            #

            #
            # THIS ALLOWS TO CHANGE TRANSLATION LANGUAGE FOR EVERY INVOICE!
            #
            #   See: odoo/tools/translate.py -> 'def _get_lang(self, frame):'
            #
            context["lang"] = invoice.partner_id.lang

            if len(invoice.delivery_note_ids) == 1:
                sequence = invoice.invoice_line_ids[0].sequence - 1
                new_lines.append(
                    (
                        0,
                        False,
                        self._prepare_note_dn_value(
                            sequence, invoice.delivery_note_ids[0]
                        ),
                    )
                )
            else:
                for line in invoice.invoice_line_ids:
                    sequence = line.sequence - 1
                    delivery_note_line = invoice.mapped(
                        "delivery_note_ids.line_ids"
                    ) & line.mapped("sale_line_ids.delivery_note_line_ids")
                    for delivery_note_id in delivery_note_line.filtered(
                        lambda l: l.invoice_status  # noqa: E741
                        == DOMAIN_INVOICE_STATUSES[2]
                    ).mapped("delivery_note_id"):
                        line.delivery_note_id = delivery_note_id.id
                        new_lines.append(
                            (
                                0,
                                False,
                                self._prepare_note_dn_value(sequence, delivery_note_id),
                            )
                        )

            invoice.write({"line_ids": new_lines})

    def unlink(self):
        # Ripristino il valore delle delivery note
        # per poterle rifatturare
        inv_lines = self.mapped("invoice_line_ids")
        all_dnls = inv_lines.mapped("sale_line_ids").mapped("delivery_note_line_ids")
        inv_dnls = self.mapped("delivery_note_ids").mapped("line_ids")
        dnls_to_unlink = all_dnls & inv_dnls
        self_ids = set(self.ids)
        res = super().unlink()
        # Non risincronizzare le righe DDT ancora coperte da un'altra fattura
        # posted: l'eliminazione di una bozza non deve degradarne lo stato.
        dnls_to_resync = dnls_to_unlink.filtered(
            lambda dnl: not any(
                move.state == "posted" and move.id not in self_ids
                for move in dnl.delivery_note_id.invoice_ids
            )
        )
        dnls_to_resync.sync_invoice_status()
        dns_to_reset = dnls_to_resync.mapped("delivery_note_id")
        dns_to_reset._compute_invoice_status()
        for dn in dns_to_reset:
            dn.state = "confirm"
        return res

    def button_cancel(self):  # pylint: disable=missing-return
        super().button_cancel()
        dn_lines = (
            self.invoice_line_ids.sale_line_ids.delivery_note_line_ids
            | self.delivery_note_ids.line_ids
        )
        # Non risincronizzare le righe DDT ancora coperte da un'altra
        # fattura posted: la cancellazione non deve degradarne lo stato.
        dn_lines_to_resync = dn_lines.filtered(
            lambda dnl: not (dnl.delivery_note_id.invoice_ids - self).filtered(
                lambda move: move.state == "posted"
            )
        )
        dn_lines_to_resync.sync_invoice_status()
        dns_to_reset = dn_lines_to_resync.delivery_note_id
        dns_to_reset._compute_invoice_status()
        dns_to_reset.state = "confirm"

    def _l10n_it_edi_invoice_is_direct(self):
        """An invoice is direct if ddt are all done the same day as the invoice."""
        delivery_notes = self._get_dati_ddt_delivery_notes()
        if delivery_notes:
            return all(ddt.date == self.invoice_date for ddt in delivery_notes)
        if self._export_pickings_as_ddt():
            return super()._l10n_it_edi_invoice_is_direct()
        # There is no DdT to defer the invoice to
        return True

    def _l10n_it_edi_get_values(self, pdf_values=None):
        """Extend to add dati_ddt_list for delivery notes."""
        values = super()._l10n_it_edi_get_values(pdf_values)
        values["dati_ddt_list"] = self._get_dati_ddt(values["base_lines"])
        if values["dati_ddt_list"] or not self._export_pickings_as_ddt():
            # Do not export the pickings of l10n_it_stock_ddt
            values["ddt_dict"] = {}
        return values

    def _export_pickings_as_ddt(self):
        """Whether the pickings are exported as DdT, as l10n_it_stock_ddt does.

        The DdT are the delivery notes of this module, the pickings are not:
        the DdT number that l10n_it_stock_ddt assigns to them is hidden,
        so they are never exported, not even for invoices without delivery notes.

        Only the tests of the other modules (e.g. l10n_it_stock_ddt) keep
        the pickings as DdT, because they expect them to be exported.
        """
        return config["test_enable"] and not self.env.context.get(
            "test_l10n_it_delivery_note"
        )

    def _get_dati_ddt_delivery_notes(self):
        """Get the DdT to export, sorted by date.

        NumeroDDT and DataDDT are mandatory, so only confirmed DdT are exported.
        """
        self.ensure_one()
        return self.delivery_note_ids.filtered(lambda dn: dn.name and dn.date).sorted(
            lambda dn: (dn.date, dn.id)
        )

    def _get_dati_ddt_invoice_lines(self, delivery_note):
        """
        Get the invoice lines shipped by `delivery_note`.

        The link goes through the sale order lines because an invoice line
        can be shipped by more than one DdT (partial deliveries),
        while `delivery_note_id` can only store one of them.
        """
        self.ensure_one()
        invoice_lines = self.invoice_line_ids.filtered(
            lambda line: line.display_type == "product"
        )
        sale_lines = delivery_note.line_ids.sale_line_id
        return invoice_lines.filtered(
            lambda line, dn=delivery_note: line.sale_line_ids & sale_lines
            or line.delivery_note_id == dn
        )

    def _get_dati_ddt(self, base_lines):
        """
        Get the data for rendering DatiDDT, one dictionary per DdT.

        :param base_lines: the lines exported as DettaglioLinee
        """
        self.ensure_one()

        delivery_notes = self._get_dati_ddt_delivery_notes()
        if not delivery_notes:
            return []

        # RiferimentoNumeroLinea has to match the NumeroLinea of DettaglioLinee,
        # that are numbered on base_lines and not on the invoice lines
        line_numbers = defaultdict(list)
        for base_line in base_lines:
            line_numbers[base_line["record"]].append(
                base_line["it_values"]["numero_linea"]
            )

        return [
            {
                "NumeroDDT": delivery_note.name,
                "DataDDT": delivery_note.date,
                "RiferimentoNumeroLinea": sorted(
                    number
                    for line in self._get_dati_ddt_invoice_lines(delivery_note)
                    for number in line_numbers[line]
                ),
            }
            for delivery_note in delivery_notes
        ]
