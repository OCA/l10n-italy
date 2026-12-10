# Copyright 2026 LorenzoC0, Innovyou
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo.tests import TransactionCase


class TestResPartner(TransactionCase):
    def test_reason_of_commercial_entity(self):
        agent = self.env["res.partner"].create(
            {"name": "Agent", "is_company": True, "l10n_it_withholding_reason": "R"}
        )
        contact = self.env["res.partner"].create(
            {"name": "Contact", "parent_id": agent.id}
        )
        self.assertEqual(contact.l10n_it_withholding_reason, "R")
        agent.l10n_it_withholding_reason = "Q"
        self.assertEqual(contact.l10n_it_withholding_reason, "Q")
