from odoo import models, fields, api

class SewaMotor(models.Model):
    _name = 'sewa.motor'
    _description = 'Transaksi Sewa Motor'

    name = fields.Char(string='Nomor Transaksi', required=True, copy=False, readonly=True, default='Baru')
    pelanggan_id = fields.Many2one('data.pelanggan', string='Penyewa', required=True)
    motor_id = fields.Many2one('data.motor', string='Motor yang Disewa', required=True)
    aksesoris_ids = fields.Many2many('data.aksesoris', string='Aksesoris Tambahan')
    
    tanggal_sewa = fields.Date(string='Tanggal Mulai Sewa', default=fields.Date.context_today, required=True)
    tanggal_kembali_rencana = fields.Date(string='Rencana Tanggal Kembali', required=True)
    
    status = fields.Selection([
        ('draft', 'Draft'),
        ('berjalan', 'Sedang Disewa'),
        ('selesai', 'Selesai')
    ], string='Status Transaksi', default='draft')

    # FUNGSI UNTUK GENERATE NOMOR OTOMATIS
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'Baru') == 'Baru':
                vals['name'] = self.env['ir.sequence'].next_by_code('sewa.motor') or 'Baru'
        return super().create(vals_list)