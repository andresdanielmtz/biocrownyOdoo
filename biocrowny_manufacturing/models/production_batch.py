# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ProductionBatch(models.Model):
    _name = 'biocrowny.production.batch'
    _description = 'Production Batch'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc'

    name = fields.Char(string='Batch Number', readonly=True, copy=False, default='New')
    
    formula_id = fields.Many2one(
        'biocrowny.product.formula',
        string='Product Formula',
        required=True,
        tracking=True
    )
    formula_category = fields.Selection(
        related='formula_id.category',
        string='Product Category',
        store=True
    )

    state = fields.Selection([
        ('planned', 'Planned'),
        ('in_progress', 'In Progress'),
        ('quality_check', 'Quality Check'),
        ('completed', 'Completed'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='planned', tracking=True)

    # Production details
    planned_quantity = fields.Float(string='Planned Quantity', required=True, digits=(12, 2))
    produced_quantity = fields.Float(string='Produced Quantity', digits=(12, 2), tracking=True)
    rejected_quantity = fields.Float(string='Rejected Quantity', digits=(12, 2))
    uom = fields.Selection([
        ('kg', 'Kilograms'),
        ('l', 'Liters'),
        ('units', 'Units'),
    ], string='Unit of Measure', required=True, default='l')
    yield_percentage = fields.Float(
        string='Yield (%)',
        compute='_compute_yield',
        store=True,
        digits=(6, 2)
    )

    # Scheduling
    planned_start = fields.Datetime(string='Planned Start', required=True)
    planned_end = fields.Datetime(string='Planned End')
    actual_start = fields.Datetime(string='Actual Start', tracking=True)
    actual_end = fields.Datetime(string='Actual End', tracking=True)
    duration_hours = fields.Float(
        string='Duration (Hours)',
        compute='_compute_duration',
        store=True,
        digits=(8, 2)
    )

    # Personnel
    supervisor_id = fields.Many2one('res.users', string='Supervisor', tracking=True)
    operator_notes = fields.Text(string='Operator Notes')

    # Cost
    production_cost = fields.Float(string='Total Production Cost', digits=(12, 2))
    cost_per_unit = fields.Float(
        string='Cost per Unit',
        compute='_compute_cost_per_unit',
        store=True,
        digits=(12, 4)
    )

    # Quality
    quality_check_ids = fields.One2many(
        'biocrowny.quality.control', 'batch_id',
        string='Quality Checks'
    )
    quality_status = fields.Selection([
        ('pending', 'Pending'),
        ('passed', 'Passed'),
        ('failed', 'Failed'),
    ], string='Quality Status', default='pending', tracking=True)

    # Shipment tracking
    shipment_line_ids = fields.One2many(
        'biocrowny.shipment.line', 'batch_id',
        string='Shipment Lines'
    )
    shipped_quantity = fields.Float(
        string='Shipped Quantity',
        compute='_compute_shipped_quantity',
        store=True,
        digits=(12, 2)
    )

    # Timestamps
    registered_at = fields.Datetime(
        string='Registered At',
        default=fields.Datetime.now,
        readonly=True,
        help='Exact date and time this batch was registered in the system'
    )

    _name_unique = models.Constraint(
        'UNIQUE(name)',
        'Batch number must be unique!',
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'biocrowny.production.batch'
                ) or 'New'
        return super().create(vals_list)

    @api.depends('planned_quantity', 'produced_quantity')
    def _compute_yield(self):
        for record in self:
            if record.planned_quantity > 0:
                record.yield_percentage = (record.produced_quantity / record.planned_quantity) * 100
            else:
                record.yield_percentage = 0.0

    @api.depends('actual_start', 'actual_end')
    def _compute_duration(self):
        for record in self:
            if record.actual_start and record.actual_end:
                delta = record.actual_end - record.actual_start
                record.duration_hours = delta.total_seconds() / 3600
            else:
                record.duration_hours = 0.0

    @api.depends('production_cost', 'produced_quantity')
    def _compute_cost_per_unit(self):
        for record in self:
            if record.produced_quantity > 0:
                record.cost_per_unit = record.production_cost / record.produced_quantity
            else:
                record.cost_per_unit = 0.0

    @api.depends('shipment_line_ids.quantity')
    def _compute_shipped_quantity(self):
        for record in self:
            record.shipped_quantity = sum(record.shipment_line_ids.mapped('quantity'))

    def action_start_production(self):
        self.write({
            'state': 'in_progress',
            'actual_start': fields.Datetime.now(),
        })

    def action_send_to_qc(self):
        self.write({'state': 'quality_check'})

    def action_complete(self):
        self.write({
            'state': 'completed',
            'actual_end': fields.Datetime.now(),
        })
        # Update formula's last produced date
        for record in self:
            record.formula_id.write({'last_produced_date': fields.Datetime.now()})

    def action_reject(self):
        self.write({'state': 'rejected'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})
