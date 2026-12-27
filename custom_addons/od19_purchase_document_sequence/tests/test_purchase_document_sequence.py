from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


class TestPurchaseDocumentSequence(TransactionCase):
    """Basic tests for purchase document sequence fields."""

    def test_department_has_purchase_sequence_fields(self):
        department = self.env["hr.department"].create({
            "name": "Test Purchase Dept",
            "code": "T",
        })
        self.assertEqual(department.code, "T")
        self.assertFalse(department.pr_sequence_id)
        self.assertFalse(department.po_sequence_id)
        self.assertFalse(department.po_indent_sequence_id)

    def test_purchase_order_has_type_and_department(self):
        partner = self.env["res.partner"].create({"name": "Test Vendor"})
        order = self.env["purchase.order"].create({
            "partner_id": partner.id,
            "od19_purchase_type": "local",
        })
        self.assertEqual(order.od19_purchase_type, "local")

    def test_purchase_order_indent_type(self):
        partner = self.env["res.partner"].create({"name": "Test Indent Vendor"})
        order = self.env["purchase.order"].create({
            "partner_id": partner.id,
            "od19_purchase_type": "indent",
        })
        self.assertEqual(order.od19_purchase_type, "indent")

    def test_purchase_order_bulk_type(self):
        partner = self.env["res.partner"].create({"name": "Test Bulk Vendor"})
        order = self.env["purchase.order"].create({
            "partner_id": partner.id,
            "od19_purchase_type": "bulk",
        })
        self.assertEqual(order.od19_purchase_type, "bulk")

    def test_get_purchase_sequence_no_department(self):
        partner = self.env["res.partner"].create({"name": "Test No Dept Vendor"})
        order = self.env["purchase.order"].create({
            "partner_id": partner.id,
            "od19_purchase_type": "local",
        })
        # No department set, should return False
        self.assertFalse(order._get_purchase_sequence())

    def test_purchase_request_uses_department_sequence(self):
        sequence = self.env["ir.sequence"].create({
            "name": "Test PR Dept Sequence",
            "code": "purchase.request.test.dept",
            "prefix": "PRT-",
            "padding": 4,
        })
        department = self.env["hr.department"].create({
            "name": "Test PR Seq Dept",
            "code": "T",
            "pr_sequence_id": sequence.id,
        })
        request = self.env["purchase.request"].create({
            "department_id": department.id,
        })
        self.assertTrue(request.name.startswith("PRT-"))

    def test_purchase_request_without_department_sequence_uses_default(self):
        department = self.env["hr.department"].create({
            "name": "Test PR No Seq Dept",
            "code": "N",
        })
        request = self.env["purchase.request"].create({
            "department_id": department.id,
        })
        # No department sequence set: the department sequence is not applied
        # and the request falls back to the standard OCA numbering (PR...).
        self.assertTrue(request.name)
        self.assertFalse(request.name.startswith("PRT-"))


@tagged("post_install", "-at_install")
class TestPurchaseRequestLineMakePurchaseOrderWizard(TransactionCase):
    """Tests for the department / purchase-type fields added to the
    "Create RFQ" wizard so the generated purchase order runs the right
    sequence.

    Tagged ``post_install`` on purpose: the wizard creates
    ``purchase.order.line`` records whose ``od19_procurement_purpose`` field
    is NOT NULL and owned by ``od19_purchase_procurement_core``, a module that
    (transitively) depends on this one and therefore loads *after* it. Running
    at ``at_install`` time the owning module's Python is not imported yet, the
    field is unregistered, its default is not applied and the insert violates
    the not-null constraint. Running after the whole registry is loaded avoids
    that load-order artifact.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Wizard = cls.env["purchase.request.line.make.purchase.order"]
        cls.Request = cls.env["purchase.request"]
        cls.PickingType = cls.env.ref("stock.picking_type_in")

        cls.pr_sequence = cls.env["ir.sequence"].create({
            "name": "Test Wizard PR Sequence",
            "code": "purchase.request.test.wizard",
            "prefix": "PRW-",
            "padding": 4,
        })
        cls.po_sequence = cls.env["ir.sequence"].create({
            "name": "Test Wizard PO Local Sequence",
            "code": "purchase.order.test.wizard.local",
            "prefix": "PWL-",
            "padding": 4,
        })
        cls.po_indent_sequence = cls.env["ir.sequence"].create({
            "name": "Test Wizard PO Indent Sequence",
            "code": "purchase.order.test.wizard.indent",
            "prefix": "IWL-",
            "padding": 4,
        })
        cls.department = cls.env["hr.department"].create({
            "name": "Wizard Test Dept",
            "code": "WZ",
            "pr_sequence_id": cls.pr_sequence.id,
            "po_sequence_id": cls.po_sequence.id,
            "po_indent_sequence_id": cls.po_indent_sequence.id,
        })
        cls.vendor = cls.env["res.partner"].create({
            "name": "Wizard Test Vendor",
            "supplier_rank": 1,
        })
        cls.product = cls.env["product.product"].create({
            "name": "Wizard Test Product",
            "type": "consu",
            "is_storable": True,
        })
        cls.env["product.supplierinfo"].create({
            "partner_id": cls.vendor.id,
            "product_tmpl_id": cls.product.product_tmpl_id.id,
            "min_qty": 1.0,
        })

    def _make_request(self, qty=5.0):
        request = self.Request.create({
            "picking_type_id": self.PickingType.id,
            "requested_by": self.env.user.id,
            "department_id": self.department.id,
            "line_ids": [
                (0, 0, {
                    "product_id": self.product.id,
                    "product_uom_id": self.product.uom_id.id,
                    "product_qty": qty,
                })
            ],
        })
        request.button_approved()
        return request

    def _make_wizard(self, request, purchase_type="local"):
        return self.Wizard.with_context(
            active_model="purchase.request",
            active_ids=[request.id],
        ).create({
            "supplier_id": self.vendor.id,
            "department_id": self.department.id,
            "od19_purchase_type": purchase_type,
        })

    # ------------------------------------------------------------------
    # default_get
    # ------------------------------------------------------------------
    def test_default_department_is_filled_from_request(self):
        request = self._make_request()
        wizard = self.Wizard.with_context(
            active_model="purchase.request",
            active_ids=[request.id],
        ).create({"supplier_id": self.vendor.id})
        self.assertEqual(wizard.department_id, self.department)
        self.assertEqual(wizard.od19_purchase_type, "local")

    # ------------------------------------------------------------------
    # make_purchase_order guard
    # ------------------------------------------------------------------
    def test_make_purchase_order_without_department_raises(self):
        request = self._make_request()
        wizard = self.Wizard.create({"supplier_id": self.vendor.id})
        wizard.department_id = False
        with self.assertRaises(UserError):
            wizard.make_purchase_order()

    # ------------------------------------------------------------------
    # _prepare_purchase_order propagation
    # ------------------------------------------------------------------
    def test_prepare_purchase_order_propagates_department_and_type(self):
        request = self._make_request()
        line = request.line_ids[:1]
        wizard = self.Wizard.create({
            "supplier_id": self.vendor.id,
            "department_id": self.department.id,
            "od19_purchase_type": "indent",
            "item_ids": [
                (0, 0, {
                    "line_id": line.id,
                    "request_id": request.id,
                    "product_id": self.product.id,
                    "name": self.product.name,
                    "product_qty": 5.0,
                    "product_uom_id": self.product.uom_id.id,
                })
            ],
        })
        data = wizard._prepare_purchase_order(
            self.PickingType, self.env.company, "TEST-ORIGIN"
        )
        self.assertEqual(data["department_id"], self.department.id)
        self.assertEqual(data["od19_purchase_type"], "indent")

    # ------------------------------------------------------------------
    # sequence preview
    # ------------------------------------------------------------------
    def test_sequence_preview_follows_purchase_type(self):
        request = self._make_request()
        wizard = self._make_wizard(request, purchase_type="local")
        self.assertEqual(wizard.od19_sequence_preview, self.po_sequence.name)
        wizard.od19_purchase_type = "indent"
        self.assertEqual(
            wizard.od19_sequence_preview, self.po_indent_sequence.name
        )

    # ------------------------------------------------------------------
    # end-to-end: PO gets the correct sequence
    # ------------------------------------------------------------------
    def test_make_purchase_order_uses_local_sequence(self):
        request = self._make_request()
        self._make_wizard(request, purchase_type="local").make_purchase_order()
        po = request.line_ids.purchase_lines.order_id
        self.assertEqual(po.department_id, self.department)
        self.assertEqual(po.od19_purchase_type, "local")
        self.assertTrue(po.name.startswith("PWL-"))

    def test_make_purchase_order_uses_indent_sequence(self):
        request = self._make_request()
        self._make_wizard(request, purchase_type="indent").make_purchase_order()
        po = request.line_ids.purchase_lines.order_id
        self.assertEqual(po.department_id, self.department)
        self.assertEqual(po.od19_purchase_type, "indent")
        self.assertTrue(po.name.startswith("IWL-"))
        self.assertFalse(po.name.startswith("PWL-"))
