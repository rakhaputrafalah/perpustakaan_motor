from odoo import models, fields

class LoanStatusHistory(models.Model):
    _name = 'loan.status.history'
    _description = 'Riwayat Status Peminjaman'

    loan_id = fields.Many2one('equipment.loan', string='Transaksi', required=True, ondelete='cascade')
    
    old_state = fields.Selection([
        ('draft', 'Draft'), 
        ('ongoing', 'Berjalan'),
        ('returned', 'Dikembalikan'), 
        ('late', 'Terlambat'),
        ('lost', 'Hilang')
    ], string='Status Lama')
    
    new_state = fields.Selection([
        ('draft', 'Draft'), 
        ('ongoing', 'Berjalan'),
        ('returned', 'Dikembalikan'), 
        ('late', 'Terlambat'),
        ('lost', 'Hilang')
    ], string='Status Baru')
    
    changed_at = fields.Datetime(string='Waktu Perubahan')