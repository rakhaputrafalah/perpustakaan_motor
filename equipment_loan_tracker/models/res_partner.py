from odoo import models, fields

class ResPartner(models.Model):
    _inherit = 'res.partner'

    department = fields.Char(string='Departemen/Divisi')