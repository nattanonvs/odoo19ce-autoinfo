# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestPurchaseRequestLineGate(TransactionCase):
    """A vendor and a unit price are required before a PR can be submitted.

    Tagged ``post_install`` on purpose: ``setUpClass`` creates a
    ``project.project`` whose ``od19_project_type`` field is NOT NULL and is
    owned by ``od19_project_document_sequence``, a module that loads *after*
    this one. Running at ``at_install`` time the owning module's Python is not
    imported yet, the field is unregistered, its default is not applied and the
    insert violates the not-null constraint. Running after the whole registry
    is loaded avoids that load-order artifact.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Request = cls.env["purchase.request"]
        cls.Line = cls.env["purchase.request.line"]
        cls.Product = cls.env["product.product"]
        cls.Project = cls.env["project.project"]
        cls.supplier = cls.env["res.partner"].create({"name": "Wiz Vendor"})
        cls.product = cls.Product.create({"name": "Wiz Product", "type": "consu"})
        cls.project = cls.Project.create({"name": "Wiz Project"})

    def _request(self):
        department = self.env["hr.department"].create({"name": "Wiz Dept"})
        user = self.env["res.users"].create(
            {"name": "Wiz User", "login": "wiz_user"}
        )
        self.env["hr.employee"].create(
            {
                "name": "Wiz User",
                "user_id": user.id,
                "department_id": department.id,
            }
        )
        return self.Request.create(
            {"requested_by": user.id, "od19_project_id": self.project.id}
        )

    def _line(self, request, price):
        return self.Line.create(
            {
                "request_id": request.id,
                "product_id": self.product.id,
                "product_qty": 1.0,
                "product_uom_id": self.product.uom_id.id,
                "od19_price_unit": price,
            }
        )

    def test_submit_blocked_without_price(self):
        request = self._request()
        self._line(request, 0.0)
        with self.assertRaises(UserError) as ctx:
            request.button_to_approve()
        self.assertEqual(request.state, "draft")
        self.assertIn("price", str(ctx.exception).lower())

    def test_submit_blocked_without_supplier(self):
        request = self._request()
        self._line(request, 5.0)
        with self.assertRaises(UserError):
            request.button_to_approve()
        self.assertEqual(request.state, "draft")

    def test_submit_allowed_with_supplier_and_price(self):
        self.env["product.supplierinfo"].create(
            {
                "partner_id": self.supplier.id,
                "product_tmpl_id": self.product.product_tmpl_id.id,
                "price": 12.0,
            }
        )
        request = self._request()
        self._line(request, 12.0)
        request.button_to_approve()
        self.assertEqual(request.state, "to_approve")


@tagged("post_install", "-at_install")
class TestPurchaseRequestToPurchaseOrder(TransactionCase):
    """Price and project flow from an approved PR into the generated PO.

    Tagged ``post_install`` on purpose: ``setUpClass`` creates a
    ``project.project`` whose ``od19_project_type`` field is NOT NULL and is
    owned by ``od19_project_document_sequence``, a module that loads *after*
    this one. Running after the whole registry is loaded avoids the load-order
    not-null violation.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Request = cls.env["purchase.request"]
        cls.Line = cls.env["purchase.request.line"]
        cls.Product = cls.env["product.product"]
        cls.Project = cls.env["project.project"]
        cls.supplier = cls.env["res.partner"].create({"name": "PO Vendor"})
        cls.project = cls.Project.create({"name": "PO Project"})
        cls.product = cls.Product.create({"name": "PO Product", "type": "consu"})
        # Vendor configured with a different price on purpose: the PR price
        # (7.5) must win over the vendor price (99.0) on the generated PO.
        cls.env["product.supplierinfo"].create(
            {
                "partner_id": cls.supplier.id,
                "product_tmpl_id": cls.product.product_tmpl_id.id,
                "price": 99.0,
            }
        )

    def _approved_request_with_line(self):
        department = self.env["hr.department"].create({"name": "PO Dept"})
        user = self.env["res.users"].create(
            {"name": "PO User", "login": "po_user"}
        )
        self.env["hr.employee"].create(
            {
                "name": "PO User",
                "user_id": user.id,
                "department_id": department.id,
            }
        )
        request = self.Request.create(
            {"requested_by": user.id, "od19_project_id": self.project.id}
        )
        line = self.Line.create(
            {
                "request_id": request.id,
                "product_id": self.product.id,
                "product_qty": 1.0,
                "product_uom_id": self.product.uom_id.id,
                "od19_price_unit": 7.5,
            }
        )
        request.button_to_approve()
        request.button_approved()
        return request, line

    def test_price_and_project_propagate_to_po(self):
        request, line = self._approved_request_with_line()
        self.assertEqual(request.state, "approved")

        Wizard = self.env["purchase.request.line.make.purchase.order"]
        wizard = Wizard.create(
            {
                "supplier_id": self.supplier.id,
                "department_id": request.department_id.id,
                "item_ids": Wizard.get_items(line.ids),
            }
        )
        wizard.make_purchase_order()

        po_line = self.env["purchase.order.line"].search(
            [("purchase_request_lines", "in", line.id)], limit=1
        )
        self.assertTrue(po_line, "A purchase order line must be created")
        self.assertEqual(po_line.price_unit, 7.5)
        self.assertEqual(po_line.od19_project_id, self.project)
