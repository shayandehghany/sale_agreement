from odoo import models,fields,api, _
from odoo.exceptions import UserError
from dateutil.relativedelta import relativedelta




class SaleAgreement(models.Model):
    _name = 'sale.agreement'
    _description = 'Sale agreement'
    _inherit = ['mail.thread', 'mail.activity.mixin']


    reference = fields.Char(string='Agreement ID')
    partner_id = fields.Many2one('res.partner', string='partner', )
    start_date = fields.Date(string='Start date', default=fields.Date.context_today)
    end_date = fields.Date(string='End date', )
    user_id = fields.Many2one('res.users', string='User')
    auto_renew = fields.Boolean(string='Auto renew' , default=False)
    renewal_period = fields.Selection([('1month','1month'),
                                       ('3month','3month'),
                                       ('6month','6month'),] , string='Renewal Period' , default='1month')

    agreement_lines = fields.One2many('sale.agreement.line', 'agreement_id', string='Agreement Lines', copy=True)
    state = fields.Selection([('draft', 'Draft'),
                              ('in_progress', 'In Progress'),
                              ('expired', 'Expired'),
                              ('cancelled', 'Cancelled'),
                              ] ,string='Status', default='draft', required=True, tracking=True)

    sale_order_count = fields.Integer(compute='_compute_sale_order_count', string="Sale Orders")


    def _compute_sale_order_count(self):
        for agreement in self:
            agreement.sale_order_count = self.env['sale.order'].search_count([('agreement_id', '=', agreement.id)])



    @api.model
    def create(self, vals):
        if vals.get('reference' , _('New')):
            vals['reference'] = self.env['ir.sequence'].next_by_code('sale.agreement') or _('New')
            return super(SaleAgreement,self).create(vals)


    def action_start_progress(self):
        self.write({'state': 'in_progress'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_set_to_draft(self):
        self.write({'state': 'draft'})

    def create_sales_order(self):
        self.ensure_one()
        if not self.agreement_lines:
            raise UserError(_("You cannot create a sales order without any agreement lines."))

        order_lines = []
        for line in self.agreement_lines:
            order_lines.append((0, 0, {
                'product_id': line.product_id.id,
                'name': line.description,
                'product_uom_qty': line.quantity,
                'price_unit': line.unit_price,
                'discount': line.discount,
            }))

        sale_order = self.env['sale.order'].create({
            'partner_id': self.partner_id.id,
            'agreement_id': self.id,
            'order_line': order_lines,
        })

        return {
            'type': 'ir.actions.act_window',
            'name': _('Sales Order'),
            'res_model': 'sale.order',
            'res_id': sale_order.id,
            'view_mode': 'form',
            'target': 'current',
        }


    def action_view_sale_orders(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Sale Orders'),
            'res_model': 'sale.order',
            'view_mode': 'tree,form',
            'domain': [('agreement_id', '=', self.id)],
            'context': {'default_agreement_id': self.id}
        }

    @api.model
    def _cron_check_expiry_and_renew(self):
        today = fields.Date.context_today(self)

        warning_days = int(
            self.env['ir.config_parameter'].sudo().get_param('sale_agreement.agreement_expiry_warning_days', 7))
        warning_date = today + relativedelta(days=warning_days)

        agreements_to_warn = self.search([
            ('state', '=', 'in_progress'),
            ('end_date', '=', warning_date)
        ])
        for agreement in agreements_to_warn:
            agreement.message_post_with_view(
                'mail.message_activity_done',
                subject=_("Agreement Expiring Soon"),
                body=_("The agreement %s for customer %s is expiring on %s.") % (agreement.reference,
                                                                                 agreement.partner_id.name,
                                                                                 agreement.end_date),
                subtype_id=self.env.ref('mail.mt_activities').id,
                author_id=self.env.user.partner_id.id,
                model='sale.agreement',
                res_id=agreement.id,
                activity_type_id=self.env.ref('mail.mail_activity_data_todo').id,
                user_id=agreement.user_id.id
            )

        expired_agreements = self.search([
            ('state', '=', 'in_progress'),
            ('end_date', '<', today)
        ])
        expired_agreements.write({'state': 'expired'})

        agreements_to_renew = self.search([
            ('state', '=', 'expired'),
            ('auto_renew', '=', True)
        ])
        for agreement in agreements_to_renew:
            renewal_map = {
                '1month': relativedelta(months=1),
                '3month': relativedelta(months=3),
                '6month': relativedelta(months=6),
            }
            delta = renewal_map.get(agreement.renewal_period)

            new_start_date = agreement.end_date + relativedelta(days=1)
            new_end_date = new_start_date + delta - relativedelta(days=1)

            agreement.copy({
                'reference': self.env['ir.sequence'].next_by_code('sale.agreement') or _('New'),
                'start_date': new_start_date,
                'end_date': new_end_date,
                'state': 'in_progress',
            })


class SaleAgreementLine(models.Model):
    _name = 'sale.agreement.line'
    _description = 'Sale Agreement Line'

    agreement_id = fields.Many2one('sale.agreement', string='Agreement', required=True, ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Product', required=True)
    description = fields.Text(string='Description')
    quantity = fields.Float(string='Quantity', default=1.0)
    unit_price = fields.Float(string='Unit Price')
    discount = fields.Float(string='Discount (%)', digits='Discount', default=0.0)

    price_subtotal = fields.Monetary(compute='_compute_price_subtotal', string='Subtotal', store=True)
    currency_id = fields.Many2one(related='agreement_id.partner_id.currency_id', store=True)

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.description = self.product_id.get_product_multiline_description_sale()
            self.unit_price = self.product_id.lst_price

    @api.depends('quantity', 'unit_price', 'discount')
    def _compute_price_subtotal(self):
        for line in self:
            line.price_subtotal = line.quantity * line.unit_price * (1 - (line.discount or 0.0) / 100.0)

