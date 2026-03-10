# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class Shipment(models.Model):
    _name = 'biocrowny.shipment'
    _description = 'Shipment'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'registered_at desc'

    name = fields.Char(string='Shipment Reference', readonly=True, copy=False, default='New')
    
    shipment_type = fields.Selection([
        ('outbound', 'Outbound (To Customer)'),
        ('inbound', 'Inbound (From Supplier)'),
        ('internal', 'Internal Transfer'),
        ('return', 'Return'),
    ], string='Shipment Type', required=True, default='outbound', tracking=True)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('packed', 'Packed'),
        ('shipped', 'Shipped'),
        ('in_transit', 'In Transit'),
        ('delivered', 'Delivered'),
        ('returned', 'Returned'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', tracking=True)

    # Customer / Supplier
    customer_id = fields.Many2one(
        'biocrowny.customer',
        string='Customer',
        tracking=True
    )
    supplier_id = fields.Many2one(
        'biocrowny.supplier',
        string='Supplier',
        tracking=True
    )

    # Shipment details
    line_ids = fields.One2many(
        'biocrowny.shipment.line', 'shipment_id',
        string='Shipment Lines'
    )
    total_quantity = fields.Float(
        string='Total Quantity',
        compute='_compute_totals',
        store=True,
        digits=(12, 2)
    )
    total_weight_kg = fields.Float(
        string='Total Weight (kg)',
        compute='_compute_totals',
        store=True,
        digits=(12, 3)
    )
    total_value = fields.Float(
        string='Total Value',
        compute='_compute_totals',
        store=True,
        digits=(12, 2)
    )
    line_count = fields.Integer(
        string='Number of Items',
        compute='_compute_totals',
        store=True
    )
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id
    )

    # Logistics
    carrier = fields.Char(string='Carrier / Shipping Company', tracking=True)
    tracking_number = fields.Char(string='Tracking Number', tracking=True)
    vehicle_plate = fields.Char(string='Vehicle Plate Number')
    driver_name = fields.Char(string='Driver Name')
    driver_phone = fields.Char(string='Driver Phone')

    # Addresses
    origin_address = fields.Text(string='Origin Address')
    destination_address = fields.Text(string='Destination Address')
    
    # Scheduling
    scheduled_date = fields.Datetime(string='Scheduled Date', tracking=True)
    shipped_date = fields.Datetime(string='Shipped Date', tracking=True)
    delivered_date = fields.Datetime(string='Delivered Date', tracking=True)
    
    # Transit time
    transit_days = fields.Float(
        string='Transit Time (Days)',
        compute='_compute_transit_days',
        store=True,
        digits=(6, 1)
    )

    # Notes
    notes = fields.Text(string='Internal Notes')
    delivery_instructions = fields.Text(string='Delivery Instructions')
    
    # Documents
    bill_of_lading = fields.Binary(string='Bill of Lading')
    bill_of_lading_filename = fields.Char(string='BoL Filename')
    packing_list = fields.Binary(string='Packing List')
    packing_list_filename = fields.Char(string='Packing List Filename')

    # Registration tracking
    registered_at = fields.Datetime(
        string='Registered At',
        default=fields.Datetime.now,
        readonly=True,
        help='Exact date and time this shipment was registered in the system'
    )
    registered_by = fields.Many2one(
        'res.users',
        string='Registered By',
        default=lambda self: self.env.user,
        readonly=True
    )
    last_status_update = fields.Datetime(
        string='Last Status Update',
        default=fields.Datetime.now,
        tracking=True
    )
    confirmed_at = fields.Datetime(string='Confirmed At', readonly=True)
    packed_at = fields.Datetime(string='Packed At', readonly=True)

    # Priority
    priority = fields.Selection([
        ('0', 'Normal'),
        ('1', 'Low'),
        ('2', 'High'),
        ('3', 'Urgent'),
    ], string='Priority', default='0')

    _name_unique = models.Constraint(
        'UNIQUE(name)',
        'Shipment reference must be unique!',
    )
    _tracking_number_unique = models.Constraint(
        'UNIQUE(tracking_number)',
        'Tracking number must be unique!',
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'biocrowny.shipment'
                ) or 'New'
        return super().create(vals_list)

    @api.depends('line_ids.quantity', 'line_ids.weight_kg', 'line_ids.value')
    def _compute_totals(self):
        for record in self:
            record.total_quantity = sum(record.line_ids.mapped('quantity'))
            record.total_weight_kg = sum(record.line_ids.mapped('weight_kg'))
            record.total_value = sum(record.line_ids.mapped('value'))
            record.line_count = len(record.line_ids)

    @api.depends('shipped_date', 'delivered_date')
    def _compute_transit_days(self):
        for record in self:
            if record.shipped_date and record.delivered_date:
                delta = record.delivered_date - record.shipped_date
                record.transit_days = delta.total_seconds() / 86400
            else:
                record.transit_days = 0.0

    def _update_status_timestamp(self, vals):
        """Update last_status_update when state changes."""
        if 'state' in vals:
            vals['last_status_update'] = fields.Datetime.now()

    def write(self, vals):
        self._update_status_timestamp(vals)
        return super().write(vals)

    def action_confirm(self):
        self.write({
            'state': 'confirmed',
            'confirmed_at': fields.Datetime.now(),
        })

    def action_pack(self):
        self.write({
            'state': 'packed',
            'packed_at': fields.Datetime.now(),
        })

    def action_ship(self):
        self.write({
            'state': 'shipped',
            'shipped_date': fields.Datetime.now(),
        })

    def action_in_transit(self):
        self.write({'state': 'in_transit'})

    def action_deliver(self):
        self.write({
            'state': 'delivered',
            'delivered_date': fields.Datetime.now(),
        })

    def action_return(self):
        self.write({'state': 'returned'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_reset_draft(self):
        self.write({
            'state': 'draft',
            'confirmed_at': False,
            'packed_at': False,
            'shipped_date': False,
            'delivered_date': False,
        })


class ShipmentLine(models.Model):
    _name = 'biocrowny.shipment.line'
    _description = 'Shipment Line'
    _order = 'sequence asc'

    sequence = fields.Integer(string='Sequence', default=10)
    shipment_id = fields.Many2one(
        'biocrowny.shipment',
        string='Shipment',
        required=True,
        ondelete='cascade'
    )
    formula_id = fields.Many2one(
        'biocrowny.product.formula',
        string='Product',
        required=True
    )
    batch_id = fields.Many2one(
        'biocrowny.production.batch',
        string='Production Batch',
    )
    
    quantity = fields.Float(string='Quantity', required=True, digits=(12, 2))
    uom = fields.Selection([
        ('units', 'Units'),
        ('boxes', 'Boxes'),
        ('pallets', 'Pallets'),
        ('kg', 'Kilograms'),
        ('l', 'Liters'),
    ], string='Unit of Measure', required=True, default='units')
    
    weight_kg = fields.Float(string='Weight (kg)', digits=(12, 3))
    unit_price = fields.Float(string='Unit Price', digits=(12, 2))
    value = fields.Float(
        string='Line Value',
        compute='_compute_value',
        store=True,
        digits=(12, 2)
    )

    lot_number = fields.Char(string='Lot Number')
    expiry_date = fields.Date(string='Expiry Date')
    notes = fields.Char(string='Notes')

    @api.depends('quantity', 'unit_price')
    def _compute_value(self):
        for line in self:
            line.value = line.quantity * line.unit_price
