from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestContactPerson(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_partner = cls.env["res.partner"].create(
            {
                "name": "OD19 Contact Company",
                "is_company": True,
            }
        )
        cls.sales_contact = cls.env["res.partner"].create(
            {
                "name": "Sales Contact",
                "parent_id": cls.company_partner.id,
                "od19_contact_role": "sales",
                "phone": "+66000000001",
                "email": "sales@example.com",
            }
        )
        cls.purchasing_contact = cls.env["res.partner"].create(
            {
                "name": "Purchasing Contact",
                "parent_id": cls.company_partner.id,
                "od19_contact_role": "purchasing",
                "phone": "+66000000002",
                "email": "purchasing@example.com",
            }
        )

    def test_mixin_contact_person_related_fields(self):
        # The Many2one mixin still drives stock.picking / account.move.
        move = self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.company_partner.id,
                "od19_contact_person_id": self.sales_contact.id,
            }
        )
        self.assertEqual(move.od19_contact_person_id, self.sales_contact)
        self.assertEqual(move.od19_contact_phone, self.sales_contact.phone)
        self.assertEqual(move.od19_contact_email, self.sales_contact.email)

    def test_sale_order_contact_person_free_text(self):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.company_partner.id,
                "od19_contact_person": "Khun Somchai",
                "od19_contact_phone": "+66900000001",
                "od19_contact_email": "somchai@example.com",
            }
        )
        self.assertEqual(order.od19_contact_person, "Khun Somchai")
        self.assertEqual(order.od19_contact_phone, "+66900000001")
        self.assertEqual(order.od19_contact_email, "somchai@example.com")

    def test_purchase_order_contact_person_free_text(self):
        order = self.env["purchase.order"].create(
            {
                "partner_id": self.company_partner.id,
                "od19_contact_person": "Khun Somsri",
                "od19_contact_phone": "+66900000002",
            }
        )
        self.assertEqual(order.od19_contact_person, "Khun Somsri")
        self.assertEqual(order.od19_contact_phone, "+66900000002")

    def test_default_contact_role_selection(self):
        self.assertEqual(
            self.company_partner._od19_contact_for_role("sales"),
            self.sales_contact,
        )
        self.assertEqual(
            self.company_partner._od19_contact_for_role("purchasing"),
            self.purchasing_contact,
        )

    def test_onchange_sets_default_contact(self):
        self.company_partner.od19_default_contact_id = self.sales_contact
        move = self.env["account.move"].new({"partner_id": self.company_partner.id})
        move._onchange_partner_id_od19_contact()
        self.assertEqual(move.od19_contact_person_id, self.sales_contact)
