"""Generates the official sample learning PDF: Introduction_to_Data_Visualization.pdf."""

from pathlib import Path
import fitz  # PyMuPDF

def generate_sample_pdf():
    output_path = Path(__file__).resolve().parent / "sample_docs" / "Introduction_to_Data_Visualization.pdf"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    doc = fitz.open()

    pages_data = [
        (
            "Chapter 1: Principles of Data Visualization & Bar Charts",
            "Data visualization is the graphical representation of information and statistical data. "
            "By using visual elements like charts, graphs, and maps, visualization tools provide an accessible way "
            "to see and understand trends, outliers, and patterns in official data.\n\n"
            "Bar Charts use categorical lengths along a common axis, providing superior visual comparison compared "
            "to angle judgments in pie charts. When comparing values across multiple discrete categories, especially "
            "with more than five categories, horizontal or vertical bar charts are the optimal standard. "
            "Each bar starts at a common zero baseline to prevent misleading exaggeration of differences between groups."
        ),
        (
            "Chapter 2: Pie Charts & Histograms",
            "A pie chart represents categorical proportions as slices of a circle that sum to 100%. "
            "While popular, pie charts are generally discouraged for more than five categories because human perception "
            "is poor at judging relative angles and area.\n\n"
            "Histograms display the underlying frequency distribution of a continuous variable by grouping values into adjacent bins. "
            "Unlike bar charts which display discrete categories with gaps, histograms have continuous adjacent bins with no gaps between them. "
            "A histogram is best used to show the distribution, spread, central tendency, and skewness of continuous numeric data like household expenditure or income."
        ),
        (
            "Chapter 3: Bivariate Analysis with Scatter Plots",
            "Scatter plots map bivariate observations on Cartesian coordinates to reveal correlation, trends, and clusters. "
            "Each point represents an individual observation defined by two continuous numerical variables: one on the horizontal X axis "
            "and one on the vertical Y axis.\n\n"
            "Scatter plots are essential for detecting linear and non-linear relationships, outliers that distort regressions, "
            "and natural clustering across administrative survey respondents."
        ),
        (
            "Chapter 4: Statistical Data Interpretation & Distortion",
            "Data interpretation requires distinguishing genuine trends from visual artifacts. "
            "Three-dimensional perspectives introduce visual distortion where perspective angles misrepresent proportional data values. "
            "In 3D pie or bar charts, closer elements appear artificially larger than identical elements in the background.\n\n"
            "Applying Gestalt principles of visual grouping—such as proximity, similarity, and continuity—facilitates immediate visual "
            "hierarchy and reduces cognitive load for policy decision-makers reviewing complex statistical summaries."
        ),
        (
            "Chapter 5: Official Statistics Release & Publication Integrity",
            "Integrity in official graphics requires honest zero baselines, explicit units of measure, and source citations. "
            "Truncating the vertical axis on bar charts magnifies small fluctuations and misleads readers about the scale of change.\n\n"
            "Every published official MoSPI statistical chart must include: a clear title, subtitle indicating geographic or reference period, "
            "labeled axes with exact units (e.g. Rupees in Crores, Percentage), sample weighting methodology note, and data source citations."
        )
    ]

    for title, content in pages_data:
        page = doc.new_page(width=595, height=842)  # A4 format
        # Insert title
        page.insert_text(
            fitz.Point(50, 70),
            title,
            fontsize=16,
            fontname="helv",
            color=(0.1, 0.2, 0.4)
        )
        # Insert body text in a formatted rectangle
        rect = fitz.Rect(50, 100, 545, 780)
        page.insert_textbox(
            rect,
            content,
            fontsize=11,
            fontname="helv",
            color=(0.15, 0.15, 0.15),
            lineheight=1.5
        )

    doc.save(str(output_path))
    doc.close()
    print(f"Sample PDF successfully generated at: {output_path}")

if __name__ == "__main__":
    generate_sample_pdf()
