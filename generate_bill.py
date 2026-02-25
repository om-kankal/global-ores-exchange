# generate_bill.py
"""
Professional PDF Bill Generator for Auction System
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
from datetime import datetime
import os

def format_currency(amount):
    """Format amount as Indian Rupees"""
    return f"₹{float(amount):,.2f}"

def generate_auction_bill(auction_data, output_filename):
    """
    Generate a professional auction bill PDF
    
    Args:
        auction_data: Dictionary containing auction details
        output_filename: Path where PDF will be saved
    
    Returns:
        True if successful, False otherwise
    """
    try:
        # Create the PDF
        doc = SimpleDocTemplate(output_filename, pagesize=A4,
                              rightMargin=30, leftMargin=30,
                              topMargin=30, bottomMargin=30)
        
        # Container for elements
        elements = []
        
        # Styles
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#0ea5a3'),
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#0b1220'),
            spaceAfter=12,
            spaceBefore=12,
            fontName='Helvetica-Bold'
        )
        
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontSize=11,
            textColor=colors.HexColor('#0b1220'),
            spaceAfter=6
        )
        
        # Header
        elements.append(Paragraph("GLOBAL ORE EXCHANGE", title_style))
        elements.append(Paragraph("Official Auction Bill", styles['Heading3']))
        elements.append(Spacer(1, 0.3*inch))
        
        # Bill Details Box
        bill_info = [
            ['Bill No:', f"BILL-{auction_data.get('auction_id', 'N/A')}"],
            ['Date:', datetime.now().strftime("%d %B %Y, %I:%M %p")],
            ['Status:', 'COMPLETED']
        ]
        
        bill_table = Table(bill_info, colWidths=[2*inch, 4*inch])
        bill_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#64748b')),
            ('TEXTCOLOR', (1, 0), (1, -1), colors.HexColor('#0b1220')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.append(bill_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # Auction Details Section
        elements.append(Paragraph("AUCTION DETAILS", heading_style))
        
        auction_details = [
            ['Auction ID:', str(auction_data.get('auction_id', 'N/A'))],
            ['Title:', str(auction_data.get('title', 'N/A'))],
            ['Category:', str(auction_data.get('category', 'General'))],
            ['Description:', str(auction_data.get('description', 'N/A'))[:100]],
            ['Start Date:', auction_data.get('start_date', 'N/A')],
            ['End Date:', auction_data.get('end_date', 'N/A')],
        ]
        
        auction_table = Table(auction_details, colWidths=[2*inch, 4*inch])
        auction_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#64748b')),
            ('TEXTCOLOR', (1, 0), (1, -1), colors.HexColor('#0b1220')),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LINEBELOW', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ]))
        elements.append(auction_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # Seller Details Section
        elements.append(Paragraph("SELLER INFORMATION", heading_style))
        
        seller_details = [
            ['Seller Email:', str(auction_data.get('seller_email', 'N/A'))],
            ['Contact:', 'As per registered details'],
        ]
        
        seller_table = Table(seller_details, colWidths=[2*inch, 4*inch])
        seller_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#64748b')),
            ('TEXTCOLOR', (1, 0), (1, -1), colors.HexColor('#0b1220')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LINEBELOW', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ]))
        elements.append(seller_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # Winner Details Section
        elements.append(Paragraph("WINNER INFORMATION", heading_style))
        
        winner_email = auction_data.get('winner_email', 'No Winner')
        winning_bid = auction_data.get('winning_bid', 0)
        
        winner_details = [
            ['Winner Email:', str(winner_email)],
            ['Contact:', 'As per registered details'],
        ]
        
        winner_table = Table(winner_details, colWidths=[2*inch, 4*inch])
        winner_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#64748b')),
            ('TEXTCOLOR', (1, 0), (1, -1), colors.HexColor('#0b1220')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LINEBELOW', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ]))
        elements.append(winner_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # Financial Summary Section
        elements.append(Paragraph("FINANCIAL SUMMARY", heading_style))
        
        starting_price = float(auction_data.get('starting_price', 0))
        winning_bid_amount = float(winning_bid)
        
        financial_data = [
            ['Description', 'Amount'],
            ['Starting Price', format_currency(starting_price)],
            ['Winning Bid', format_currency(winning_bid_amount)],
            ['', ''],
            ['TOTAL AMOUNT', format_currency(winning_bid_amount)],
        ]
        
        financial_table = Table(financial_data, colWidths=[3.5*inch, 2.5*inch])
        financial_table.setStyle(TableStyle([
            # Header row
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0ea5a3')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            
            # Data rows
            ('FONTNAME', (0, 1), (0, 2), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, 2), 11),
            ('ALIGN', (1, 1), (1, 2), 'RIGHT'),
            
            # Total row
            ('BACKGROUND', (0, 4), (-1, 4), colors.HexColor('#f1f5f9')),
            ('FONTNAME', (0, 4), (-1, 4), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 4), (-1, 4), 14),
            ('TEXTCOLOR', (0, 4), (-1, 4), colors.HexColor('#0ea5a3')),
            ('ALIGN', (1, 4), (1, 4), 'RIGHT'),
            
            # Overall styling
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 12),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, 2), 1, colors.HexColor('#e2e8f0')),
            ('BOX', (0, 0), (-1, -1), 2, colors.HexColor('#0ea5a3')),
        ]))
        elements.append(financial_table)
        elements.append(Spacer(1, 0.5*inch))
        
        # Terms & Conditions
        elements.append(Paragraph("TERMS & CONDITIONS", heading_style))
        
        terms = """
        1. This bill serves as official proof of auction completion.<br/>
        2. Payment must be completed within 7 business days.<br/>
        3. The seller is responsible for delivery as per agreed terms.<br/>
        4. Global Ore Exchange acts as a platform facilitator only.<br/>
        5. Disputes should be raised within 48 hours of auction completion.<br/>
        6. All transactions are subject to applicable taxes and duties.<br/>
        7. This is a computer-generated bill and requires no signature.
        """
        elements.append(Paragraph(terms, normal_style))
        elements.append(Spacer(1, 0.3*inch))
        
        # Footer
        footer_style = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=9,
            textColor=colors.HexColor('#64748b'),
            alignment=TA_CENTER
        )
        
        elements.append(Spacer(1, 0.3*inch))
        elements.append(Paragraph("Thank you for using Global Ore Exchange", footer_style))
        elements.append(Paragraph("For queries: support@globaloreexchange.com | +91-1800-XXX-XXXX", footer_style))
        elements.append(Paragraph("© 2025 Global Ore Exchange. All rights reserved.", footer_style))
        
        # Build PDF
        doc.build(elements)
        
        return True
        
    except Exception as e:
        print(f"Error generating bill: {e}")
        return False


if __name__ == "__main__":
    # Test the bill generator
    test_data = {
        'auction_id': 123,
        'title': 'Premium Copper Ore - 50 tons',
        'category': 'Copper',
        'description': 'High quality copper ore from verified mine',
        'starting_price': 50000,
        'winning_bid': 75000,
        'seller_email': 'seller@test.com',
        'winner_email': 'buyer@test.com',
        'start_date': '2025-01-15 10:00 AM',
        'end_date': '2025-01-15 10:15 AM'
    }
    
    if generate_auction_bill(test_data, 'test_bill.pdf'):
        print(" Test bill generated successfully: test_bill.pdf")
    else:
        print(" Failed to generate test bill")