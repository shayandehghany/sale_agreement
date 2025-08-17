# -*- coding: utf-8 -*-
from odoo import models, fields

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    agreement_expiry_warning_days = fields.Integer(
        string='Agreement Expiry Warning Days',
        config_parameter='sale_agreement.agreement_expiry_warning_days',
        default=7,
        help="تعداد روز قبل از انقضای قرارداد که سیستم باید هشدار ارسال کند."
    )
