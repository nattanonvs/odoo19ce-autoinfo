from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

# Bookings in these states no longer hold the room.
RELEASED_STATES = ("cancelled",)

# How far ahead a room can be reserved.
BOOKING_HORIZON_MONTHS = 6


class MeetingRoomBooking(models.Model):
    """A single reservation of a meeting room.

    The workflow is intentionally short: a booking is confirmed as soon as it is
    created, so a user only has to pick a room, a time slot and save.
    """

    _name = "od19.meeting.room.booking"
    _description = "Meeting Room Booking"
    _inherit = ["mail.thread", "mail.activity.mixin", "od19.validation.mixin"]
    _order = "start_datetime desc, id desc"
    _check_company_auto = True

    reference = fields.Char(
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _("New"),
    )
    name = fields.Char(string="Meeting Topic", required=True, tracking=True)
    room_id = fields.Many2one(
        comodel_name="od19.meeting.room",
        string="Meeting Room",
        required=True,
        tracking=True,
        index=True,
    )
    organizer_id = fields.Many2one(
        comodel_name="res.users",
        string="Organizer",
        required=True,
        default=lambda self: self.env.user,
        tracking=True,
        index=True,
    )
    participant_count = fields.Integer(string="Attendees", default=2, tracking=True)
    start_datetime = fields.Datetime(
        string="Start", required=True, tracking=True, index=True
    )
    end_datetime = fields.Datetime(
        string="End", required=True, tracking=True, index=True
    )
    duration_hours = fields.Float(
        string="Duration (hours)", compute="_compute_duration_hours"
    )
    purpose = fields.Text(string="Agenda")
    attendee_summary = fields.Text(string="Attendee List")
    equipment_request = fields.Text(string="Equipment Needed")
    state = fields.Selection(
        selection=[
            ("booked", "Booked"),
            ("in_use", "In Use"),
            ("done", "Done"),
            ("cancelled", "Cancelled"),
        ],
        string="Status",
        default="booked",
        required=True,
        tracking=True,
        copy=False,
        index=True,
    )
    company_id = fields.Many2one(
        comodel_name="res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )

    _end_after_start = models.Constraint(
        "CHECK(end_datetime > start_datetime)",
        "The end time must be after the start time.",
    )

    # ------------------------------------------------------------------
    # Compute
    # ------------------------------------------------------------------
    @api.depends("start_datetime", "end_datetime")
    def _compute_duration_hours(self):
        for booking in self:
            if booking.start_datetime and booking.end_datetime:
                delta = booking.end_datetime - booking.start_datetime
                booking.duration_hours = delta.total_seconds() / 3600.0
            else:
                booking.duration_hours = 0.0

    # ------------------------------------------------------------------
    # Constraints
    # ------------------------------------------------------------------
    @api.model
    def _od19_check_period(self, start_datetime, end_datetime):
        """Reject an inverted period in Python.

        The same rule is enforced by a SQL CHECK constraint, but that one fires
        after the row has been sent to Postgres and surfaces a raw database
        error instead of a readable message, so validate before writing.
        """
        start = fields.Datetime.to_datetime(start_datetime)
        end = fields.Datetime.to_datetime(end_datetime)
        if start and end and end <= start:
            raise ValidationError(_("The end time must be after the start time."))

    @api.constrains("start_datetime", "end_datetime")
    def _check_period(self):
        for booking in self:
            self._od19_check_period(booking.start_datetime, booking.end_datetime)

    @api.model
    def _od19_check_horizon(self, start_datetime):
        """Reject a booking that reaches past the reservation horizon.

        Called before the row is written for the same reason as the overlap
        guard: the portal swallows the exception to show the message inline,
        and the row must not survive that.
        """
        start = fields.Datetime.to_datetime(start_datetime)
        if not start:
            return
        horizon = fields.Datetime.now() + relativedelta(
            months=BOOKING_HORIZON_MONTHS
        )
        if start > horizon:
            raise ValidationError(
                _(
                    "Meeting rooms can only be booked up to %(months)s months ahead.",
                    months=BOOKING_HORIZON_MONTHS,
                )
            )

    @api.constrains("start_datetime")
    def _check_horizon(self):
        for booking in self:
            self._od19_check_horizon(booking.start_datetime)

    @api.model
    def _od19_check_overlap(
        self, room_id, start_datetime, end_datetime, exclude_id=None
    ):
        """Reject a slot that already holds the room.

        This runs *before* the row reaches the database. The ``@api.constrains``
        guard below only fires after the INSERT (see ``BaseModel._create``), so a
        caller that swallows the exception - the website portal does exactly
        that to show a friendly message - would otherwise leave the duplicate
        booking behind and make it appear twice on the calendar.
        """
        if not (room_id and start_datetime and end_datetime):
            return
        # Callers pass either an id (``create``/``write`` payload) or a record
        # (a stored value on an existing booking); a domain value must be
        # normalized to an id, otherwise the ORM logs a warning.
        room_id = room_id.id if hasattr(room_id, "id") else room_id
        domain = [
            ("room_id", "=", room_id),
            ("state", "not in", RELEASED_STATES),
            ("start_datetime", "<", end_datetime),
            ("end_datetime", ">", start_datetime),
        ]
        if exclude_id:
            domain.append(("id", "!=", exclude_id))
        if self.search_count(domain):
            room = self.env["od19.meeting.room"].browse(room_id)
            raise ValidationError(
                _(
                    "Meeting room %(room)s is already booked during the selected time.",
                    room=room.display_name,
                )
            )

    @api.constrains("room_id", "start_datetime", "end_datetime", "state")
    def _check_overlapping_booking(self):
        """Safety net for rows written through another code path (e.g. RPC)."""
        for booking in self:
            if booking.state in RELEASED_STATES:
                continue
            self._od19_check_overlap(
                booking.room_id,
                booking.start_datetime,
                booking.end_datetime,
                exclude_id=booking.id,
            )

    @api.constrains("participant_count", "room_id")
    def _check_capacity(self):
        for booking in self:
            if (
                booking.room_id
                and booking.participant_count
                and booking.room_id.capacity
                and booking.participant_count > booking.room_id.capacity
            ):
                raise ValidationError(
                    _(
                        "The attendee count exceeds the room capacity (%(capacity)s).",
                        capacity=booking.room_id.capacity,
                    )
                )

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._od19_check_period(
                vals.get("start_datetime"), vals.get("end_datetime")
            )
            self._od19_check_horizon(vals.get("start_datetime"))
            if vals.get("state", "booked") not in RELEASED_STATES:
                self._od19_check_overlap(
                    vals.get("room_id"),
                    vals.get("start_datetime"),
                    vals.get("end_datetime"),
                )
            if vals.get("reference", _("New")) == _("New"):
                vals["reference"] = (
                    self.env["ir.sequence"].next_by_code("od19.meeting.room.booking")
                    or _("New")
                )
            vals.setdefault("state", "booked")
        return super().create(vals_list)

    def write(self, vals):
        if "start_datetime" in vals or "end_datetime" in vals:
            for booking in self:
                start = vals.get("start_datetime") or booking.start_datetime
                self._od19_check_period(
                    start, vals.get("end_datetime") or booking.end_datetime
                )
                self._od19_check_horizon(start)
        if {"room_id", "start_datetime", "end_datetime", "state"} & set(vals):
            for booking in self:
                if vals.get("state", booking.state) in RELEASED_STATES:
                    continue
                self._od19_check_overlap(
                    vals.get("room_id") or booking.room_id,
                    vals.get("start_datetime") or booking.start_datetime,
                    vals.get("end_datetime") or booking.end_datetime,
                    exclude_id=booking.id,
                )
        return super().write(vals)

    # ------------------------------------------------------------------
    # OD19 validation gates (server-side; cannot be bypassed via RPC/import)
    # ------------------------------------------------------------------
    def _od19_gate_specs(self):
        return {
            "start": (
                ["purpose"],
                {"purpose": _("Meeting Brief")},
                {"purpose": _("describe the meeting agenda")},
            ),
        }

    def _od19_gate(self, stage, action_label):
        self.ensure_one()
        fields_required, section_map, fix_map = self._od19_gate_specs()[stage]
        self._od19_require(
            fields_required,
            action_label,
            section_map=section_map,
            fix_map=fix_map,
        )

    # ------------------------------------------------------------------
    # State actions
    # ------------------------------------------------------------------
    def action_start_meeting(self):
        for booking in self:
            if booking.state != "booked":
                raise UserError(
                    _(
                        "Cannot start this meeting because the booking is in "
                        "'%(state)s' status. Only a booking that is still "
                        "'Booked' can be started."
                    )
                    % {"state": booking.state}
                )
            booking._od19_gate("start", _("start this meeting"))
            booking.write({"state": "in_use"})

    def action_complete(self):
        for booking in self:
            if booking.state != "in_use":
                raise UserError(
                    _(
                        "Cannot finish this meeting because the booking is in "
                        "'%(state)s' status. Only a meeting that is 'In Use' "
                        "can be finished."
                    )
                    % {"state": booking.state}
                )
            booking.write({"state": "done"})

    def action_cancel(self):
        for booking in self:
            if booking.state in ("done", "cancelled"):
                raise UserError(
                    _(
                        "Cannot cancel this booking because it is in '%(state)s' "
                        "status. Bookings that are 'Done' or 'Cancelled' cannot "
                        "be cancelled."
                    )
                    % {"state": booking.state}
                )
            booking.write({"state": "cancelled"})

    def action_reopen(self):
        """Put a cancelled or finished booking back into the booked state."""
        for booking in self:
            if booking.state not in ("done", "cancelled"):
                raise UserError(
                    _(
                        "Cannot reopen this booking because it is in '%(state)s' "
                        "status. Only bookings that are 'Done' or 'Cancelled' "
                        "can be reopened."
                    )
                    % {"state": booking.state}
                )
            booking.write({"state": "booked"})
