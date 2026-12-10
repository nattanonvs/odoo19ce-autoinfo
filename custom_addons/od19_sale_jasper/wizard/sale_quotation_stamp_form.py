# -*- coding: utf-8 -*-
"""Quotation Form with CONFIRMED stamp (ใบเสนอราคา + ตราประทับ).

Same page layout as :class:`sale.quotation.form`, but the printed page carries
the CONFIRMED rubber stamp sourced from ``od19_sales_confirm_stamp``
(``stamp_date`` / ``stamp_code`` / ``confirmed_by_id``) and
``od19_sales_project_context`` (``od19_project_id.job_no``).

JasperReports cannot rotate an element by an arbitrary angle, so the stamp is
drawn on the fly as a tilted PNG (:func:`_render_stamp_png`) and embedded as a
single ``<image>`` in the report's background band.
"""
import os
import shutil
import tempfile

from odoo import _, fields, models
from odoo.exceptions import UserError

from odoo.addons.od19_reporting_jasper.wizard.invoice_form import DATE_FORMATS

# Stamp layout, in points, mirroring the original JRXML frame.  The raster is
# drawn at ``_STAMP_SCALE`` times this size for a crisp print and then tilted.
_STAMP_WIDTH = 214
_STAMP_HEIGHT = 150
_STAMP_SCALE = 4
_STAMP_ANGLE = 10  # degrees, tilted counter-clockwise

_STAMP_RED = (196, 30, 45)
_STAMP_MONTHS_TH = (
    "ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.",
    "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค.",
)
_STAMP_MONTHS_EN = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)


def _format_stamp_date(value, pattern, thai):
    """Format ``value`` like ``SimpleDateFormat(pattern, Locale)``.

    Only the tokens used by :data:`DATE_FORMATS` are handled; the Thai locale
    renders the year in the Buddhist era and the month with Thai labels.
    """
    if not value:
        return ""
    year = value.year + 543 if thai else value.year
    months = _STAMP_MONTHS_TH if thai else _STAMP_MONTHS_EN
    pattern = pattern.replace("yyyy", "%04d" % year)
    pattern = pattern.replace("yy", "%02d" % (year % 100))
    pattern = pattern.replace("MMM", months[value.month - 1])
    pattern = pattern.replace("MM", "%02d" % value.month)
    pattern = pattern.replace("dd", "%02d" % value.day)
    return pattern


def _stamp_font_dir():
    """Folder holding a Thai-capable font used to draw the stamp."""
    import odoo.modules.module as module

    path = module.get_module_path("od19_thai_font_support", display_warning=False)
    if path:
        fonts = os.path.join(path, "static", "src", "fonts")
        if os.path.isdir(fonts):
            return fonts
    return os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")


def _load_font(bold, size):
    from PIL import ImageFont

    folder = _stamp_font_dir()
    candidates = [
        os.path.join(folder, "Sarabun-Bold.ttf" if bold else "Sarabun-Regular.ttf"),
        os.path.join(folder, "tahoma%s.ttf" % ("bd" if bold else "")),
    ]
    for candidate in candidates:
        if os.path.isfile(candidate):
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def _render_stamp_png(values, signature_path, out_path):
    """Draw the CONFIRMED stamp as a tilted, transparent PNG.

    ``values`` holds the already formatted texts; ``signature_path`` is the
    optional filestore file of the signer's signature image.
    """
    from PIL import Image, ImageDraw

    scale = _STAMP_SCALE
    width, height = _STAMP_WIDTH * scale, _STAMP_HEIGHT * scale
    red = _STAMP_RED
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    font_title = _load_font(True, 18 * scale)
    font_label = _load_font(True, 10 * scale)
    font_value = _load_font(False, 11 * scale)
    font_name = _load_font(False, 12 * scale)

    def px(value):
        return int(round(value * scale))

    def hline(y, thickness=3, x0=0, x1=_STAMP_WIDTH):
        draw.rectangle((px(x0), px(y), px(x1), px(y + thickness)), fill=red)

    def vline(x, y0, y1, thickness=2):
        draw.rectangle((px(x), px(y0), px(x + thickness), px(y1)), fill=red)

    # Thick outer frame (rounded for a rubber-stamp feel).
    border = px(3)
    box = (border // 2, border // 2, width - border // 2, height - border // 2)
    try:
        draw.rounded_rectangle(box, radius=px(6), outline=red, width=border)
    except AttributeError:  # very old Pillow
        draw.rectangle(box, outline=red, width=border)

    draw.text((px(_STAMP_WIDTH / 2.0), px(14)), "CONFIRMED",
              font=font_title, fill=red, anchor="mm")

    hline(28)
    vline(84, 30, 78)
    hline(79)
    hline(97)
    hline(115)
    hline(133)

    label_right, value_left = 82, 88

    def row(y0, y1, label, value):
        middle = (y0 + y1) / 2.0
        draw.text((px(label_right), px(middle)), label,
                  font=font_label, fill=red, anchor="rm")
        draw.text((px(value_left), px(middle)), value,
                  font=font_value, fill=red, anchor="lm")

    # SIGN row: the signature image when available, otherwise the signer name.
    sign_middle = (30 + 78) / 2.0
    draw.text((px(label_right), px(sign_middle)), "SIGN",
              font=font_label, fill=red, anchor="rm")
    pasted = False
    if signature_path and os.path.isfile(signature_path):
        try:
            with Image.open(signature_path) as stream:
                signature = stream.convert("RGBA")
            box_w, box_h = px(210 - 90), px(78 - 32)
            signature.thumbnail((box_w, box_h))
            image.alpha_composite(
                signature,
                (px(90) + (box_w - signature.width) // 2,
                 px(32) + (box_h - signature.height) // 2),
            )
            pasted = True
        except Exception:
            pasted = False
    if not pasted and values.get("sign_name"):
        draw.text((px((90 + 210) / 2.0), px(sign_middle)), values["sign_name"],
                  font=font_name, fill=red, anchor="mm")

    row(80, 96, "DATE", values.get("date", ""))
    row(98, 114, "DELIVERY ON", values.get("delivery", ""))
    row(116, 132, "JOB", values.get("job", ""))
    row(134, 150, "CODE", values.get("code", ""))

    resample = getattr(getattr(Image, "Resampling", Image), "BICUBIC")
    image = image.rotate(_STAMP_ANGLE, resample=resample, expand=True,
                         fillcolor=(0, 0, 0, 0))
    image.save(out_path, "PNG")


class SaleQuotationStampForm(models.TransientModel):
    _name = "sale.quotation.stamp.form"
    _description = "Quotation Form (with Stamp)"
    _inherit = "od19.jasper.report"

    name = fields.Char(default="Quotation Form (with Stamp)")
    jasper_file = fields.Char(default=lambda self: self.get_jasper_file(__file__))
    p_language = fields.Selection(
        [("thai", "Thai"), ("english", "English")],
        string="Language",
        default="thai",
        required=True,
    )
    date_type = fields.Selection(
        [("AD", "AD"), ("BE", "BE")],
        string="Date Type",
        default="AD",
        required=True,
        help="AD = คริสตศักราช\nBE = พุทธศักราช",
    )
    date_format = fields.Selection(
        [(value, value) for value in DATE_FORMATS],
        string="Date Format",
        default="dd-MM-yyyy",
        required=True,
    )
    p_EName = fields.Boolean(
        string="Show Employee Name",
        default=True,
        help="พิมพ์ชื่อผู้จัดทำ / ผู้ตรวจสอบ / ผู้อนุมัติ ในช่องลงนาม",
    )
    p_ESignature = fields.Boolean(
        string="Show Signature",
        default=True,
        help="พิมพ์รูปลายเซ็นพนักงานในช่องลงนาม",
    )

    def _legacy_active_ids(self):
        ids = self.env.context.get("active_ids") or []
        if not ids:
            raise UserError(_("No document selected."))
        return ids

    def get_partner_ids_for_send_by_email(self):
        orders = self.env["sale.order"].browse(self.env.context.get("active_ids", []))
        return orders.mapped("partner_id")

    # ------------------------------------------------------------- stamp image
    def _stamp_employee(self, order):
        if not order.confirmed_by_id:
            return self.env["hr.employee"]
        return self.env["hr.employee"].search(
            [("user_id", "=", order.confirmed_by_id.id)], limit=1
        )

    def _stamp_signature_path(self, order):
        employee = self._stamp_employee(order)
        if not employee:
            return ""
        attachment = self.env["ir.attachment"].search(
            [
                ("res_model", "=", "hr.employee"),
                ("res_field", "=", "signature"),
                ("res_id", "=", employee.id),
            ],
            limit=1,
        )
        if not attachment or not attachment.store_fname:
            return ""
        return self._legacy_filestore_path() + attachment.store_fname

    def _write_stamp_images(self, stamp_dir):
        """Render one tilted stamp PNG per selected order that carries a stamp."""
        orders = self.env["sale.order"].browse(self._legacy_active_ids())
        thai = self.date_type == "BE"
        pattern = str(self.date_format or "dd-MM-yyyy")
        for order in orders:
            if not order.stamp_date:
                continue
            values = {
                "sign_name": self._stamp_employee(order).name or "",
                "date": _format_stamp_date(order.stamp_date, pattern, thai),
                "delivery": _format_stamp_date(order.commitment_date, pattern, thai),
                "job": order.od19_project_id.job_no or "",
                "code": order.stamp_code or "",
            }
            _render_stamp_png(
                values,
                self._stamp_signature_path(order),
                os.path.join(stamp_dir, "stamp_%s.png" % order.id),
            )

    def show_report(self, report_name=False, email_subject=False, email_document_number=False):
        stamp_dir = tempfile.mkdtemp(prefix="od19_stamp_")
        try:
            self._write_stamp_images(stamp_dir)
            extra = {"od19_stamp_dir": stamp_dir}
            return super(
                SaleQuotationStampForm, self.with_context(**extra)
            ).show_report(report_name, email_subject, email_document_number)
        finally:
            shutil.rmtree(stamp_dir, ignore_errors=True)

    def get_parameters(self):
        ids = self._legacy_active_ids()
        orders = self.env["sale.order"].browse(ids)
        self.name = self.get_file_name(ids, "sale.order", "Quotation with Stamp Report")
        stamp_dir = (self.env.context.get("od19_stamp_dir") or "").replace("\\", "/")
        return dict(
            self.get_common_parameters(),
            p_Where="WHERE so.id in (%s)" % ", ".join(str(i) for i in ids),
            p_Company_No=str(orders[:1].company_id.id or self.env.company.id),
            p_ISO=self.iso_no or "",
            p_Path=self._legacy_filestore_path(),
            p_EName=str(self.p_EName),
            p_ESignature=str(self.p_ESignature),
            p_StampDir=(stamp_dir + "/") if stamp_dir else "",
        )
