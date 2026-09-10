from odoo import models, fields, api, exceptions
from odoo.exceptions import ValidationError
from datetime import timedelta

class EquipmentLoan(models.Model):
    _name = 'equipment.loan'
    _description = 'Transaksi Peminjaman'
    # mnmbahkan portal.mixin ke dalam _inherit
    _inherit = ['portal.mixin', 'mail.thread', 'mail.activity.mixin']
    
    def _compute_access_url(self):
        super(EquipmentLoan, self)._compute_access_url()
        for loan in self:
            loan.access_url = f'/my/equipment-loans/{loan.id}'

    name = fields.Char(string='Referensi', compute='_compute_name', store=True)
    borrower_id = fields.Many2one('res.partner', string='Peminjam', required=True)
    loan_date = fields.Date(string='Tanggal Pinjam', default=fields.Date.context_today)
    due_date = fields.Date(string='Tenggat Waktu')
    return_date = fields.Date(string='Tanggal Kembali')
    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('ongoing', 'Berjalan'),
        ('returned', 'Dikembalikan'),
        ('late', 'Terlambat'),
        ('lost', 'Hilang')
    ], string='Status Transaksi', default='draft', readonly=True)

    loan_line_ids = fields.One2many('equipment.loan.line', 'loan_id', string='Daftar Alat')

    picking_id = fields.Many2one('stock.picking', string='Referensi Pengiriman Stok', readonly=True)
    invoice_id = fields.Many2one('account.move', string='Invoice Denda', readonly=True)

    @api.depends('borrower_id', 'loan_line_ids.product_id', 'loan_line_ids.lot_id')
    def _compute_name(self):
        for record in self:
            if record.borrower_id:
                alat_list = []
                for line in record.loan_line_ids:
                    nama_alat = line.product_id.name or ''
                    # Tambah Serial Number
                    if line.lot_id:
                        nama_alat += f" ({line.lot_id.name})"
                    alat_list.append(nama_alat)
                
                if alat_list:
                    nama_alat_gabungan = ", ".join(alat_list)
                    record.name = f"{nama_alat_gabungan} - {record.borrower_id.name}"
                else:
                    record.name = f"Peminjaman - {record.borrower_id.name}"
            else:
                record.name = "Transaksi Baru"

    @api.constrains('loan_line_ids', 'state')
    def _check_stock_availability(self):
        for record in self:
            if record.state == 'draft':
                for line in record.loan_line_ids:
                    if line.product_id.qty_available < 1:
                        raise exceptions.ValidationError(f"Tahan! Stok '{line.product_id.name}' di gudang saat ini kosong (0).")

    # FITUR BARU: Validasi DateRange Booking agar tidak overlap
    @api.constrains('loan_line_ids', 'loan_date', 'due_date', 'state')
    def _check_date_overlap(self):
        for loan in self:
            if not loan.loan_date or not loan.due_date:
                continue
            
            # Validasi 1: due_date tidak boleh sebelum loan_date
            if loan.due_date < loan.loan_date:
                raise ValidationError("Tanggal pengembalian (due date) tidak boleh lebih awal dari tanggal peminjaman!")

            for line in loan.loan_line_ids:
                if not line.lot_id:
                    # Validasi bentrk hanya dicek jika barang memiliki lot_id (Serial Number)
                    continue
                
                # Validasi 2: Cari tx lain dengan serial number yang sama dan rentang waktu bersinggungan
                domain = [
                    ('id', '!=', loan.id),
                    ('state', 'in', ['draft', 'ongoing']),
                    ('loan_line_ids.lot_id', '=', line.lot_id.id),
                    ('loan_date', '<=', loan.due_date),
                    ('due_date', '>=', loan.loan_date),
                ]
                overlapping_loans = self.search(domain)
                if overlapping_loans:
                    raise ValidationError(
                        f"Unit dengan Serial Number [{line.lot_id.name}] sudah dibooking atau "
                        f"sedang dipinjam pada rentang tanggal tersebut! "
                        f"Silakan pilih tanggal lain atau gunakan unit lain."
                    )      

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
        return super(EquipmentLoan, self).write(vals)

    def action_confirm(self):
        for record in self:
            if not record.loan_line_ids:
                raise exceptions.ValidationError("Daftar alat tidak boleh kosong! Masukkan minimal 1 alat.")
            if not record.due_date:
                raise exceptions.ValidationError("Jangan lupa isi Tenggat Waktu sebelum mengonfirmasi peminjaman!")
            
            # --- MENGINTEGRASI INVENTORY BRG OUT---
            stock_location = self.env.ref('stock.stock_location_stock')
            customer_location = self.env.ref('stock.stock_location_customers')
            picking_type_out = self.env.ref('stock.picking_type_out')
            
            picking = self.env['stock.picking'].create({
                'partner_id': record.borrower_id.id,
                'picking_type_id': picking_type_out.id,
                'location_id': stock_location.id,
                'location_dest_id': customer_location.id,
                'origin': record.name, 
            })

            for line in record.loan_line_ids:
                self.env['stock.move'].create({
                    'name': f"Peminjaman {line.product_id.name}",
                    'product_id': line.product_id.id,
                    'product_uom_qty': 1.0,
                    'product_uom': line.product_id.uom_id.id,
                    'picking_id': picking.id,
                    'location_id': stock_location.id,
                    'location_dest_id': customer_location.id,
                })
            
            picking.action_confirm()
            picking.action_assign() 
            
            # FITUR BARU: Masukkan Serial Number spesifik ke dlm pergerakan stok
            for loan_line, move in zip(record.loan_line_ids, picking.move_ids):
                if loan_line.lot_id:
                    move.move_line_ids = [(5, 0, 0), (0, 0, {
                        'product_id': move.product_id.id,
                        'product_uom_id': move.product_uom.id,
                        'location_id': move.location_id.id,
                        'location_dest_id': move.location_dest_id.id,
                        'lot_id': loan_line.lot_id.id,
                        'quantity': 1.0,
                        'picking_id': picking.id,
                    })]
                else:
                    
                    move.quantity = move.product_uom_qty
                
                
                move.picked = True
                
            picking._action_done() 
            
            record.write({
                'picking_id': picking.id,
                'state': 'ongoing'
            })

            # Mengirim email notifikasi setelah berhasil dikonfirmsi pnjam
            template = self.env.ref('equipment_loan_tracker.email_template_equipment_loan', raise_if_not_found=False)
            if template and record.borrower_id.email:
                template.send_mail(record.id, force_send=True)

    def action_return(self):
        for record in self:
            # --- MENGINTEGRASI INVENTORY: BRG MASUK KEMBALI ---
            stock_location = self.env.ref('stock.stock_location_stock')
            customer_location = self.env.ref('stock.stock_location_customers')
            picking_type_in = self.env.ref('stock.picking_type_in')
            
            picking_return = self.env['stock.picking'].create({
                'partner_id': record.borrower_id.id,
                'picking_type_id': picking_type_in.id,
                'location_id': customer_location.id,
                'location_dest_id': stock_location.id,
                'origin': f"Pengembalian {record.name}",
            })
            
            for line in record.loan_line_ids:
                self.env['stock.move'].create({
                    'name': f"Pengembalian {line.product_id.name}",
                    'product_id': line.product_id.id,
                    'product_uom_qty': 1.0,
                    'product_uom': line.product_id.uom_id.id,
                    'picking_id': picking_return.id,
                    'location_id': customer_location.id,
                    'location_dest_id': stock_location.id,
                })
                
            picking_return.action_confirm()
            picking_return.action_assign() 
            
            # FITUR BARU: Kembalikan Serial Number spesifik ke gudang
            for loan_line, move in zip(record.loan_line_ids, picking_return.move_ids):
                if loan_line.lot_id:
                    move.move_line_ids = [(5, 0, 0), (0, 0, {
                        'product_id': move.product_id.id,
                        'product_uom_id': move.product_uom.id,
                        'location_id': move.location_id.id,
                        'location_dest_id': move.location_dest_id.id,
                        'lot_id': loan_line.lot_id.id,
                        'quantity': 1.0,
                        'picking_id': picking_return.id,
                    })]
                else:
                    move.quantity = move.product_uom_qty
                
                
                move.picked = True
                
            picking_return._action_done() 
            
            record.write({
                'state': 'returned',
                'return_date': fields.Date.today() if not record.return_date else record.return_date
            })

    def action_late(self):
        for record in self:
            record.state = 'late'
            # FITUR Kirim Overdue Alert otomatis saat status berubah jadi late
            template = self.env.ref('equipment_loan_tracker.email_template_overdue', raise_if_not_found=False)
            if template and record.borrower_id.email:
                template.send_mail(record.id, force_send=True)

    @api.model
    def _cron_send_reminder_h1(self):
        # FITURCek tanggal besok untuk Reminder H-1
        tomorrow = fields.Date.context_today(self) + timedelta(days=1)
        
        loans_due_tomorrow = self.search([
            ('state', '=', 'ongoing'),
            ('due_date', '=', tomorrow)
        ])
        
        template = self.env.ref('equipment_loan_tracker.email_template_reminder_h1', raise_if_not_found=False)
        if template:
            for loan in loans_due_tomorrow:
                if loan.borrower_id.email:
                    template.send_mail(loan.id, force_send=True)

    def action_lost(self):
        for record in self:
            if not record.invoice_id:
                invoice_lines = []
                for line in record.loan_line_ids:
                    # Fallback ke list_price
                    penalty_price = getattr(line.product_id, 'lost_penalty_fee', line.product_id.list_price) or line.product_id.list_price
                    
                    deskripsi = f"Denda Kehilangan Alat: {line.product_id.name}"
                    # FITUR BARU: Tambah Serial Number di kwitansi denda
                    if line.lot_id:
                        deskripsi += f" (SN: {line.lot_id.name})"

                    invoice_lines.append((0, 0, {
                        'product_id': line.product_id.id,
                        'quantity': 1,
                        'price_unit': penalty_price,
                        'name': deskripsi
                    }))

                # incoive
                invoice = self.env['account.move'].create({
                    'move_type': 'out_invoice',
                    'partner_id': record.borrower_id.id,
                    'invoice_date': fields.Date.context_today(record),
                    'invoice_line_ids': invoice_lines,
                })
                
                record.write({
                    'invoice_id': invoice.id,
                    'state': 'lost'
                })

    @api.model
    def _cron_check_late_loans(self):
        # Ambil tanggal hari ini
        today = fields.Date.context_today(self)
        
        # Cari semua transaksi yang masih 'Berjalan' TAPI tanggal hari ini sudah melewati 'Tenggat Waktu'
        late_loans = self.search([
            ('state', '=', 'ongoing'),
            ('due_date', '<', today)
        ])
        
        # Ubah statusnya menjadi 'late' (Terlambat)
        for loan in late_loans:
            loan.action_late()       

class EquipmentLoanLine(models.Model):
    _name = 'equipment.loan.line'
    _description = 'Baris Rincian Peminjaman'

    loan_id = fields.Many2one('equipment.loan', string='Referensi Peminjaman', ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Barang (Alat)', required=True)
    
    # FITUR BARU: Relasi ke Serial Number
    lot_id = fields.Many2one('stock.lot', string='Serial Number', domain="[('product_id', '=', product_id)]")
    
    notes = fields.Text(string='Catatan Kondisi')