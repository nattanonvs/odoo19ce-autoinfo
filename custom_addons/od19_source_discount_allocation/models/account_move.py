from odoo import _, api, fields, models
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = "account.move"

    od19_src_discount_ids = fields.One2many(
        "od19.source.discount.allocation",
        "move_id",
        string="ส่วนลดจากเอกสารต้นทาง",
    )
    od19_src_discount_total = fields.Monetary(
        string="ส่วนลดต้นทางที่ได้รับ",
        currency_field="currency_id",
        compute="_compute_od19_src_discount_total",
    )
    od19_src_discount_source_ref = fields.Char(
        string="เอกสารต้นทาง",
        compute="_compute_od19_src_discount_source_ref",
    )
    od19_src_discount_remaining = fields.Monetary(
        string="คงเหลือกลาง",
        currency_field="currency_id",
        compute="_compute_od19_src_discount_source_ref",
        help="ส่วนลดเหมาของเอกสารต้นทางที่ยังปันไม่ครบ",
    )
    od19_src_discount_source_visible = fields.Boolean(
        compute="_compute_od19_src_discount_source_ref",
    )

    # ------------------------------------------------------------------
    # Computes
    # ------------------------------------------------------------------
    @api.depends("od19_src_discount_ids.allocated_amount", "od19_src_discount_ids.state")
    def _compute_od19_src_discount_total(self):
        for move in self:
            move.od19_src_discount_total = sum(
                move.od19_src_discount_ids.filtered(
                    lambda r: r.state == "applied"
                ).mapped("allocated_amount")
            )

    @api.depends(
        "invoice_line_ids.purchase_line_id",
        "invoice_line_ids.sale_line_ids",
        "invoice_line_ids.od19_source_picking_id",
    )
    def _compute_od19_src_discount_source_ref(self):
        for move in self:
            source = move._od19_sdd_source()
            if source:
                move.od19_src_discount_source_ref = source.display_name
                move.od19_src_discount_remaining = source.od19_src_discount_remaining
                move.od19_src_discount_source_visible = True
            else:
                move.od19_src_discount_source_ref = False
                move.od19_src_discount_remaining = 0.0
                move.od19_src_discount_source_visible = False

    # ------------------------------------------------------------------
    # Lineage helpers
    # ------------------------------------------------------------------
    def _od19_sdd_source_candidates(self):
        """คืนค่า [(source_record, billed_amount)] ของเอกสารต้นทางที่ผูกกับบิลนี้."""
        self.ensure_one()
        results = []
        for order in self.invoice_line_ids.purchase_line_id.order_id:
            lines = self.invoice_line_ids.filtered(
                lambda l: l.purchase_line_id.order_id == order
            )
            results.append((order, self._od19_sdd_sum_lines(lines)))
        for order in self.invoice_line_ids.sale_line_ids.order_id:
            lines = self.invoice_line_ids.filtered(
                lambda l: order in l.sale_line_ids.order_id
            )
            results.append((order, self._od19_sdd_sum_lines(lines)))
        for picking in self.invoice_line_ids.od19_source_picking_id:
            lines = self.invoice_line_ids.filtered(
                lambda l: l.od19_source_picking_id == picking
            )
            results.append((picking, self._od19_sdd_sum_lines(lines)))
        return results

    @api.model
    def _od19_sdd_sum_lines(self, lines):
        return round(
            sum(
                line._od19_sdd_line_net()
                for line in lines
                if line._od19_sdd_is_from_source()
            ),
            2,
        )

    def _od19_sdd_source(self, raise_on_multiple=False):
        """เอกสารต้นทางรากเดียวที่ผูกกับบิลนี้ (None ถ้าไม่มี/ไม่ชัดเจน)."""
        self.ensure_one()
        candidates = self._od19_sdd_source_candidates()
        if not candidates:
            return None
        if len(candidates) > 1:
            if raise_on_multiple:
                raise UserError(
                    _(
                        "บิลนี้อ้างอิงหลายเอกสารต้นทาง (%(names)s) — "
                        "ไม่สามารถปันส่วนลดอัตโนมัติได้",
                        names=", ".join(source.display_name for source, _amt in candidates),
                    )
                )
            return None
        return candidates[0][0]

    def _od19_sdd_billed_lines(self, source):
        """บรรทัดของบิลนี้ที่ดึงมาจาก ``source``."""
        self.ensure_one()
        if source._name == "purchase.order":
            return self.invoice_line_ids.filtered(
                lambda l: l.purchase_line_id.order_id == source
            )
        if source._name == "sale.order":
            return self.invoice_line_ids.filtered(
                lambda l: source in l.sale_line_ids.order_id
            )
        if source._name == "stock.picking":
            return self.invoice_line_ids.filtered(
                lambda l: l.od19_source_picking_id == source
            )
        return self.env["account.move.line"].browse()

    @api.model
    def _od19_sdd_bills_of_source(self, source):
        """บิลร่างทั้งหมดที่ดึงบรรทัดจาก ``source`` (เรียงตามวันที่/เลขที่)."""
        if source._name == "purchase.order":
            domain = [("purchase_line_id.order_id", "=", source.id)]
        elif source._name == "sale.order":
            domain = [("sale_line_ids.order_id", "=", source.id)]
        elif source._name == "stock.picking":
            domain = [("od19_source_picking_id", "=", source.id)]
        else:
            return self.browse()
        lines = self.env["account.move.line"].search(domain)
        moves = lines.move_id.filtered(
            lambda m: m.state == "draft" and m.move_type in ("in_invoice", "out_invoice")
        )
        return moves.sorted(
            key=lambda m: (m.invoice_date or m.date or fields.Date.today(), m.id)
        )

    # ------------------------------------------------------------------
    # Allocation
    # ------------------------------------------------------------------
    def od19_action_allocate_source_discount(self):
        """ปุ่มบนบิล: ปันส่วนลดจากเอกสารต้นทางเข้าบิลนี้."""
        self.ensure_one()
        if self.state != "draft":
            raise UserError(_("ปันส่วนส่วนลดได้เฉพาะบิลร่าง (draft) เท่านั้น"))
        if self.move_type not in ("in_invoice", "out_invoice"):
            raise UserError(_("ปันส่วนส่วนลดรองรับเฉพาะใบแจ้งหนี้/ใบกำกับภาษีเท่านั้น"))
        source = self._od19_sdd_source(raise_on_multiple=True)
        if not source:
            raise UserError(_("ไม่พบบรรทัดในบิลนี้ที่ดึงมาจากเอกสารต้นทาง"))
        allocated = self._od19_sdd_allocate_for_source(source)
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "success",
                "message": _("ปันส่วนลด %(amount).2f ให้บิลนี้แล้ว", amount=allocated),
                "next": {"type": "ir.actions.client", "tag": "reload"},
            },
        }

    def _od19_sdd_allocate_for_source(self, source):
        """คำนวณ สร้าง/อัปเดต ledger และกระจายส่วนลดลงบรรทัด (idempotent)."""
        self.ensure_one()
        lumpsum = source.od19_src_discount_lumpsum or 0.0
        if lumpsum <= 0:
            raise UserError(
                _("เอกสารต้นทาง %(name)s ไม่มีส่วนลดเหมา", name=source.display_name)
            )
        if self.currency_id != source.od19_src_discount_currency_id:
            raise UserError(_("สกุลเงินของบิลไม่ตรงกับเอกสารต้นทาง"))

        source_net = round(source._od19_sdd_source_net(), 2)
        if source_net <= 0:
            raise UserError(_("เอกสารต้นทางไม่มีมูลค่าที่เปิดบิลได้"))

        lines = self._od19_sdd_billed_lines(source)
        line_nets = [line._od19_sdd_line_net() for line in lines]
        billed = round(sum(line_nets), 2)

        Allocation = self.env["od19.source.discount.allocation"]
        existing = Allocation.search(
            source._od19_sdd_allocation_domain() + [("state", "=", "applied")]
        )
        other = existing.filtered(lambda r: r.move_id != self)
        already_allocated = sum(other.mapped("allocated_amount"))
        already_billed = sum(other.mapped("billed_amount"))
        is_final = round(already_billed + billed, 2) >= source_net - 0.01

        result = source._od19_sdd_compute_allocated(
            source_net, billed, lumpsum, already_allocated, is_final
        )

        vals = {
            "source_res_model": source._name,
            "source_res_id": source.id,
            "move_id": self.id,
            "source_net": source_net,
            "billed_amount": billed,
            "proportion": result["proportion"],
            "allocated_amount": result["allocated"],
            "is_final": result["is_final"],
            "state": "applied",
            "allocated_at": fields.Datetime.now(),
            "allocated_by": self.env.user.id,
        }
        current = existing.filtered(lambda r: r.move_id == self)
        if current:
            current.write(vals)
        else:
            Allocation.create(vals)

        self._od19_sdd_apply_lines(source, lines, line_nets, result["allocated"])
        source._od19_sdd_clear_cache()
        return result["allocated"]

    def _od19_sdd_apply_lines(self, source, lines, line_nets, allocated):
        """กระจายส่วนลดลงบรรทัด + ปรับ discount รายบรรทัด."""
        self.ensure_one()
        shares = source._od19_sdd_distribute_lines(allocated, line_nets)
        for line, share in zip(lines, shares):
            gross = line.price_unit * line.quantity
            base = line.od19_doc_discount_base or line.price_subtotal
            vals = {
                "od19_doc_discount_base": base,
                "od19_doc_discount_amt": share,
            }
            if gross:
                new_discount = 100.0 * (1 - (base - share) / gross)
                vals["discount"] = max(0.0, min(100.0, round(new_discount, 6)))
            line.with_context(od19_sdd_applying=True).write(vals)

    def od19_action_cancel_source_discount(self):
        """ยกเลิกการปันส่วนลดของบิลนี้ + คืนค่า discount เดิม."""
        self.ensure_one()
        allocations = self.od19_src_discount_ids.filtered(
            lambda r: r.state == "applied"
        )
        if not allocations:
            return False
        allocations.write({"state": "cancelled"})
        self._od19_sdd_restore_lines()
        for allocation in allocations:
            source = self.env[allocation.source_res_model].browse(allocation.source_res_id)
            source._od19_sdd_clear_cache()
        return True

    def _od19_sdd_restore_lines(self):
        self.ensure_one()
        for line in self.invoice_line_ids.filtered(
            lambda l: l.od19_doc_discount_amt or l.od19_doc_discount_base
        ):
            gross = line.price_unit * line.quantity
            base = line.od19_doc_discount_base
            vals = {"od19_doc_discount_amt": 0.0, "od19_doc_discount_base": 0.0}
            if gross and base:
                original = 100.0 * (1 - base / gross)
                vals["discount"] = max(0.0, min(100.0, round(original, 6)))
            line.with_context(od19_sdd_applying=True).write(vals)

    def _od19_sdd_recompute_allocation(self):
        """คำนวณใหม่หลังบรรทัดเปลี่ยน (เรียกจาก account.move.line.unlink)."""
        for move in self:
            if move.state != "draft" or move.move_type not in ("in_invoice", "out_invoice"):
                continue
            if not move.od19_src_discount_ids.filtered(lambda r: r.state == "applied"):
                continue
            source = move._od19_sdd_source()
            if not source:
                move.od19_action_cancel_source_discount()
                continue
            try:
                move._od19_sdd_allocate_for_source(source)
            except UserError:
                move.od19_action_cancel_source_discount()
