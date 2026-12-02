from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.returns_analysis import calculate_returns
from backend.volatility_analysis import calculate_volatility


def create_pdf_report(frame):
    output = BytesIO()
    doc = SimpleDocTemplate(output, pagesize=letter, title="NIFTY 50 Analytics Report")
    latest = frame.iloc[-1]
    returns = calculate_returns(frame)["summary"]
    volatility = calculate_volatility(frame)["summary"]
    styles = getSampleStyleSheet()
    story = [
        Paragraph("NIFTY 50 Market Analytics", styles["Title"]),
        Paragraph("Historical market analysis · ^NSEI · latest available data", styles["Normal"]),
        Spacer(1, 18),
        Paragraph("Market snapshot", styles["Heading2"]),
        _table([
            ["Metric", "Value"],
            ["Latest close", f"{latest['Close']:,.2f}"],
            ["Latest date", frame.index[-1].strftime("%d %b %Y")],
            ["History included", f"{len(frame):,} trading sessions"],
            ["Total return in selected history", f"{returns['total_return']:.2f}%"],
            ["Annualized volatility", f"{volatility['annualized_volatility']:.2f}%"],
            ["Volatility assessment", volatility["risk_level"]],
        ]),
        Spacer(1, 16),
        Paragraph("Returns overview", styles["Heading2"]),
        _table([
            ["Average daily", "Average monthly", "Positive days", "Negative days"],
            [f"{returns['average_daily']:.3f}%", f"{returns['average_monthly']:.2f}%",
             str(returns["positive_days"]), str(returns["negative_days"])],
        ]),
        Spacer(1, 12),
        Paragraph(volatility["interpretation"], styles["BodyText"]),
    ]
    doc.build(story)
    return output.getvalue()


def create_project_overview_pdf():
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import PageBreak

    output = BytesIO()
    doc = SimpleDocTemplate(
        output,
        pagesize=letter,
        leftMargin=0.62 * inch,
        rightMargin=0.62 * inch,
        topMargin=0.72 * inch,
        bottomMargin=0.62 * inch,
        title="NIFTY 50 Stock Market Analytics - Project Overview",
        author="NIFTY 50 Analytics Project Team",
    )
    navy = colors.HexColor("#12253a")
    teal = colors.HexColor("#138d71")
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="BriefTitle", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=24, leading=29, textColor=navy, alignment=TA_LEFT,
        spaceAfter=5,
    ))
    styles.add(ParagraphStyle(
        name="BriefSubtitle", parent=styles["Normal"], fontName="Helvetica",
        fontSize=10, leading=15, textColor=colors.HexColor("#5e7183"),
        spaceAfter=13,
    ))
    styles.add(ParagraphStyle(
        name="BriefSection", parent=styles["Heading2"], fontName="Helvetica-Bold",
        fontSize=13, leading=17, textColor=navy, spaceBefore=9, spaceAfter=5,
    ))
    styles.add(ParagraphStyle(
        name="BriefBody", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=9, leading=13, textColor=colors.HexColor("#344557"),
        spaceAfter=7,
    ))
    styles.add(ParagraphStyle(
        name="BriefCell", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=8, leading=11, textColor=colors.HexColor("#344557"),
    ))
    styles.add(ParagraphStyle(
        name="BriefHeaderCell", parent=styles["BriefCell"],
        fontName="Helvetica-Bold", textColor=colors.white,
    ))

    def brief_table(rows, widths):
        rendered = []
        for row_index, row in enumerate(rows):
            style = styles["BriefHeaderCell"] if row_index == 0 else styles["BriefCell"]
            rendered.append([Paragraph(str(cell), style) for cell in row])
        table = Table(rendered, colWidths=widths, repeatRows=1, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), navy),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#d8e0e8")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f6f8")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        return table

    def page_footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#d8e0e8"))
        canvas.line(doc.leftMargin, 0.43 * inch, letter[0] - doc.rightMargin, 0.43 * inch)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#6b7b8b"))
        canvas.drawString(doc.leftMargin, 0.27 * inch, "NIFTY 50 Analytics | Project P09 | Educational use")
        canvas.drawRightString(letter[0] - doc.rightMargin, 0.27 * inch, f"Page {document.page}")
        canvas.restoreState()

    story = [
        Paragraph("NIFTY 50 Stock Market Analytics", styles["BriefTitle"]),
        Paragraph("PROJECT OVERVIEW  |  P09  |  DATA ANALYTICS WITH PYTHON", styles["BriefSubtitle"]),
        brief_table([
            ["Project detail", "Information"],
            ["Project name", "NIFTY 50 Stock Market Analytics"],
            ["Dashboard branding", "NIFTY 50 Analytics"],
            ["Project ID / team", "P09 / 4 members"],
            ["Dataset", "Yahoo Finance daily history, ticker ^NSEI"],
            ["Core techniques", "Stock returns analysis and volatility analysis"],
        ], [1.55 * inch, 4.9 * inch]),
        Paragraph("What was built", styles["BriefSection"]),
        Paragraph(
            "A complete Flask web application that fetches and analyzes NIFTY 50 historical market data. "
            "It combines a Python analytics backend with a responsive dashboard, searchable market tables, "
            "interactive charts, and downloadable reports. The site labels prices as historical/latest "
            "available data; it does not claim to show real-time trading prices.",
            styles["BriefBody"],
        ),
        Paragraph("Pages in the application", styles["BriefSection"]),
        brief_table([
            ["Page", "Main purpose"],
            ["Overview", "Index snapshot, latest available close, previous close, daily move, high/low, returns and volatility."],
            ["Market Data", "Daily Open, High, Low, Close and Volume table with date filters, search, pagination and CSV export."],
            ["Returns", "Daily, weekly, monthly, annual and cumulative returns, positive/negative sessions and charts."],
            ["Volatility", "Daily and annualized volatility, 20/50-session rolling volatility, risk summary and peak/trough periods."],
            ["Explore (EDA)", "Price history, moving averages, monthly performance, return histogram, box plot and correlation heatmap."],
            ["Statistics", "Mean, median, standard deviation, variance, minimum, maximum, skewness and kurtosis."],
            ["Project", "Introduction, problem statement, objectives, methodology, technologies and editable team names."],
        ], [1.25 * inch, 5.2 * inch]),
        Paragraph("Main user features", styles["BriefSection"]),
        Paragraph(
            "Dark/light theme, responsive mobile navigation, date filtering, refresh action, CSV upload fallback, "
            "CSV download and PDF analysis export. Four team-member fields can be edited and are saved in the browser.",
            styles["BriefBody"],
        ),
        PageBreak(),
        Paragraph("Analytics and implementation", styles["BriefTitle"]),
        Paragraph("HOW THE DATA IS PROCESSED AND PRESENTED", styles["BriefSubtitle"]),
        Paragraph("Financial calculations", styles["BriefSection"]),
        brief_table([
            ["Measure", "Method"],
            ["Daily return", "Close-to-close percentage change: (today close / prior close - 1) x 100."],
            ["Weekly / monthly / annual", "Percentage change between the last available closing values in each period."],
            ["Cumulative return", "Compound daily returns across the selected historical period."],
            ["Volatility", "Standard deviation of daily returns; annualized using daily standard deviation x square root of 252."],
            ["Rolling risk", "20-session and 50-session rolling standard deviations, annualized for comparison."],
            ["Descriptive statistics", "Calculated for index closing prices and daily percentage returns; includes skewness and kurtosis."],
        ], [1.55 * inch, 4.9 * inch]),
        Paragraph("Data quality and source handling", styles["BriefSection"]),
        Paragraph(
            "The application requests daily ^NSEI data from Yahoo Finance through yfinance and caches successful "
            "results temporarily to reduce repeat requests. It removes invalid price rows, normalizes dates and "
            "removes duplicate dates. If Yahoo Finance is unavailable, users can upload a CSV containing "
            "Date, Open, High, Low, Close and Volume columns. Uploaded data is held in memory until the app restarts.",
            styles["BriefBody"],
        ),
        Paragraph("Technology stack", styles["BriefSection"]),
        brief_table([
            ["Layer", "Tools"],
            ["Backend / analytics", "Python, Flask, Pandas, NumPy, SciPy, yfinance"],
            ["Frontend / visualization", "HTML5, CSS3, JavaScript, Bootstrap 5, Chart.js, Font Awesome"],
            ["Exports", "CSV downloads and generated PDF reports (ReportLab)"],
        ], [1.55 * inch, 4.9 * inch]),
        Paragraph("Run the application on Windows", styles["BriefSection"]),
        Paragraph(
            "1. Open PowerShell in the NIFTY50_WEB_APP folder.<br/>"
            "2. Install dependencies: <font name='Courier'>python -m pip install -r requirements.txt</font><br/>"
            "3. Start the server: <font name='Courier'>python app.py</font><br/>"
            "4. Open <font name='Courier'>http://127.0.0.1:5000</font> in a browser. Keep the terminal open while using the site.",
            styles["BriefBody"],
        ),
        Paragraph("Testing and limitations", styles["BriefSection"]),
        Paragraph(
            "The project includes automated tests for pages, API responses, calculations, CSV upload and CSV/PDF "
            "exports. Market prices are historical/latest available and may be delayed. The analytics are for "
            "educational purposes only and are not investment advice.",
            styles["BriefBody"],
        ),
    ]
    doc.build(story, onFirstPage=page_footer, onLaterPages=page_footer)
    return output.getvalue()


def _table(rows):
    table = Table(rows, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#12253a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#d8e0e8")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
        ("PADDING", (0, 0), (-1, -1), 8),
    ]))
    return table
