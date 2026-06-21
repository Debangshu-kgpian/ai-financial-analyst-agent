"""
Phase 0: Synthetic annual-report data generator.

Produces 4 PDFs and 8 CSVs for 2 fictional companies x 2 years.

Companies:
  - NovaTech Solutions  (IT services)
  - Meridian Corp       (Industrial conglomerate)

Years: 2022, 2023

Run:
    python synthetic/generate_synthetic_data.py
"""

from __future__ import annotations

import csv
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

# ── Paths ─────────────────────────────────────────────────────────────────────

BASE_DIR = Path(__file__).parent
PDF_DIR  = BASE_DIR / "sample_pdfs"
CSV_DIR  = BASE_DIR / "sample_csvs"
PDF_DIR.mkdir(exist_ok=True)
CSV_DIR.mkdir(exist_ok=True)

# ── ReportLab styles ──────────────────────────────────────────────────────────

TITLE_STYLE = ParagraphStyle(
    "title",
    fontName="Helvetica-Bold",
    fontSize=22,
    leading=28,
    alignment=TA_CENTER,
    spaceAfter=10,
    textColor=colors.HexColor("#1a1a2e"),
)
SUBTITLE_STYLE = ParagraphStyle(
    "subtitle",
    fontName="Helvetica",
    fontSize=14,
    leading=18,
    alignment=TA_CENTER,
    spaceAfter=6,
    textColor=colors.HexColor("#4a4a6e"),
)
NOTE_STYLE = ParagraphStyle(
    "note",
    fontName="Helvetica",
    fontSize=9,
    alignment=TA_CENTER,
    textColor=colors.grey,
)
HEADING_STYLE = ParagraphStyle(
    "heading",
    fontName="Helvetica-Bold",
    fontSize=13,
    leading=18,
    spaceBefore=16,
    spaceAfter=6,
    textColor=colors.HexColor("#1a1a2e"),
)
BODY_STYLE = ParagraphStyle(
    "body",
    fontName="Helvetica",
    fontSize=10,
    leading=14,
    alignment=TA_JUSTIFY,
    spaceAfter=8,
)

# ── Financial data ─────────────────────────────────────────────────────────────
# All values in Rs Crores.
# Balance sheet identity: Total Assets = Total Liabilities + Shareholders Equity
# NovaTech 2022: 7800 = 3900 + 3900  |  Current Ratio = 3120/1560 = 2.0  D/E = 1.0
# NovaTech 2023: 9300 = 4650 + 4650  |  Current Ratio = 3720/1860 = 2.0  D/E = 1.0
# Meridian 2022: 16800=10080+6720    |  Current Ratio = 5040/2520 = 2.0  D/E = 1.5
# Meridian 2023: 18480=11088+7392    |  Current Ratio = 5544/3087 = 1.79 D/E = 1.5

FINANCIAL_DATA: dict = {
    "NovaTech_Solutions": {
        2022: {
            "income_statement": [
                ("Revenue",                       5_200),
                ("Cost of Revenue",               3_120),
                ("Gross Profit",                  2_080),
                ("Operating Expenses",              624),
                ("EBITDA",                        1_456),
                ("Depreciation and Amortisation",   260),
                ("EBIT",                          1_196),
                ("Interest Expense",                156),
                ("Profit Before Tax",             1_040),
                ("Tax Expense",                     312),
                ("Net Profit",                      728),
            ],
            "balance_sheet": [
                ("Total Assets",                  7_800),
                ("Current Assets",                3_120),
                ("Cash and Cash Equivalents",       936),
                ("Accounts Receivable",           1_560),
                ("Inventory",                       312),
                ("Other Current Assets",            312),
                ("Non-Current Assets",            4_680),
                ("Total Liabilities",             3_900),
                ("Current Liabilities",           1_560),
                ("Accounts Payable",                624),
                ("Short-term Debt",                 468),
                ("Other Current Liabilities",       468),
                ("Long-term Debt",                2_340),
                ("Shareholders Equity",           3_900),
            ],
        },
        2023: {
            "income_statement": [
                ("Revenue",                       6_200),
                ("Cost of Revenue",               3_844),
                ("Gross Profit",                  2_356),
                ("Operating Expenses",              806),
                ("EBITDA",                        1_550),
                ("Depreciation and Amortisation",   310),
                ("EBIT",                          1_240),
                ("Interest Expense",                186),
                ("Profit Before Tax",             1_054),
                ("Tax Expense",                     329),
                ("Net Profit",                      725),
            ],
            "balance_sheet": [
                ("Total Assets",                  9_300),
                ("Current Assets",                3_720),
                ("Cash and Cash Equivalents",     1_116),
                ("Accounts Receivable",           1_860),
                ("Inventory",                       372),
                ("Other Current Assets",            372),
                ("Non-Current Assets",            5_580),
                ("Total Liabilities",             4_650),
                ("Current Liabilities",           1_860),
                ("Accounts Payable",                744),
                ("Short-term Debt",                 558),
                ("Other Current Liabilities",       558),
                ("Long-term Debt",                2_790),
                ("Shareholders Equity",           4_650),
            ],
        },
    },
    "Meridian_Corp": {
        2022: {
            "income_statement": [
                ("Revenue",                       8_400),
                ("Cost of Revenue",               5_880),
                ("Gross Profit",                  2_520),
                ("Operating Expenses",              840),
                ("EBITDA",                        1_680),
                ("Depreciation and Amortisation",   672),
                ("EBIT",                          1_008),
                ("Interest Expense",                252),
                ("Profit Before Tax",               756),
                ("Tax Expense",                     189),
                ("Net Profit",                      567),
            ],
            "balance_sheet": [
                ("Total Assets",                 16_800),
                ("Current Assets",                5_040),
                ("Cash and Cash Equivalents",     1_008),
                ("Accounts Receivable",           2_016),
                ("Inventory",                     1_512),
                ("Other Current Assets",            504),
                ("Non-Current Assets",           11_760),
                ("Total Liabilities",            10_080),
                ("Current Liabilities",           2_520),
                ("Accounts Payable",              1_008),
                ("Short-term Debt",                 840),
                ("Other Current Liabilities",       672),
                ("Long-term Debt",                7_560),
                ("Shareholders Equity",           6_720),
            ],
        },
        2023: {
            "income_statement": [
                ("Revenue",                       9_240),
                ("Cost of Revenue",               6_468),
                ("Gross Profit",                  2_772),
                ("Operating Expenses",            1_200),
                ("EBITDA",                        1_572),
                ("Depreciation and Amortisation",   720),
                ("EBIT",                            852),
                ("Interest Expense",                290),
                ("Profit Before Tax",               562),
                ("Tax Expense",                     141),
                ("Net Profit",                      421),
            ],
            "balance_sheet": [
                ("Total Assets",                 18_480),
                ("Current Assets",                5_544),
                ("Cash and Cash Equivalents",       924),
                ("Accounts Receivable",           2_310),
                ("Inventory",                     1_848),
                ("Other Current Assets",            462),
                ("Non-Current Assets",           12_936),
                ("Total Liabilities",            11_088),
                ("Current Liabilities",           3_087),
                ("Accounts Payable",              1_232),
                ("Short-term Debt",               1_232),
                ("Other Current Liabilities",       623),
                ("Long-term Debt",                8_001),
                ("Shareholders Equity",           7_392),
            ],
        },
    },
}

# ── Narratives ─────────────────────────────────────────────────────────────────
# Each section value is a list of paragraph strings.
# Headings use the pattern "N. ALL CAPS TITLE" — this is what the section-aware
# chunker will detect via regex in Phase 2.

NARRATIVES: dict = {
    "NovaTech_Solutions": {
        2022: {
            "EXECUTIVE SUMMARY": [
                "NovaTech Solutions delivered an exceptional performance in FY2022, achieving revenues of Rs 5,200 crores, a 15.6% increase over FY2021. Net profit stood at Rs 728 crores, representing a robust net profit margin of 14.0%. The company benefited from accelerating demand for digital transformation services globally, particularly in cloud migration, enterprise analytics, and cybersecurity. Employee headcount grew to 48,000, reflecting continued investment in talent to serve an expanding client base.",
                "The Board of Directors is pleased to recommend a dividend of Rs 22 per share for FY2022, reflecting confidence in the company's financial strength and future prospects.",
            ],
            "BUSINESS OVERVIEW": [
                "NovaTech Solutions is a leading information technology services company headquartered in Bengaluru, India. The company provides end-to-end digital transformation services, including cloud infrastructure management, enterprise application development, data analytics, artificial intelligence implementation, and cybersecurity consulting. Clients span financial services, healthcare, retail, and manufacturing sectors across North America, Europe, and Asia-Pacific.",
                "In FY2022, the company expanded its service portfolio with the launch of NovaTech CloudEdge, a proprietary hybrid cloud orchestration platform, and NovaTech SecureAI, an AI-driven threat detection product. These offerings position the company at the intersection of cloud and security, the fastest-growing segments in enterprise IT spending.",
            ],
            "MANAGEMENT DISCUSSION AND ANALYSIS": [
                "Revenue grew 15.6% to Rs 5,200 crores in FY2022, driven by a 42% expansion in cloud infrastructure services and a 28% growth in analytics and AI engagements. Deal wins for the year totalled Rs 7,800 crores in total contract value, with an average deal tenure of 3.5 years, providing strong revenue visibility. The BFSI vertical led growth at 22%, followed by healthcare at 18%.",
                "Operating expenses were tightly managed, with employee costs as a percentage of revenue holding steady at 52%. The EBITDA margin of 28% was among the highest in the industry peer group. Depreciation increased modestly owing to investments in delivery centres in Hyderabad and Pune. Interest expense of Rs 156 crores reflects structured long-term borrowings utilised for capacity expansion.",
                "The balance sheet remains robust. The current ratio of 2.0 demonstrates strong short-term liquidity. Total debt-to-equity stood at 1.0, reflecting a balanced capital structure. Free cash flow generation of Rs 680 crores enables continued investment in organic growth and selective acquisitions. Return on equity was 18.7% and return on assets was 9.3%.",
            ],
            "FINANCIAL HIGHLIGHTS": [
                "Revenue: Rs 5,200 crores (FY2021: Rs 4,500 crores, growth: 15.6%). Net Profit: Rs 728 crores (FY2021: Rs 608 crores, growth: 19.7%). Net Profit Margin: 14.0%. EBITDA: Rs 1,456 crores (EBITDA margin: 28.0%). Return on Equity: 18.7%. Return on Assets: 9.3%. Debt-to-Equity Ratio: 1.0. Current Ratio: 2.0. Earnings Per Share: Rs 36.4.",
            ],
            "RISK FACTORS": [
                "Currency risk: approximately 68% of revenues are denominated in US dollars and Euros, exposing the company to rupee appreciation risk. A 5% appreciation in the rupee would reduce net profit by approximately Rs 55 crores.",
                "Talent retention risk: the information technology industry is highly competitive for skilled talent. Any significant increase in attrition rates or employee compensation could impact profitability. The company's attrition rate stood at 18.2% in FY2022.",
                "Client concentration risk: the top 10 clients contribute 38% of total revenue. Loss of any major client could materially affect financial performance.",
                "Geopolitical risk: macroeconomic uncertainties in North America and Europe, which account for 74% of revenues, could reduce discretionary IT spending by enterprise clients.",
            ],
            "CORPORATE GOVERNANCE": [
                "NovaTech Solutions is committed to the highest standards of corporate governance. The Board of Directors comprises 9 members, of whom 5 are independent directors. The Audit Committee, Nomination and Remuneration Committee, and Risk Management Committee meet quarterly. ESG reporting is aligned with GRI Standards, with targets to achieve carbon neutrality by 2030.",
            ],
        },
        2023: {
            "EXECUTIVE SUMMARY": [
                "NovaTech Solutions achieved strong topline growth in FY2023, with revenue reaching Rs 6,200 crores, a 19.2% increase over FY2022. However, net profit margin moderated to 11.7% from 14.0% in the prior year, as significant strategic investments in talent and technology capabilities were made to position the company for long-term growth. Net profit for FY2023 was Rs 725 crores, broadly in line with FY2022 levels in absolute terms.",
                "The Board has recommended a dividend of Rs 20 per share, reflecting prudent management of available cash for reinvestment in growth initiatives.",
            ],
            "BUSINESS OVERVIEW": [
                "NovaTech Solutions continued to expand capabilities in generative AI, cloud-native development, and digital operations in FY2023. The company launched NovaTech GenAI Studio, a platform enabling enterprise clients to build and deploy generative AI applications on proprietary data. A strategic partnership with a leading US hyperscaler was signed to jointly develop AI-powered industry solutions for the manufacturing and supply chain sectors.",
                "Headcount grew from 48,000 to 58,560, a 22% increase, with significant additions in AI and ML engineers, cloud architects, and data scientists. The company now operates delivery centres in Bengaluru, Hyderabad, Pune, Chennai, and an expanded nearshore centre in Warsaw, Poland.",
            ],
            "MANAGEMENT DISCUSSION AND ANALYSIS": [
                "Revenue growth of 19.2% to Rs 6,200 crores was driven by accelerated deal ramp-ups and six large deal wins in excess of Rs 500 crores each. Cloud infrastructure services grew 52%, and generative AI-related engagements contributed Rs 420 crores in revenue in their first year of scale.",
                "Net profit margin contracted to 11.7% from 14.0% in FY2022. The margin compression was attributable to three principal factors. First, talent acquisition and compensation costs increased sharply: employee costs as a percentage of revenue rose to 57% from 52%, with salary hikes averaging 13% implemented to retain key talent in a competitive labour market, while aggressive lateral hiring added approximately Rs 280 crores in incremental fixed costs. Second, the company made strategic investments of Rs 180 crores in building proprietary AI infrastructure and establishing the NovaTech Centre of Excellence for Generative AI, costs expensed in the current year but expected to generate returns from FY2025. Third, depreciation increased by Rs 50 crores reflecting commissioning of the new Warsaw delivery centre and expansion of the Hyderabad campus.",
                "Despite margin pressure, return on equity of 15.6% and current ratio of 2.0 reflect healthy profitability and liquidity. Management has guided for net profit margin recovery to 12.5-13.5% by FY2024 as operating leverage improves on the expanded headcount base.",
            ],
            "FINANCIAL HIGHLIGHTS": [
                "Revenue: Rs 6,200 crores (FY2022: Rs 5,200 crores, growth: 19.2%). Net Profit: Rs 725 crores (FY2022: Rs 728 crores, change: -0.4%). Net Profit Margin: 11.7% (FY2022: 14.0%). EBITDA: Rs 1,550 crores (EBITDA margin: 25.0%). Return on Equity: 15.6%. Return on Assets: 7.8%. Debt-to-Equity Ratio: 1.0. Current Ratio: 2.0. Earnings Per Share: Rs 36.3.",
            ],
            "RISK FACTORS": [
                "Artificial intelligence disruption risk: rapid advances in generative AI may alter demand patterns for traditional IT services such as application development and testing. The company is actively investing in AI capabilities, but there is execution risk in transitioning the business model at scale.",
                "Wage inflation risk: the technology talent market remains highly competitive globally. Further wage increases beyond the 13% implemented in FY2023 could materially compress margins.",
                "Geopolitical and macro risk: a slowdown in client IT budgets in North America and Europe, which together account for 74% of revenues, could reduce discretionary project spending and elongate deal closure timelines.",
                "Data privacy and regulatory risk: expanded regulation around AI and data privacy, including the EU AI Act and India PDPB, may impose compliance costs and affect service delivery models.",
            ],
            "CORPORATE GOVERNANCE": [
                "In FY2023, NovaTech Solutions strengthened its governance framework by constituting a dedicated AI Ethics Committee to oversee responsible deployment of AI in products and client engagements, comprising independent experts in AI policy, ethics, and law. The company published its first standalone ESG Report aligned with GRI and TCFD frameworks. Gender diversity on the Board improved to 33%, and the proportion of women in senior leadership roles reached 28%.",
            ],
        },
    },
    "Meridian_Corp": {
        2022: {
            "EXECUTIVE SUMMARY": [
                "Meridian Corp recorded a steady performance in FY2022, achieving revenues of Rs 8,400 crores and a net profit of Rs 567 crores, representing a net profit margin of 6.75%. The company's industrial manufacturing and infrastructure segments performed well, supported by robust domestic infrastructure spending and healthy export demand. The balance sheet remained well-capitalised with a current ratio of 2.0 and a debt-to-equity ratio of 1.5.",
                "The Board recommends a dividend of Rs 12 per share for FY2022.",
            ],
            "BUSINESS OVERVIEW": [
                "Meridian Corp is a diversified industrial conglomerate with operations in heavy engineering, speciality chemicals, and infrastructure materials. The company manufactures structural steel components, industrial polymers, and cement, serving clients in construction, automotive, and oil and gas sectors. Manufacturing facilities are located in Pune, Nagpur, Surat, and Vizag, with a combined installed capacity of 4.2 million tonnes per annum.",
                "In FY2022, the company commissioned Phase 1 of its greenfield Pune facility, adding 800,000 tonnes of structural steel capacity. Export revenues grew 24% to Rs 1,680 crores, with new customers added in the Middle East and Southeast Asia.",
            ],
            "MANAGEMENT DISCUSSION AND ANALYSIS": [
                "Revenue grew 12% to Rs 8,400 crores in FY2022, supported by strong domestic demand for construction materials and an uptick in government infrastructure contracts. The heavy engineering segment contributed 48% of revenues, speciality chemicals 32%, and infrastructure materials 20%.",
                "EBITDA margin held steady at 20%, reflecting disciplined procurement and efficient production utilisation. Interest expense of Rs 252 crores relates to long-term project finance borrowings. The effective tax rate for FY2022 was 25%.",
                "The balance sheet reflects the capital-intensive nature of the industrial business. Total assets of Rs 16,800 crores include Rs 11,760 crores of non-current assets, primarily plant and machinery. The debt-to-equity ratio of 1.5 is within comfortable covenants, and the current ratio of 2.0 demonstrates adequate liquidity. Return on equity was 8.4% and return on assets was 3.4%, consistent with industry peers.",
            ],
            "FINANCIAL HIGHLIGHTS": [
                "Revenue: Rs 8,400 crores (FY2021: Rs 7,500 crores, growth: 12.0%). Net Profit: Rs 567 crores (FY2021: Rs 498 crores, growth: 13.9%). Net Profit Margin: 6.75%. EBITDA: Rs 1,680 crores (EBITDA margin: 20.0%). Return on Equity: 8.4%. Return on Assets: 3.4%. Debt-to-Equity Ratio: 1.5. Current Ratio: 2.0. Earnings Per Share: Rs 18.9.",
            ],
            "RISK FACTORS": [
                "Commodity price risk: raw material costs, particularly steel scrap, polymers, and energy, constitute approximately 70% of cost of revenues. Significant increases in these input costs could compress margins. The company uses commodity forward contracts to hedge a portion of its exposure.",
                "Demand cyclicality: the heavy engineering and construction materials sectors are cyclical and sensitive to government infrastructure spending and real estate activity. A slowdown in the construction sector could materially impact revenues.",
                "Environmental and regulatory risk: manufacturing operations are subject to stringent environmental regulations. Any increase in compliance costs or enforcement actions could impact profitability.",
                "Currency risk: export revenues of Rs 1,680 crores are denominated in US dollars, creating exposure to rupee appreciation.",
            ],
            "CORPORATE GOVERNANCE": [
                "Meridian Corp's Board comprises 11 directors, including 6 independent directors. The company complies with all SEBI LODR requirements. The Environmental Health and Safety Committee oversees compliance with pollution control norms across all facilities. In FY2022, the company invested Rs 48 crores in environmental upgrades, including installation of zero-liquid-discharge systems at the Nagpur facility.",
            ],
        },
        2023: {
            "EXECUTIVE SUMMARY": [
                "FY2023 was a challenging year for Meridian Corp. While revenues grew 10% to Rs 9,240 crores, net profit declined sharply by 25.7% to Rs 421 crores, with net profit margin contracting from 6.75% to 4.6%. The profit decline was primarily driven by input cost inflation, significant one-time restructuring charges under the Meridian 2.0 programme, and higher interest costs on expansion borrowings. The current ratio declined to 1.79 from 2.0 in FY2022, reflecting increased short-term borrowings to fund elevated working capital requirements.",
                "Management has initiated the comprehensive Meridian 2.0 cost optimisation programme aimed at restoring EBITDA margins to 18-20% by FY2025 through plant consolidation, procurement renegotiation, and operational efficiency improvements.",
            ],
            "BUSINESS OVERVIEW": [
                "In FY2023, Meridian Corp continued to expand its manufacturing footprint with the commissioning of Phase 2 of the Pune greenfield facility. Total installed capacity increased to 5.0 million tonnes per annum. The company secured two large government contracts worth Rs 1,200 crores under the National Infrastructure Pipeline programme, providing multi-year revenue visibility.",
                "However, the transition year involved significant operational disruption. The closure of the legacy Nagpur and Surat facilities under the Meridian 2.0 programme resulted in production downtime and one-time costs. Inventory levels increased as production at the new Pune facility ramped up more gradually than anticipated, tying up working capital.",
            ],
            "MANAGEMENT DISCUSSION AND ANALYSIS": [
                "Revenue grew 10% to Rs 9,240 crores in FY2023, supported by two large government contracts and continued export demand. However, net profit fell sharply from Rs 567 crores in FY2022 to Rs 421 crores in FY2023, a decline of 25.7%, and net profit margin compressed from 6.75% to 4.6%.",
                "The profit decline was caused by three primary factors. First, input cost inflation: steel scrap prices increased 14% year-on-year, polymer prices rose 18%, and energy costs increased by 22%. These cost increases were only partially passed on to customers, as competitive pricing pressures in key markets prevented full cost recovery. Second, one-time restructuring charges of Rs 360 crores were incurred under the Meridian 2.0 plant consolidation programme, comprising voluntary retirement scheme payouts of Rs 180 crores for approximately 2,400 employees, write-down of plant and equipment of Rs 110 crores for the decommissioned Nagpur and Surat facilities, and relocation and retraining costs of Rs 70 crores. These restructuring charges are the primary reason operating expenses increased 42.9% from Rs 840 crores to Rs 1,200 crores. Third, interest expense increased to Rs 290 crores from Rs 252 crores in FY2022, reflecting additional borrowings of Rs 441 crores drawn for the Pune facility expansion and working capital financing.",
                "The current ratio declined to 1.79 from 2.0 in FY2022, primarily due to the increase in short-term debt from Rs 840 crores to Rs 1,232 crores to fund elevated inventory and receivables. Management expects working capital to normalise as Pune facility production ramps and inventory levels reduce in FY2024. The long-term debt-to-equity ratio of 1.5 is unchanged and remains within lender covenants.",
                "Looking ahead, the company has guided for revenue of Rs 10,200 crores in FY2024 and expects EBITDA margins to recover to 17% as the one-time restructuring costs are not expected to recur and the benefits of plant consolidation flow through.",
            ],
            "FINANCIAL HIGHLIGHTS": [
                "Revenue: Rs 9,240 crores (FY2022: Rs 8,400 crores, growth: 10.0%). Net Profit: Rs 421 crores (FY2022: Rs 567 crores, decline: -25.7%). Net Profit Margin: 4.6% (FY2022: 6.75%). EBITDA: Rs 1,572 crores (EBITDA margin: 17.0%). Return on Equity: 5.7%. Return on Assets: 2.3%. Debt-to-Equity Ratio: 1.5. Current Ratio: 1.79 (FY2022: 2.0). Earnings Per Share: Rs 14.0.",
            ],
            "RISK FACTORS": [
                "Commodity price risk remains the most significant risk facing Meridian Corp. Despite some moderation in steel scrap prices in late FY2023, polymer and energy prices remain elevated. The company's ability to pass through cost increases is constrained by market competition.",
                "Execution risk in the Meridian 2.0 programme: the plant consolidation is expected to complete by Q2 FY2024. Delays in commissioning the Pune facility at full capacity or in achieving targeted procurement savings could impair margin recovery.",
                "Liquidity risk: the increase in short-term debt and declining current ratio to 1.79 warrants monitoring. The company has undrawn working capital credit lines of Rs 800 crores, providing adequate headroom in the near term.",
                "Environmental compliance risk: the new Pune facility is subject to new-generation environmental compliance standards. Any production curtailment due to regulatory non-compliance could impact FY2024 revenues.",
                "Macroeconomic risk: any slowdown in domestic infrastructure spending or real estate activity would adversely impact demand for the company's construction materials and steel products.",
            ],
            "CORPORATE GOVERNANCE": [
                "In FY2023, Meridian Corp appointed an independent Chief Risk Officer reporting directly to the Board Risk Committee. The CRO has initiated a comprehensive enterprise risk management review, with particular focus on commodity price hedging strategy and working capital management practices. The company's statutory auditor raised an emphasis of matter regarding the one-time restructuring charges, noting that the classification and quantum of charges are subject to management estimates.",
            ],
        },
    },
}

SECTION_ORDER = [
    "EXECUTIVE SUMMARY",
    "BUSINESS OVERVIEW",
    "MANAGEMENT DISCUSSION AND ANALYSIS",
    "FINANCIAL HIGHLIGHTS",
    "RISK FACTORS",
    "CORPORATE GOVERNANCE",
]

# ── CSV generation ─────────────────────────────────────────────────────────────

def generate_csvs() -> None:
    """Write income_statement and balance_sheet CSVs for every company+year."""
    for company, years in FINANCIAL_DATA.items():
        for year, statements in years.items():
            for stmt_type, rows in statements.items():
                fname = CSV_DIR / f"{company}_{year}_{stmt_type}.csv"
                with open(fname, "w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerow(["line_item", "value_crores_inr"])
                    writer.writerows(rows)
                print(f"  [CSV] {fname.name}")

# ── PDF generation ─────────────────────────────────────────────────────────────

def _cover_flowables(company: str, year: int) -> list:
    display_name = company.replace("_", " ")
    return [
        Spacer(1, 2 * inch),
        Paragraph(display_name, TITLE_STYLE),
        Spacer(1, 0.2 * inch),
        Paragraph(f"Annual Report {year}", SUBTITLE_STYLE),
        Spacer(1, 0.15 * inch),
        Paragraph("All figures in Rs Crores unless stated otherwise", NOTE_STYLE),
        PageBreak(),
    ]


def _section_flowables(company: str, year: int) -> list:
    story = []
    sections = NARRATIVES[company][year]
    for i, section_name in enumerate(SECTION_ORDER, start=1):
        paragraphs = sections.get(section_name, [])
        if not paragraphs:
            continue
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cccccc")))
        story.append(Paragraph(f"{i}. {section_name}", HEADING_STYLE))
        for para_text in paragraphs:
            story.append(Paragraph(para_text, BODY_STYLE))
        story.append(Spacer(1, 0.1 * inch))
    return story


def generate_pdfs() -> None:
    """Write one PDF per company+year combination."""
    for company in NARRATIVES:
        for year in NARRATIVES[company]:
            fname = PDF_DIR / f"{company}_{year}_annual_report.pdf"
            doc = SimpleDocTemplate(
                str(fname),
                pagesize=A4,
                leftMargin=inch,
                rightMargin=inch,
                topMargin=inch,
                bottomMargin=inch,
            )
            story = _cover_flowables(company, year) + _section_flowables(company, year)
            doc.build(story)
            print(f"  [PDF] {fname.name}")

# ── Entry point ────────────────────────────────────────────────────────────────

def main() -> None:
    print("Generating CSVs...")
    generate_csvs()
    print("\nGenerating PDFs...")
    generate_pdfs()
    print(f"\nDone.")
    print(f"  CSVs -> {CSV_DIR}")
    print(f"  PDFs -> {PDF_DIR}")


if __name__ == "__main__":
    main()
