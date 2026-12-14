# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.fields import Command
from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestPreviewRoute(HttpCase):
    def test_route_is_not_website(self):
        """The preview returns a PDF and needs nothing from the website.

        With website=True and the website module installed, the route runs with
        the website company only, and the invoices of the other allowed companies
        are refused.
        """
        # Arrange
        router = self.env["ir.http"].routing_map()

        # Act
        rules = [
            rule
            for rule in router.iter_rules()
            if rule.rule.startswith("/fatturapa/preview/")
        ]

        # Assert
        self.assertEqual(len(rules), 2)
        for rule in rules:
            self.assertFalse(rule.endpoint.routing.get("website"))

    def test_route_served(self):
        # Arrange
        self.authenticate("admin", "admin")

        # Act
        response = self.url_open("/fatturapa/preview/0")

        # Assert
        self.assertEqual(response.status_code, 404)

    def test_invoice_of_other_allowed_company(self):
        """A user allowed on two companies previews the invoice of the second one."""
        # Arrange
        company = self.env.company
        other_company = self.env["res.company"].create({"name": "Other company"})
        user = self.env["res.users"].create(
            {
                "name": "Multi company user",
                "login": "multi_company_user",
                "password": "multi_company_user",
                "company_id": company.id,
                "company_ids": [Command.set((company | other_company).ids)],
                "group_ids": [
                    Command.set([self.env.ref("account.group_account_invoice").id])
                ],
            }
        )
        journal = self.env["account.journal"].create(
            {
                "name": "Sales other company",
                "code": "SOC",
                "type": "sale",
                "company_id": other_company.id,
            }
        )
        invoice = (
            self.env["account.move"]
            .with_company(other_company)
            .create(
                {
                    "move_type": "out_invoice",
                    "journal_id": journal.id,
                    "partner_id": self.env["res.partner"]
                    .create({"name": "Customer"})
                    .id,
                }
            )
        )
        self.authenticate(user.login, user.login)
        self.opener.cookies["cids"] = f"{other_company.id}-{company.id}"

        # Act
        response = self.url_open(f"/fatturapa/preview/{invoice.id}")

        # Assert: the access check passes, the draft invoice has no e-invoice (404)
        self.assertEqual(response.status_code, 404)
