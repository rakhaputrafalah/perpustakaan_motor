from odoo import http, _
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal, pager as portal_pager
from werkzeug.exceptions import Forbidden

class PortalEquipmentLoan(CustomerPortal):

    # 1. Menambahkan menu dan jumlah pinjaman di tampilan depan
    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        partner = request.env.user.partner_id
        if 'loan_count' in counters:
            # Filter otomatis berjalan dari ir.rule 
            loan_count = request.env['equipment.loan'].search_count([('borrower_id', '=', partner.id)])
            values['loan_count'] = loan_count
        return values

    # 2. Halaman List Data Pinjaman
    @http.route(['/my/equipment-loans', '/my/equipment-loans/page/<int:page>'], type='http', auth="user", website=True)
    def portal_my_loans(self, page=1, **kw):
        partner = request.env.user.partner_id
        domain = [('borrower_id', '=', partner.id)] 
        
        loan_count = request.env['equipment.loan'].search_count(domain)
        pager = portal_pager(url="/my/equipment-loans", total=loan_count, page=page, step=10)
        loans = request.env['equipment.loan'].search(domain, limit=10, offset=pager['offset'])
        
        values = {
            'loans': loans,
            'page_name': 'loan',
            'pager': pager,
            'default_url': '/my/equipment-loans',
        }
        return request.render("equipment_loan_tracker.portal_my_loans_list", values)

    # 3. Halaman Detail Pinjaman
    @http.route(['/my/equipment-loans/<int:loan_id>'], type='http', auth="user", website=True)
    def portal_loan_detail(self, loan_id, **kw):
        try:
            loan = request.env['equipment.loan'].browse(loan_id)
            # Mengecek access rule 
            loan.check_access_rights('read')
            loan.check_access_rule('read')
        except Exception:
            # Jika user maksa buka ID milik yang lain, sistem menolak
            return request.redirect('/my')
        
        values = {'loan': loan, 'page_name': 'loan'}
        return request.render("equipment_loan_tracker.portal_loan_detail", values)

    # 4. Halaman Form Pengajuan Baru (GET)
    @http.route(['/my/equipment-loans/new'], type='http', auth="user", website=True)
    def portal_loan_create_form(self, **kw):
        # Ambil daftar barang menggunakan sudo() agar portal user bisa melihat opsi dropdown
        products = request.env['product.product'].sudo().search([])
        
        values = {
            'products': products,
            'page_name': 'loan_create',
        }
        return request.render("equipment_loan_tracker.portal_loan_create_form", values)

    # 5. Proses Submit Form Pengajuan (POST)
    @http.route(['/my/equipment-loans/submit'], type='http', auth="user", website=True, methods=['POST'])
    def portal_loan_submit(self, **post):
        partner = request.env.user.partner_id
        
        # Buat Dokumen Induk (Header) - Gunakan sudo() untuk bypass hak cipta (create)
        loan_val = {
            'borrower_id': partner.id,
            'loan_date': post.get('loan_date'),
            'due_date': post.get('due_date'),
            'state': 'draft', # Pastikan terkunci di status Draft
        }
        new_loan = request.env['equipment.loan'].sudo().create(loan_val)
        
        # Buat Rincian Barang (Line)
        line_val = {
            'loan_id': new_loan.id,
            'product_id': int(post.get('product_id')),
            'notes': post.get('notes'),
        }
        request.env['equipment.loan.line'].sudo().create(line_val)
        
        # Redirect kembali ke daftar transaksi setelah sukses
        return request.redirect('/my/equipment-loans')