# -*- coding: utf-8 -*-
from odoo import models, fields, api


class QualityControl(models.Model):
    _name = 'biocrowny.quality.control'
    _description = 'Quality Control Check'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'check_date desc'

    name = fields.Char(string='QC Reference', readonly=True, copy=False, default='New')
    
    batch_id = fields.Many2one(
        'biocrowny.production.batch',
        string='Production Batch',
        required=True,
        tracking=True
    )
    formula_id = fields.Many2one(
        related='batch_id.formula_id',
        string='Product Formula',
        store=True
    )

    state = fields.Selection([
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('passed', 'Passed'),
        ('failed', 'Failed'),
        ('recheck', 'Re-Check Required'),
    ], string='Status', default='pending', tracking=True)

    check_type = fields.Selection([
        ('visual', 'Visual Inspection'),
        ('ph_test', 'pH Test'),
        ('viscosity', 'Viscosity Test'),
        ('concentration', 'Concentration Test'),
        ('microbial', 'Microbial Test'),
        ('stability', 'Stability Test'),
        ('fragrance', 'Fragrance Check'),
        ('color', 'Color Check'),
        ('packaging', 'Packaging Inspection'),
        ('label', 'Label Verification'),
        ('full', 'Full QC Suite'),
    ], string='Check Type', required=True, tracking=True)

    # Results
    check_date = fields.Datetime(string='Check Date', default=fields.Datetime.now)
    inspector_id = fields.Many2one('res.users', string='Inspector', default=lambda self: self.env.user)
    
    ph_value = fields.Float(string='pH Value', digits=(4, 2))
    ph_expected = fields.Float(string='Expected pH', digits=(4, 2))
    ph_tolerance = fields.Float(string='pH Tolerance (±)', digits=(4, 2), default=0.5)
    ph_pass = fields.Boolean(string='pH Pass', compute='_compute_ph_pass', store=True)

    viscosity_value = fields.Float(string='Viscosity (cP)', digits=(10, 2))
    concentration_value = fields.Float(string='Concentration (%)', digits=(6, 2))
    
    appearance_ok = fields.Boolean(string='Appearance OK')
    color_ok = fields.Boolean(string='Color OK')
    fragrance_ok = fields.Boolean(string='Fragrance OK')
    packaging_ok = fields.Boolean(string='Packaging OK')
    label_ok = fields.Boolean(string='Label OK')
    
    overall_score = fields.Float(
        string='Overall Score (%)',
        compute='_compute_overall_score',
        store=True,
        digits=(5, 1)
    )

    # Notes
    observations = fields.Text(string='Observations')
    corrective_action = fields.Text(string='Corrective Action')
    
    # Attachments
    test_report = fields.Binary(string='Test Report')
    test_report_filename = fields.Char(string='Test Report Filename')

    # Timestamps
    registered_at = fields.Datetime(
        string='Registered At',
        default=fields.Datetime.now,
        readonly=True
    )

    _name_unique = models.Constraint(
        'UNIQUE(name)',
        'QC reference must be unique!',
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'biocrowny.quality.control'
                ) or 'New'
        return super().create(vals_list)

    @api.depends('ph_value', 'ph_expected', 'ph_tolerance')
    def _compute_ph_pass(self):
        for record in self:
            if record.ph_expected and record.ph_tolerance:
                record.ph_pass = abs(record.ph_value - record.ph_expected) <= record.ph_tolerance
            else:
                record.ph_pass = True

    @api.depends('appearance_ok', 'color_ok', 'fragrance_ok', 'packaging_ok', 'label_ok', 'ph_pass')
    def _compute_overall_score(self):
        for record in self:
            checks = [
                record.appearance_ok,
                record.color_ok,
                record.fragrance_ok,
                record.packaging_ok,
                record.label_ok,
                record.ph_pass,
            ]
            total = len(checks)
            passed = sum(1 for c in checks if c)
            record.overall_score = (passed / total * 100) if total > 0 else 0.0

    def action_start_check(self):
        self.write({'state': 'in_progress'})

    def action_pass(self):
        self.write({'state': 'passed'})
        for record in self:
            record.batch_id.write({'quality_status': 'passed'})

    def action_fail(self):
        self.write({'state': 'failed'})
        for record in self:
            record.batch_id.write({'quality_status': 'failed'})

    def action_recheck(self):
        self.write({'state': 'recheck'})
