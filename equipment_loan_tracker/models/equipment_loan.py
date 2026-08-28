from odoo import models, fields, api, exceptions

class EquipmentLoan(models.Model):
    _name = 'equipment.loan'
    _description = 'Transaksi Peminjaman'

    name = fields.Char(string='Referensi', compute='_compute_name', store=True)
    borrower_id = fields.Many2one('res.partner', string='Peminjam', required=True)
    loan_date = fields.Date(string='Tanggal Pinjam', default=fields.Date.context_today)
    due_date = fields.Date(string='Tenggat Waktu')
    return_date = fields.Date(string='Tanggal Kembali')
    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('ongoing', 'Berjalan'),
        ('returned', 'Dikembalikan'),
        ('late', 'Terlambat')
    ], string='Status Transaksi', default='draft', readonly=True)

    # UPDTE FIELD BARU ONETOMANY BKN MANYTOONE
    loan_line_ids = fields.One2many('equipment.loan.line', 'loan_id', string='Daftar Alat')

    @api.depends('borrower_id', 'loan_line_ids.equipment_id')
    def _compute_name(self):
        for record in self:
            if record.borrower_id:
                # Mengambil nama alat yg ad di keranjang transaksi
                alat_list = record.loan_line_ids.mapped('equipment_id.name')
                
                if alat_list:
                    # Menggabungkan nama2 alat
                    nama_alat_gabungan = ", ".join(alat_list)
                    record.name = f"{nama_alat_gabungan} - {record.borrower_id.name}"
                else:
                    record.name = f"Peminjaman - {record.borrower_id.name}"
            else:
                record.name = "Transaksi Baru"

    @api.constrains('loan_line_ids', 'state')
    def _check_double_booking(self):
        for record in self:
            if record.state == 'ongoing':
                for line in record.loan_line_ids:
                    # Cek kelayakan
                    if line.equipment_id.state not in ['available', 'on_loan']:
                        raise exceptions.ValidationError(f"Tahan dulu! Alat '{line.equipment_id.name}' sedang rusak/tidak tersedia.")
                    
                    # Cek DoubleBook untuk tiap alat di keranjang
                    overlapping_loans = self.env['equipment.loan.line'].search([
                        ('equipment_id', '=', line.equipment_id.id),
                        ('loan_id.state', '=', 'ongoing'),
                        ('loan_id', '!=', record.id)
                    ])
                    if overlapping_loans:
                        raise exceptions.ValidationError(f"Maaf, alat '{line.equipment_id.name}' sedang dipinjam!")

    def write(self, vals):
        if 'state' in vals:
            for record in self:
                old_state = record.state
                new_state = vals.get('state')
                
                if old_state != new_state:
                    self.env['loan.status.history'].create({
                        'loan_id': record.id,
                        'old_state': old_state,
                        'new_state': new_state,
                        'changed_at': fields.Datetime.now()
                    })
                    
                    # Ubah status alat yg ada di dlm keranjang
                    if new_state == 'ongoing':
                        record.loan_line_ids.mapped('equipment_id').write({'state': 'on_loan'})
                    elif new_state in ['returned', 'draft']:
                        record.loan_line_ids.mapped('equipment_id').write({'state': 'available'})

        return super(EquipmentLoan, self).write(vals)

    def action_confirm(self):
        for record in self:
            if not record.loan_line_ids:
                raise exceptions.ValidationError("Daftar alat tidak boleh kosong! Masukkan minimal 1 alat.")
            
            # wajib isi tenggat waktu
            if not record.due_date:
                raise exceptions.ValidationError("Jangan lupa isi Tenggat Waktu sebelum mengonfirmasi peminjaman!")
                
            record.state = 'ongoing'

    def action_return(self):
        for record in self:
            record.state = 'returned'
            # catat tanggal hari ini jika alat sdh di kmblikan
            if not record.return_date:
                record.return_date = fields.Date.today()

    def action_late(self):
        for record in self:
            record.state = 'late'

class EquipmentLoanLine(models.Model):
    _name = 'equipment.loan.line'
    _description = 'Baris Rincian Peminjaman'

    loan_id = fields.Many2one('equipment.loan', string='Referensi Peminjaman', ondelete='cascade')
    equipment_id = fields.Many2one('equipment.item', string='Alat', required=True)
    notes = fields.Text(string='Catatan Kondisi')