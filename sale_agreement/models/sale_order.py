# -*- coding: utf-8 -*-
from odoo import models, fields

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    agreement_id = fields.Many2one('sale.agreement', string='Agreement', ondelete='set null')