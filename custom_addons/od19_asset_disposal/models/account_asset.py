# Copyright 2026 OD19
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

import logging

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)


class AccountAsset(models.Model):
    _inherit = ["account.asset", "od19.validation.mixin"]

    state = fields.Selection(
        selection_add=[("disposed", "Disposed")],
        ondelete={"disposed": "set open"},
        help="When an asset is disposed, the status goes in 'Disposed' "
        "and a disposal journal entry is generated.",
    )

    od19_additional_bill_ids = fields.Many2many(
        comodel_name="account.move",
        relation="od19_asset_additional_bill_rel",
        column1="asset_id",
        column2="move_id",
        string="Additional Documents",
        help="Additional Document",
        check_company=True,
    )
    od19_supporting_move_ids = fields.Many2many(
        comodel_name="account.move",
        relation="od19_asset_supporting_move_rel",
        column1="asset_id",
        column2="move_id",
        string="Supporting Documents",
        help="Supporting Document",
        check_company=True,
    )
    od19_disposal_date = fields.Date(
        string="Disposal Date",
        help="Disposal Date",
        readonly=True,
        copy=False,
    )
    od19_disposal_reason = fields.Text(
        string="Disposal Reason",
        help="Disposal Reason",
        copy=False,
    )
    od19_disposal_move_id = fields.Many2one(
        comodel_name="account.move",
        string="Disposal Journal Entry",
        readonly=True,
        copy=False,
        check_company=True,
        help="Journal entry generated when the asset was disposed.",
    )

    # ------------------------------------------------------------------
    # Linked documents (multi-bill support)
    # ------------------------------------------------------------------
    def _od19_get_source_moves(self):
        """Return the move(s) that created this asset.

        OCA creates the asset from a purchase bill and links the bill to the
        'create' type depreciation line. This is the primary source document.
        """
        self.ensure_one()
        return self.depreciation_line_ids.filtered(
            lambda line: line.type == "create"
        ).mapped("move_id")

    @api.constrains("od19_additional_bill_ids")
    def _od19_check_bill_reference_consistency(self):
        """The primary bill that created the asset cannot be listed again
        among the additional documents."""
        for asset in self:
            duplicate = asset._od19_get_source_moves() & asset.od19_additional_bill_ids
            if duplicate:
                raise ValidationError(
                    self.env._(
                        "The primary document that created the asset (%s) "
                        "cannot be selected again as an additional document.",
                        ", ".join(duplicate.mapped("display_name")),
                    )
                )

    def _od19_open_moves(self, moves, name):
        """Return a standard act_window: one document opens its form,
        several documents open a list, none shows a notification."""
        self.ensure_one()
        if not moves:
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "type": "warning",
                    "title": self.env._("No Document"),
                    "message": self.env._(
                        "No document is linked to this asset."
                    ),
                    "sticky": False,
                },
            }
        action = {
            "type": "ir.actions.act_window",
            "name": name,
            "res_model": "account.move",
            "view_mode": "list,form",
            "domain": [("id", "in", moves.ids)],
            "target": "current",
        }
        if len(moves) == 1:
            action.update({"view_mode": "form", "res_id": moves.id})
        return action

    def action_open_additional_bills(self):
        self.ensure_one()
        return self._od19_open_moves(
            self.od19_additional_bill_ids, self.env._("Additional Documents")
        )

    def action_open_supporting_documents(self):
        self.ensure_one()
        return self._od19_open_moves(
            self.od19_supporting_move_ids, self.env._("Supporting Documents")
        )

    # ------------------------------------------------------------------
    # Merge several bills into one asset
    # ------------------------------------------------------------------
    def _od19_check_can_merge(self, line):
        """Raise a clear error if this asset cannot absorb another bill."""
        self.ensure_one()
        if self.state not in ("draft", "open"):
            raise UserError(
                self.env._(
                    "Asset '%s' is in state '%s' and cannot receive the value "
                    "of another bill.",
                    self.display_name,
                    dict(self._fields["state"].selection).get(self.state, self.state),
                )
            )
        if self.company_id != line.company_id:
            raise UserError(
                self.env._(
                    "The bill line and the target asset '%s' must belong to "
                    "the same company.",
                    self.display_name,
                )
            )
        posted = self.depreciation_line_ids.filtered(
            lambda dl: dl.type in ("depreciate", "remove")
            and dl.move_id
            and dl.move_id.state == "posted"
        )
        if posted:
            raise UserError(
                self.env._(
                    "Asset '%s' already has posted depreciation entries, so it "
                    "cannot absorb the value of another bill.\n"
                    "Reverse the depreciation first, or create a separate asset.",
                    self.display_name,
                )
            )

    def _od19_sync_first_line(self):
        """Keep the 'create' asset line amount in sync with depreciation_base."""
        self.ensure_one()
        create_line = self.depreciation_line_ids.filtered(
            lambda dl: dl.type == "create"
        )
        if create_line:
            create_line.write({"amount": self.depreciation_base})

    def _od19_merge_purchase_value(self, amount, move):
        """Add ``amount`` to the purchase value of this asset and register the
        bill as an additional document."""
        self.ensure_one()
        new_value = self.purchase_value + amount
        self.with_context(asset_validate_from_write=True).write(
            {"purchase_value": new_value}
        )
        self._od19_sync_first_line()
        if self.state == "open":
            self.compute_depreciation_board()
        if move and move not in self.od19_additional_bill_ids:
            self.od19_additional_bill_ids = [(4, move.id)]

    def _od19_unmerge_purchase_value(self, amount, move):
        """Revert :meth:`_od19_merge_purchase_value` (used when the bill is
        reset to draft)."""
        self.ensure_one()
        new_value = self.purchase_value - amount
        self.with_context(asset_validate_from_write=True).write(
            {"purchase_value": new_value}
        )
        self._od19_sync_first_line()
        if self.state == "open":
            self.compute_depreciation_board()
        if move and move in self.od19_additional_bill_ids:
            self.od19_additional_bill_ids = [(3, move.id)]

    # ------------------------------------------------------------------
    # Disposal workflow
    # ------------------------------------------------------------------
    def _od19_gate_specs(self):
        """Required data enforced before an asset can be disposed.

        A disposal cannot be recorded without a reason, otherwise the disposal
        journal entry would be posted with no auditable justification. The
        message answers What / Where / What-to-do.
        """
        section = self.env._("Disposal")
        fields_required = ["od19_disposal_reason"]
        section_map = {field_name: section for field_name in fields_required}
        fix_map = {
            "od19_disposal_reason": self.env._(
                "enter the reason for disposing this asset"
            )
        }
        return {"dispose": (fields_required, section_map, fix_map)}

    def _od19_gate(self, stage, action_label):
        self.ensure_one()
        fields_required, section_map, fix_map = self._od19_gate_specs()[stage]
        self._od19_require(
            fields_required,
            action_label,
            section_map=section_map,
            fix_map=fix_map,
        )

    def action_dispose(self):
        """Dispose the asset.

        Step 1: cancel all draft depreciation moves for this asset.
        Step 2: create a disposal journal entry
                (debit accumulated depreciation, credit asset cost,
                debit asset disposal / residual value account).
        Step 3: set asset state to 'disposed'.
        Step 4: set disposal_date.
        """
        self.ensure_one()
        if self.state not in ("open", "close"):
            state_label = dict(self._fields["state"].selection).get(
                self.state, self.state
            )
            raise UserError(
                self.env._(
                    "Cannot dispose this asset because it is in the "
                    "'%(state)s' state. Only assets in the 'Running' or "
                    "'Close' state can be disposed, so move the asset to a "
                    "disposable state and try again.",
                    state=state_label,
                )
            )
        self._od19_gate("dispose", self.env._("dispose this asset"))

        # Step 1: cancel draft depreciation moves
        draft_moves = self._od19_get_draft_depreciation_moves()
        if draft_moves:
            draft_moves.button_cancel()

        # Step 2: create disposal journal entry
        disposal_move = self._od19_create_disposal_move()

        # Step 3 & 4: set state and disposal date
        self.write(
            {
                "state": "disposed",
                "od19_disposal_date": fields.Date.today(),
                "od19_disposal_move_id": disposal_move.id,
            }
        )

        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Disposal Journal Entry"),
            "res_model": "account.move",
            "res_id": disposal_move.id,
            "view_mode": "form",
            "target": "current",
        }

    def _od19_get_draft_depreciation_moves(self):
        """Return all draft depreciation moves linked to this asset."""
        self.ensure_one()
        dep_lines = self.depreciation_line_ids.filtered(
            lambda l: l.type == "depreciate" and l.move_id
        )
        moves = dep_lines.mapped("move_id").filtered(
            lambda m: m.state == "draft"
        )
        return moves

    def _od19_create_disposal_move(self):
        """Create and post the disposal journal entry.

        The entry is balanced as follows:

        * Debit  accumulated depreciation account = value_depreciated
        * Credit asset cost account                = depreciation_base
        * Debit  asset disposal / residual account = value_residual

        value_residual = depreciation_base - value_depreciated, so the
        total debit equals the total credit.
        """
        self.ensure_one()
        profile = self.profile_id
        company = self.company_id
        currency = company.currency_id

        if not profile.account_residual_value_id:
            raise UserError(
                self.env._(
                    "Please configure the Residual Value Account on the "
                    "asset profile '%s' before disposing the asset."
                )
                % profile.name
            )

        depreciated = self.value_depreciated
        residual = self.value_residual
        asset_cost = self.depreciation_base

        ctx = dict(
            self.env.context,
            allow_asset=True,
            check_move_validity=False,
        )
        move_vals = {
            "date": fields.Date.today(),
            "ref": self.env._("Disposal of %s", self.display_name),
            "journal_id": profile.journal_id.id,
            "company_id": company.id,
        }
        move = self.env["account.move"].with_context(**ctx).create(move_vals)

        move_lines = []
        # Debit accumulated depreciation
        if not currency.is_zero(depreciated):
            move_lines.append(
                (
                    0,
                    0,
                    {
                        "name": self.env._(
                            "Accumulated Depreciation - %s", self.name
                        ),
                        "account_id": profile.account_depreciation_id.id,
                        "debit": depreciated,
                        "credit": 0.0,
                        "asset_id": self.id,
                        "asset_profile_id": False,
                        "partner_id": self.partner_id.id or False,
                    },
                )
            )
        # Credit asset cost
        if not currency.is_zero(asset_cost):
            move_lines.append(
                (
                    0,
                    0,
                    {
                        "name": self.env._("Asset Cost - %s", self.name),
                        "account_id": profile.account_asset_id.id,
                        "debit": 0.0,
                        "credit": asset_cost,
                        "asset_id": self.id,
                        "asset_profile_id": False,
                        "partner_id": self.partner_id.id or False,
                    },
                )
            )
        # Debit disposal / residual value account (balancing amount)
        if not currency.is_zero(residual):
            move_lines.append(
                (
                    0,
                    0,
                    {
                        "name": self.env._("Asset Disposal - %s", self.name),
                        "account_id": profile.account_residual_value_id.id,
                        "debit": residual,
                        "credit": 0.0,
                        "asset_id": self.id,
                        "asset_profile_id": False,
                        "partner_id": self.partner_id.id or False,
                    },
                )
            )

        move.with_context(**ctx).write({"line_ids": move_lines})
        move.action_post()
        return move

    # ------------------------------------------------------------------
    # Disposal revert
    # ------------------------------------------------------------------
    def action_revert_disposal(self):
        """Revert the disposal of the asset.

        Only available when state = 'disposed'. Reverses the disposal
        journal entry, sets the asset state back to 'open' and clears
        the disposal date.
        """
        self.ensure_one()
        if self.state != "disposed":
            raise UserError(
                self.env._("You can only revert assets that are disposed.")
            )
        if not self.od19_disposal_move_id:
            raise UserError(
                self.env._("No disposal journal entry found to reverse.")
            )

        # Reverse the disposal move (this also cancels the original move).
        # allow_asset=True is required so that the reverse move lines can
        # keep the asset_id set without raising the OCA protection error.
        reversal_move = self.od19_disposal_move_id.with_context(
            allow_asset=True
        )._reverse_moves(
            default_values_list=[
                {
                    "date": fields.Date.today(),
                    "ref": self.env._(
                        "Reversal of %s", self.od19_disposal_move_id.ref
                    ),
                }
            ],
            cancel=True,
        )

        # Clear disposal info and reopen the asset
        self.write(
            {
                "state": "open",
                "od19_disposal_date": False,
                "od19_disposal_move_id": False,
            }
        )

        res_id = reversal_move.id if reversal_move else False
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Disposal Reversal Journal Entry"),
            "res_model": "account.move",
            "res_id": res_id,
            "view_mode": "form",
            "target": "current",
        }

    # ------------------------------------------------------------------
    # Safe depreciation cron
    # ------------------------------------------------------------------
    @api.model
    def od19_safe_depreciation(self):
        """Monthly cron: compute depreciation for every open asset.

        Each asset is processed inside its own savepoint so that a
        failure on one asset does not prevent the others from being
        computed. Errors are logged and the cron continues.
        """
        assets = self.search(
            [("state", "=", "open"), ("active", "=", True)]
        )
        today = fields.Date.today()
        for asset in assets:
            try:
                with self.env.cr.savepoint():
                    asset.compute_depreciation_board()
                    asset._compute_entries(today)
            except Exception:
                _logger.exception(
                    "Safe depreciation failed for asset '%s' (id=%s).",
                    asset.display_name,
                    asset.id,
                )
        return True
