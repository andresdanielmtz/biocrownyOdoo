# -*- coding: utf-8 -*-
from odoo import models, fields, api
from datetime import timedelta


class BiocrownyDashboard(models.AbstractModel):
    _name = 'biocrowny.dashboard'
    _description = 'Dashboard Data Provider'

    @api.model
    def get_dashboard_data(self):
        """Return all KPI data for the manufacturing dashboard."""
        today = fields.Date.today()
        first_of_month = today.replace(day=1)
        last_30_days = fields.Datetime.now() - timedelta(days=30)

        # === Shipment KPIs ===
        Shipment = self.env['biocrowny.shipment']
        total_shipments = Shipment.search_count([])
        shipments_this_month = Shipment.search_count([
            ('registered_at', '>=', first_of_month)
        ])
        pending_shipments = Shipment.search_count([
            ('state', 'in', ['confirmed', 'packed', 'shipped', 'in_transit'])
        ])
        delivered_shipments = Shipment.search_count([
            ('state', '=', 'delivered')
        ])
        delivered_this_month = Shipment.search_count([
            ('state', '=', 'delivered'),
            ('delivered_date', '>=', first_of_month),
        ])

        # Revenue (from delivered shipments)
        delivered_records = Shipment.search([('state', '=', 'delivered')])
        total_revenue = sum(delivered_records.mapped('total_value'))
        monthly_revenue = sum(
            Shipment.search([
                ('state', '=', 'delivered'),
                ('delivered_date', '>=', first_of_month),
            ]).mapped('total_value')
        )

        # Shipments by type
        shipment_type_data = []
        for stype in ['outbound', 'inbound', 'internal', 'return']:
            count = Shipment.search_count([('shipment_type', '=', stype)])
            shipment_type_data.append({
                'type': stype.replace('_', ' ').title(),
                'count': count,
            })

        # Shipments by status
        shipment_status_data = []
        for state_val, state_label in Shipment._fields['state'].selection:
            count = Shipment.search_count([('state', '=', state_val)])
            if count > 0:
                shipment_status_data.append({
                    'status': state_label,
                    'count': count,
                })

        # Recent shipments
        recent_shipments = Shipment.search([], limit=10, order='registered_at desc')
        recent_shipments_data = [{
            'id': s.id,
            'name': s.name,
            'customer': s.customer_id.name or s.supplier_id.name or '-',
            'type': dict(s._fields['shipment_type'].selection).get(s.shipment_type, ''),
            'state': dict(s._fields['state'].selection).get(s.state, ''),
            'total_value': s.total_value,
            'registered_at': s.registered_at.strftime('%Y-%m-%d %H:%M') if s.registered_at else '',
        } for s in recent_shipments]

        # === Production KPIs ===
        Batch = self.env['biocrowny.production.batch']
        total_batches = Batch.search_count([])
        active_batches = Batch.search_count([('state', '=', 'in_progress')])
        completed_batches = Batch.search_count([('state', '=', 'completed')])
        batches_this_month = Batch.search_count([
            ('registered_at', '>=', first_of_month)
        ])

        # Average yield
        completed = Batch.search([('state', '=', 'completed')])
        avg_yield = 0
        if completed:
            yields = completed.mapped('yield_percentage')
            avg_yield = round(sum(yields) / len(yields), 1) if yields else 0

        # === Formula KPIs ===
        Formula = self.env['biocrowny.product.formula']
        total_formulas = Formula.search_count([])
        active_formulas = Formula.search_count([('state', '=', 'production')])

        # Formulas by category
        formula_category_data = []
        for cat_val, cat_label in Formula._fields['category'].selection:
            count = Formula.search_count([('category', '=', cat_val)])
            if count > 0:
                formula_category_data.append({
                    'category': cat_label,
                    'count': count,
                })

        # === Raw Material KPIs ===
        Material = self.env['biocrowny.raw.material']
        total_materials = Material.search_count([])
        low_stock = Material.search_count([('stock_status', '=', 'low_stock')])
        out_of_stock = Material.search_count([('stock_status', '=', 'out_of_stock')])

        low_stock_items = Material.search(
            [('stock_status', 'in', ['low_stock', 'out_of_stock'])], limit=10
        )
        low_stock_data = [{
            'id': m.id,
            'name': m.name,
            'stock': m.stock_quantity,
            'minimum': m.minimum_stock,
            'status': dict(m._fields['stock_status'].selection).get(m.stock_status, ''),
            'uom': m.uom,
        } for m in low_stock_items]

        # === Quality KPIs ===
        QC = self.env['biocrowny.quality.control']
        total_qc = QC.search_count([])
        qc_passed = QC.search_count([('state', '=', 'passed')])
        qc_failed = QC.search_count([('state', '=', 'failed')])
        qc_pass_rate = round((qc_passed / total_qc * 100), 1) if total_qc > 0 else 0

        # === Customer KPIs ===
        Customer = self.env['biocrowny.customer']
        total_customers = Customer.search_count([])

        # Top customers by revenue
        all_customers = Customer.search([])
        top_customers = sorted(
            [{'name': c.name, 'revenue': c.total_revenue, 'shipments': c.shipment_count}
             for c in all_customers],
            key=lambda x: x['revenue'],
            reverse=True
        )[:5]

        return {
            # Shipment KPIs
            'total_shipments': total_shipments,
            'shipments_this_month': shipments_this_month,
            'pending_shipments': pending_shipments,
            'delivered_shipments': delivered_shipments,
            'delivered_this_month': delivered_this_month,
            'total_revenue': round(total_revenue, 2),
            'monthly_revenue': round(monthly_revenue, 2),
            'shipment_type_data': shipment_type_data,
            'shipment_status_data': shipment_status_data,
            'recent_shipments': recent_shipments_data,
            # Production KPIs
            'total_batches': total_batches,
            'active_batches': active_batches,
            'completed_batches': completed_batches,
            'batches_this_month': batches_this_month,
            'avg_yield': avg_yield,
            # Formula KPIs
            'total_formulas': total_formulas,
            'active_formulas': active_formulas,
            'formula_category_data': formula_category_data,
            # Material KPIs
            'total_materials': total_materials,
            'low_stock': low_stock,
            'out_of_stock': out_of_stock,
            'low_stock_items': low_stock_data,
            # Quality KPIs
            'total_qc': total_qc,
            'qc_passed': qc_passed,
            'qc_failed': qc_failed,
            'qc_pass_rate': qc_pass_rate,
            # Customer KPIs
            'total_customers': total_customers,
            'top_customers': top_customers,
        }
