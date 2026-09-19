"""Curriculum-aligned MoSPI Official Statistics and Data Science Assessment Question Bank.

Provides rich, distinct, psychometrically sound question pools indexed by (competency, difficulty).
All questions adhere to schema constraints: exactly 4 unique options, correct_option in 0..3,
non-empty thorough explanation, and framework-aligned competency/subcompetency tags.
"""

from typing import Any

QUESTION_BANK: dict[tuple[str, str], list[dict[str, Any]]] = {
    # =========================================================================
    # PYTHON (24 questions: 8 easy, 8 medium, 8 hard)
    # =========================================================================
    ("Python", "easy"): [
        {
            "question": "In Python, which built-in data structure is mutable, ordered, and allows duplicate elements?",
            "options": ["Tuple", "Set", "List", "FrozenSet"],
            "correct_option": 2,
            "competency": "Python",
            "subcompetency": "Python Basics",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "Python lists (defined with square brackets) are mutable, ordered sequences that allow duplicate items."
        },
        {
            "question": "Which Python built-in function is used to verify the data type of an imported survey variable before processing?",
            "options": ["typeof()", "type()", "dataType()", "inspect()"],
            "correct_option": 1,
            "competency": "Python",
            "subcompetency": "Python Basics",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "The type() function returns the object's class type (e.g., int, float, str) in standard Python."
        },
        {
            "question": "Which Python dictionary method safely retrieves a value for a given key without raising a KeyError if the key is absent?",
            "options": ["dict.fetch(key)", "dict.get(key, default)", "dict.find(key)", "dict.lookup(key)"],
            "correct_option": 1,
            "competency": "Python",
            "subcompetency": "Python Basics",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "The get() method returns the associated value or a specified default (None by default) if the key does not exist."
        },
        {
            "question": "How do you open a survey microdata CSV file for reading using Python's context manager to guarantee the file is properly closed?",
            "options": [
                "open('data.csv', mode='read') as f:",
                "with open('data.csv', 'r') as f:",
                "using open('data.csv') as f:",
                "file = open('data.csv').auto_close()"
            ],
            "correct_option": 1,
            "competency": "Python",
            "subcompetency": "Python Basics",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "The 'with open(...) as f:' context manager automatically closes the file stream even if exceptions occur during execution."
        },
        {
            "question": "Which string method in Python removes leading and trailing whitespaces from respondent text entries?",
            "options": ["str.clean()", "str.strip()", "str.trim()", "str.truncate()"],
            "correct_option": 1,
            "competency": "Python",
            "subcompetency": "Python Basics",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "strip() removes leading and trailing whitespaces (including newlines and tabs) from Python strings."
        },
        {
            "question": "Which operator is used in Python to calculate the integer floor division when grouping survey respondents into age brackets?",
            "options": ["Single slash (/)", "Double slash (//)", "Percent symbol (%)", "Caret symbol (^)"],
            "correct_option": 1,
            "competency": "Python",
            "subcompetency": "Python Basics",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "The '//' operator performs floor division, truncating the fractional part to the nearest lower integer."
        },
        {
            "question": "In Python, which keyword is used to handle exceptions gracefully when converting survey string responses into integers?",
            "options": ["catch", "try ... except", "check ... error", "rescue"],
            "correct_option": 1,
            "competency": "Python",
            "subcompetency": "Python Basics",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "Python uses try...except blocks to catch and handle runtime exceptions such as ValueError during numeric type casting."
        },
        {
            "question": "Which built-in Python function returns both the index and value when iterating through a list of district names?",
            "options": ["enumerate()", "zip()", "indexer()", "items()"],
            "correct_option": 0,
            "competency": "Python",
            "subcompetency": "Python Basics",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "enumerate() returns a counter alongside the value of an iterable as tuples (index, item)."
        }
    ],

    ("Python", "medium"): [
        {
            "question": "In Pandas, which method is best suited to replace missing values (NaN) in a survey column with the column median?",
            "options": [
                "df['income'].dropna()",
                "df['income'].fillna(df['income'].median())",
                "df['income'].replace(0)",
                "df['income'].isnull()"
            ],
            "correct_option": 1,
            "competency": "Python",
            "subcompetency": "NumPy and Pandas",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "The fillna() method accepts a summary statistic such as df['col'].median() to impute missing values cleanly."
        },
        {
            "question": "Which Pandas operation aggregates survey microdata by state and district to compute both count and average household expenditure?",
            "options": [
                "df.filter(['state', 'district']).sum()",
                "df.groupby(['state', 'district'])['expenditure'].agg(['count', 'mean'])",
                "df.sort_values(['state', 'district'])",
                "df.pivot_table(index='expenditure')"
            ],
            "correct_option": 1,
            "competency": "Python",
            "subcompetency": "NumPy and Pandas",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "groupby() with agg() allows multiple aggregate functions (count, mean) across grouped administrative hierarchies."
        },
        {
            "question": "When combining household demographic records with individual employment rosters on 'household_id', which Pandas function performs an SQL-like relational join?",
            "options": [
                "pd.concat([df1, df2], axis=1)",
                "pd.merge(df1, df2, on='household_id', how='left')",
                "df1.append(df2)",
                "df1.join_columns(df2)"
            ],
            "correct_option": 1,
            "competency": "Python",
            "subcompetency": "NumPy and Pandas",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "pd.merge() provides relational database join semantics (inner, left, right, outer) on specified key columns."
        },
        {
            "question": "In Pandas, how do you filter rows where household monthly income is between 25,000 and 75,000 inclusive?",
            "options": [
                "df.query('25000 <= income <= 75000')",
                "df[df['income'] == [25000, 75000]]",
                "df.filter(between=(25000, 75000))",
                "df.select('income in range 25000-75000')"
            ],
            "correct_option": 0,
            "competency": "Python",
            "subcompetency": "NumPy and Pandas",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "df.query('25000 <= income <= 75000') or boolean indexing with & evaluates compound interval conditions efficiently."
        },
        {
            "question": "Which Pandas method converts a string column representing survey interview dates into datetime objects?",
            "options": [
                "df['date'].astype('date')",
                "pd.to_datetime(df['date'], format='%Y-%m-%d')",
                "df['date'].parse_dates()",
                "pd.str_to_timestamp(df['date'])"
            ],
            "correct_option": 1,
            "competency": "Python",
            "subcompetency": "NumPy and Pandas",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "pd.to_datetime() converts diverse date strings into standardized datetime64[ns] Series objects."
        },
        {
            "question": "In Pandas, which method reshapes long-format survey indicator tables into wide-format matrices suitable for cross-tabulation?",
            "options": [
                "df.pivot_table(index='state', columns='indicator', values='score')",
                "df.stack()",
                "df.melt(id_vars='state')",
                "df.explode('indicator')"
            ],
            "correct_option": 0,
            "competency": "Python",
            "subcompetency": "NumPy and Pandas",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "pivot_table() reorganizes rows into columns with optional aggregation, converting long data into wide cross-tabulations."
        },
        {
            "question": "To downcast a 64-bit float survey weight column to 32-bit float to conserve memory in Pandas, which method should be used?",
            "options": [
                "df['weight'].to_lower()",
                "df['weight'] = df['weight'].astype('float32')",
                "df['weight'].shrink()",
                "pd.compress(df['weight'], bits=32)"
            ],
            "correct_option": 1,
            "competency": "Python",
            "subcompetency": "NumPy and Pandas",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "astype('float32') halves the memory footprint of floating-point columns from 8 bytes per record to 4 bytes."
        },
        {
            "question": "How do you detect the number of duplicate household records in a Pandas DataFrame based on district and household code?",
            "options": [
                "df.duplicated(subset=['district', 'hh_id']).sum()",
                "df.is_unique(['district', 'hh_id'])",
                "df.find_clones(['district', 'hh_id'])",
                "len(df.unique(['district', 'hh_id']))"
            ],
            "correct_option": 0,
            "competency": "Python",
            "subcompetency": "NumPy and Pandas",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "df.duplicated(subset=...).sum() returns a boolean Series indicating non-first duplicate rows and sums True counts."
        }
    ],

    ("Python", "hard"): [
        {
            "question": "When performing numerical transformations across millions of survey records in NumPy, why is vectorization preferred over standard Python loops?",
            "options": [
                "It translates Python syntax directly into HTML",
                "It executes compiled C loops and leverages contiguous memory blocks with SIMD hardware instructions",
                "It eliminates the need for RAM",
                "It converts numeric floats into categorical strings automatically"
            ],
            "correct_option": 1,
            "competency": "Python",
            "subcompetency": "NumPy and Pandas",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "NumPy vectorization executes optimized, compiled C loops avoiding Python interpreter overhead and utilizing hardware SIMD parallelization."
        },
        {
            "question": "To process a 50 GB administrative census dataset that exceeds available system RAM in Python, which approach is most effective?",
            "options": [
                "Read entirely with pd.read_csv() into a single object",
                "Use pd.read_csv() with chunksize parameter to process in manageable iterative streaming blocks",
                "Convert all integers to 64-bit strings",
                "Disable garbage collection"
            ],
            "correct_option": 1,
            "competency": "Python",
            "subcompetency": "NumPy and Pandas",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Chunked processing streams subsets of records into memory sequentially, keeping memory consumption constant regardless of dataset size."
        },
        {
            "question": "In Python, what is the primary architectural difference between Python's threading module and multiprocessing module when executing CPU-bound statistical simulations?",
            "options": [
                "Threading bypasses the Global Interpreter Lock (GIL) whereas multiprocessing does not",
                "Multiprocessing spawns separate OS processes with independent GILs and memory spaces, achieving true CPU parallelism",
                "Threading cannot share memory across threads",
                "Multiprocessing works only on macOS operating systems"
            ],
            "correct_option": 1,
            "competency": "Python",
            "subcompetency": "Python Basics",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Because CPython uses a Global Interpreter Lock (GIL), CPU-bound concurrency requires separate processes via multiprocessing to utilize multiple CPU cores."
        },
        {
            "question": "When storing tabular statistical microdata for high-speed analytical scanning in Python, why is Apache Parquet format superior to CSV?",
            "options": [
                "Parquet is plain text readable in basic text editors",
                "Parquet uses columnar storage with dictionary encoding and snappy compression, allowing column pruning and predicate pushdown",
                "Parquet files take longer to load but are encrypted by default",
                "Parquet eliminates all null values irreversibly"
            ],
            "correct_option": 1,
            "competency": "Python",
            "subcompetency": "NumPy and Pandas",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Columnar formats like Parquet store data by column rather than row, enabling query engines to skip unread columns and apply fast predicate filters."
        },
        {
            "question": "How can you optimize a heavy mathematical custom row-wise function over a Pandas Series without rewriting it in pure C?",
            "options": [
                "Use df.apply(axis=1) with standard lambda functions",
                "Compile the function with Numba's @jit(nopython=True) or vectorize with numpy.vectorize",
                "Convert the DataFrame to an XML string and evaluate with xpath",
                "Wrap the computation in recursive generator expressions"
            ],
            "correct_option": 1,
            "competency": "Python",
            "subcompetency": "NumPy and Pandas",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Numba compiles Python and NumPy code into native machine instructions via LLVM at runtime, achieving near C-level speeds for numeric loops."
        },
        {
            "question": "In Python's memory model, why does modifying a sliced DataFrame without .copy() frequently trigger a SettingWithCopyWarning?",
            "options": [
                "The DataFrame is corrupt and cannot be modified",
                "Pandas cannot guarantee whether the sliced object is a new copy or a view of the original memory buffer",
                "The column name contains invalid punctuation",
                "Pandas requires all slice operations to be asynchronous"
            ],
            "correct_option": 1,
            "competency": "Python",
            "subcompetency": "NumPy and Pandas",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "SettingWithCopyWarning warns that chained assignment may alter an unintended view or fail to modify the underlying parent DataFrame."
        },
        {
            "question": "Which Python profiling tool is best suited for identifying line-by-line CPU bottlenecks and memory consumption in data pipelines?",
            "options": [
                "line_profiler and memory_profiler",
                "math.sin() and math.cos()",
                "sys.version_info",
                "hashlib.sha256"
            ],
            "correct_option": 0,
            "competency": "Python",
            "subcompetency": "Python Basics",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "line_profiler measures execution time line-by-line, and memory_profiler tracks memory allocation increments per statement."
        },
        {
            "question": "When building an ETL pipeline that streams survey records from an API, how do generator functions (using 'yield') prevent memory exhaustion?",
            "options": [
                "Generators compress all data into a zip archive in memory",
                "Generators evaluate lazily, producing one item at a time on demand rather than buffering the entire dataset in RAM",
                "Generators run on a remote cloud GPU cluster automatically",
                "Generators bypass Python's object model"
            ],
            "correct_option": 1,
            "competency": "Python",
            "subcompetency": "Python Basics",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Lazy evaluation allows Python generators to yield items iteratively, maintaining O(1) auxiliary memory consumption regardless of stream size."
        }
    ],

    # =========================================================================
    # DATA VISUALIZATION (18 questions: 6 easy, 6 medium, 6 hard)
    # =========================================================================
    ("Data Visualization", "easy"): [
        {
            "question": "Which type of chart is most appropriate for displaying the percentage distribution of a categorical variable that sums to 100%?",
            "options": ["Scatter plot", "Pie chart or Donut chart", "Line graph", "Box plot"],
            "correct_option": 1,
            "competency": "Data Visualization",
            "subcompetency": "Chart Selection",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "A pie chart or donut chart represents parts of a whole where categories are mutually exclusive and sum to 100%."
        },
        {
            "question": "When creating a bar chart for official publication, what is the essential baseline requirement for the value axis?",
            "options": [
                "It must start at zero to avoid visual exaggeration of differences",
                "It must start at the minimum sample value",
                "It must be plotted on a logarithmic scale by default",
                "It should omit numerical tick marks"
            ],
            "correct_option": 0,
            "competency": "Data Visualization",
            "subcompetency": "Statistical Charts and Graphs",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "Bar charts rely on bar length from a common zero baseline; truncating the baseline exaggerates minor differences."
        },
        {
            "question": "When comparing continuous variables across more than seven distinct categories, which chart orientation is recommended?",
            "options": ["Vertical 3D cone chart", "Horizontal bar chart", "Radar chart", "Concentric pie rings"],
            "correct_option": 1,
            "competency": "Data Visualization",
            "subcompetency": "Chart Selection",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "Horizontal bar charts allow clear legible display of long category names without overlapping labels."
        },
        {
            "question": "Which visual attribute is most effective for encoding continuous quantitative values accurately according to graphical perception research?",
            "options": ["Color hue", "Position along a common aligned scale", "Color saturation", "Geometric shape"],
            "correct_option": 1,
            "competency": "Data Visualization",
            "subcompetency": "Statistical Charts and Graphs",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "Cleveland and McGill demonstrated that human perception is most accurate for position along a common scale, followed by length and angle."
        },
        {
            "question": "What is the primary function of a legend in a multi-series statistical chart?",
            "options": [
                "To explain the mathematical formula used for standard errors",
                "To decode visual variables such as colors, symbols, or linestyles representing categories",
                "To replace axis labels completely",
                "To display raw data tables beneath the graphic"
            ],
            "correct_option": 1,
            "competency": "Data Visualization",
            "subcompetency": "Statistical Charts and Graphs",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "A legend links aesthetic encodings (color, shape, dashing) back to data categories or series identifiers."
        },
        {
            "question": "Why should colorblind-accessible palettes (such as Viridis or ColorBrewer accessible schemes) be adopted in official statistical reports?",
            "options": [
                "They use less printer toner than standard RGB palettes",
                "They ensure visual distinctions are discernible by readers with red-green color vision deficiencies",
                "They make charts load faster on web browsers",
                "They force all charts into grayscale automatically"
            ],
            "correct_option": 1,
            "competency": "Data Visualization",
            "subcompetency": "Accessibility in Visualization",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "Accessible palettes ensure contrast and discriminability across various color vision deficiencies (protanopia, deuteranopia)."
        }
    ],

    ("Data Visualization", "medium"): [
        {
            "question": "When visualizing the distribution of continuous expenditure data with potential skewness, which chart best displays both median and interquartile range?",
            "options": ["Bar chart", "Pie chart", "Box plot (Box-and-Whisker)", "Radar chart"],
            "correct_option": 2,
            "competency": "Data Visualization",
            "subcompetency": "Statistical Charts and Graphs",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "A box plot clearly indicates the median, quartiles (IQR), and potential outlier observations for skewed continuous variables."
        },
        {
            "question": "In official multi-year survey reporting, why are line graphs preferred over discrete bar charts for time-series indicators?",
            "options": [
                "Line graphs indicate continuous temporal progression and rate of change between observation intervals",
                "Line graphs use fewer printer colors",
                "Line graphs eliminate the need for survey weights",
                "Line graphs hide seasonal fluctuations automatically"
            ],
            "correct_option": 0,
            "competency": "Data Visualization",
            "subcompetency": "Statistical Charts and Graphs",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "Continuous connecting lines convey chronological sequence, trends, inflection points, and rates of change over time."
        },
        {
            "question": "What is Edward Tufte's 'data-ink ratio' guideline in statistical visualization?",
            "options": [
                "Maximize the proportion of ink dedicated to displaying core data relative to non-essential decorative graphics",
                "Ensure every chart uses at least four distinct font families",
                "Add thick 3D shadows to all chart borders",
                "Use high-contrast colored backgrounds on all dashboards"
            ],
            "correct_option": 0,
            "competency": "Data Visualization",
            "subcompetency": "Data Interpretation",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "The data-ink ratio advocates eliminating chartjunk, excessive grids, and extraneous decoration so viewer focus remains on data."
        },
        {
            "question": "When plotting regional literacy rates across 36 states and union territories, which thematic map technique shades areas proportional to the statistical value?",
            "options": ["Choropleth map", "Cartogram with distorted borders", "Dot density map", "Flow line map"],
            "correct_option": 0,
            "competency": "Data Visualization",
            "subcompetency": "Statistical Charts and Graphs",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "A choropleth map uses sequential color shading of administrative boundaries to depict quantitative rates or densities."
        },
        {
            "question": "When comparing two series with vastly different numerical scales on the same time axis, why is using dual vertical axes discouraged in statistical standards?",
            "options": [
                "Dual axes double the file size of the digital image",
                "Arbitrary choice of scale baselines can mislead viewers into seeing false intersections or exaggerated correlations",
                "Screen readers cannot parse SVG images",
                "Printers refuse to print dual-axis charts"
            ],
            "correct_option": 1,
            "competency": "Data Visualization",
            "subcompetency": "Data Interpretation",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "Dual axes allow arbitrary scaling of either axis, enabling creators to manipulate visual slopes and imply deceptive relationships."
        },
        {
            "question": "What is the primary advantage of a faceted 'small multiples' display over a single densely cluttered overlay chart?",
            "options": [
                "Small multiples allow direct side-by-side comparison across sub-groups on identical scales without visual overlapping",
                "Small multiples take up less physical page space than a single chart",
                "Small multiples convert quantitative data into qualitative descriptions",
                "Small multiples eliminate the need for survey sampling weights"
            ],
            "correct_option": 0,
            "competency": "Data Visualization",
            "subcompetency": "Statistical Charts and Graphs",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "Small multiples repeat the same chart structure across categorical subsets using shared axes, preventing spaghetti-line clutter."
        }
    ],

    ("Data Visualization", "hard"): [
        {
            "question": "In official government dashboards, what is the primary purpose of applying Gestalt principles of visual grouping?",
            "options": [
                "To maximize color saturation across indicators",
                "To facilitate immediate visual hierarchy and reduce cognitive load for decision-makers",
                "To eliminate the need for axis labels and legends",
                "To force all metrics onto a single pie chart"
            ],
            "correct_option": 1,
            "competency": "Data Visualization",
            "subcompetency": "Dashboard Design",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Gestalt principles (proximity, similarity, continuity) guide users to naturally group related metrics, reducing cognitive processing time."
        },
        {
            "question": "How does three-dimensional perspective distortion systematically impair quantitative comparison in official statistical graphics?",
            "options": [
                "It alters the underlying database records permanently",
                "It introduces foreshortening where foreground angles and areas appear artificially magnified relative to background elements",
                "It restricts output exclusively to grayscale",
                "It requires specialized GPU hardware to render in web browsers"
            ],
            "correct_option": 1,
            "competency": "Data Visualization",
            "subcompetency": "Data Interpretation",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "3D projection angles skew human geometric area and length perception, misrepresenting true numerical ratios."
        },
        {
            "question": "When designing a choropleth map for population density across districts of unequal geographical area, why should raw population counts be normalized into rates?",
            "options": [
                "Raw counts bias perception toward large geographical districts regardless of actual population concentration",
                "Raw counts cannot be stored in floating-point format",
                "GIS software prohibits rendering integer values",
                "District boundaries change dynamically every month"
            ],
            "correct_option": 0,
            "competency": "Data Visualization",
            "subcompetency": "Statistical Charts and Graphs",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Large rural districts visually dominate choropleths; normalizing raw counts by area (density) or population (per capita) prevents spatial bias."
        },
        {
            "question": "Which statistical visualization technique effectively combines a kernel density estimate with a box plot to display multimodal distributions?",
            "options": ["Violin plot", "Radar chart", "Treemap", "Funnel chart"],
            "correct_option": 0,
            "competency": "Data Visualization",
            "subcompetency": "Statistical Charts and Graphs",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Violin plots show the full probability density of the data at different values along with internal quartile markers, revealing multimodality."
        },
        {
            "question": "When building an executive dashboard for National Indicator Framework monitoring, what is the optimal strategy for the '5-second rule' of visual design?",
            "options": [
                "Display 50 animated 3D charts simultaneously",
                "Position highest-priority KPI summaries at the top-left with immediate status indicators (green/amber/red) to convey critical state in seconds",
                "Hide all numerical values behind nested popup menus",
                "Require users to run custom SQL queries to view top-level indicators"
            ],
            "correct_option": 1,
            "competency": "Data Visualization",
            "subcompetency": "Dashboard Design",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Executive dashboards should present high-level headline metrics immediately following standard F-pattern visual reading hierarchy."
        },
        {
            "question": "What is the primary hazard of using rainbow (Jet/Spectral) colormaps in official continuous heatmaps and geospatial rasters?",
            "options": [
                "Rainbow colormaps lack perceptual uniformity, introducing artificial visual boundaries and non-linear perceived transitions",
                "Rainbow colormaps are trademarked and require licensing fees",
                "Rainbow colormaps cannot display negative numbers",
                "Rainbow colormaps cause browser rendering crashes"
            ],
            "correct_option": 0,
            "competency": "Data Visualization",
            "subcompetency": "Accessibility in Visualization",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Rainbow maps have uneven luminance profiles, creating false visual artifacts where colors transition sharply (e.g. yellow band) despite smooth data gradients."
        }
    ],

    # =========================================================================
    # DATA MANAGEMENT (18 questions: 6 easy, 6 medium, 6 hard)
    # =========================================================================
    ("Data Management", "easy"): [
        {
            "question": "Which SQL clause is used to filter aggregated group results rather than individual table rows?",
            "options": ["WHERE", "HAVING", "ORDER BY", "GROUP BY"],
            "correct_option": 1,
            "competency": "Data Management",
            "subcompetency": "SQL Querying",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "HAVING filters groups created by GROUP BY, whereas WHERE filters individual rows prior to grouping."
        },
        {
            "question": "What relational database constraint ensures that each survey respondent possesses a unique, non-null identification code?",
            "options": ["CHECK constraint", "FOREIGN KEY", "PRIMARY KEY", "INDEX"],
            "correct_option": 2,
            "competency": "Data Management",
            "subcompetency": "Database Fundamentals",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "A PRIMARY KEY uniquely identifies each row in a relational table and strictly forbids null values."
        },
        {
            "question": "Which SQL statement is used to remove all records from a temporary survey staging table while preserving its structural definition?",
            "options": ["DROP TABLE", "TRUNCATE TABLE", "REMOVE TABLE", "ALTER TABLE"],
            "correct_option": 1,
            "competency": "Data Management",
            "subcompetency": "SQL Querying",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "TRUNCATE TABLE quickly removes all rows from a table while leaving the schema and column definitions intact."
        },
        {
            "question": "In database normalization, what does First Normal Form (1NF) require regarding table columns?",
            "options": [
                "Every column must store atomic, indivisible values with no repeating groups or arrays",
                "Every table must have at least five foreign keys",
                "Tables must be partitioned by geographical zone",
                "All text columns must be encrypted"
            ],
            "correct_option": 0,
            "competency": "Data Management",
            "subcompetency": "Database Fundamentals",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "1NF requires that each column contains atomic (single) values and that each record is uniquely identifiable."
        },
        {
            "question": "Which SQL keyword is used to eliminate duplicate rows from a query result set?",
            "options": ["DISTINCT", "UNIQUE", "DIFFERENT", "FILTER"],
            "correct_option": 0,
            "competency": "Data Management",
            "subcompetency": "SQL Querying",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "SELECT DISTINCT removes duplicate rows from query projection results."
        },
        {
            "question": "What is the purpose of a database foreign key constraint?",
            "options": [
                "To enforce referential integrity between child and parent tables",
                "To accelerate mathematical multiplication",
                "To compress image attachments in binary columns",
                "To assign automated passwords to database users"
            ],
            "correct_option": 0,
            "competency": "Data Management",
            "subcompetency": "Database Fundamentals",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "Foreign keys enforce referential integrity by ensuring that child table keys point to valid existing rows in the referenced parent table."
        }
    ],

    ("Data Management", "medium"): [
        {
            "question": "In official statistical data management, what does the Generic Statistical Business Process Model (GSBPM) standard define?",
            "options": [
                "The hardware specifications for government mainframes",
                "A structured lifecycle phase model from Specify Needs through Dissemination and Evaluation",
                "The exact SQL dialect mandated for census tables",
                "A tax calculation algorithm for state revenues"
            ],
            "correct_option": 1,
            "competency": "Data Management",
            "subcompetency": "Data Quality Frameworks",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "GSBPM describes and defines the set of business processes needed to produce official statistics (Specify Needs, Design, Build, Collect, Process, Analyse, Disseminate, Evaluate)."
        },
        {
            "question": "Which normal form is achieved when all attributes depend strictly on the primary key and not on any non-key attributes (eliminating transitive dependency)?",
            "options": ["First Normal Form (1NF)", "Second Normal Form (2NF)", "Third Normal Form (3NF)", "Fifth Normal Form (5NF)"],
            "correct_option": 2,
            "competency": "Data Management",
            "subcompetency": "Database Fundamentals",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "3NF removes transitive dependencies where non-key columns depend on other non-key columns, preventing update anomalies."
        },
        {
            "question": "In relational query optimization, what type of index structure is standard for point lookups and range queries on numerical survey columns?",
            "options": ["B-Tree (Balanced Tree) index", "Hash index", "Spatial R-Tree", "Bitmap index exclusively"],
            "correct_option": 0,
            "competency": "Data Management",
            "subcompetency": "Database Fundamentals",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "B-Tree indexes maintain sorted keys allowing efficient logarithmic search, range scans (<, >), and ordered retrieval."
        },
        {
            "question": "What is the primary role of an ETL (Extract, Transform, Load) staging area in official data warehousing?",
            "options": [
                "To serve as the final public reporting dashboard",
                "To clean, validate, and standardize heterogeneous source data without impacting operational transactional systems",
                "To archive paper questionnaire scans",
                "To compute annual employee payroll"
            ],
            "correct_option": 1,
            "competency": "Data Management",
            "subcompetency": "Data Quality Frameworks",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "A staging area isolates source systems, facilitating heavy data cleansing, deduplication, and transformation prior to warehouse loading."
        },
        {
            "question": "Which SQL window function assigns a sequential integer to rows within a partition starting at 1 based on ordering criteria?",
            "options": ["ROW_NUMBER()", "RANK()", "DENSE_RANK()", "LEAD()"],
            "correct_option": 0,
            "competency": "Data Management",
            "subcompetency": "SQL Querying",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "ROW_NUMBER() generates a continuous, unique sequential integer (1, 2, 3...) for each row within its partition."
        },
        {
            "question": "In official metadata management, what is the function of a Data Dictionary?",
            "options": [
                "To translate survey text into foreign languages automatically",
                "To define variable names, data types, valid measurement ranges, code lists, and collection methodologies",
                "To store database administrator passwords",
                "To compress raw CSV files into zip archives"
            ],
            "correct_option": 1,
            "competency": "Data Management",
            "subcompetency": "Metadata Standards",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "A data dictionary provides centralized structural and semantic metadata explaining every variable's format, definition, and allowable values."
        }
    ],

    ("Data Management", "hard"): [
        {
            "question": "In high-concurrency government data registries, what does Write-Ahead Logging (WAL) ensure during sudden power or system failure?",
            "options": [
                "Immediate deletion of uncommitted temporary tables",
                "Atomicity and Durability by guaranteeing log records are persisted to disk before data pages are updated",
                "Conversion of relational rows into flat text files",
                "Automatic load balancing across public networks"
            ],
            "correct_option": 1,
            "competency": "Data Management",
            "subcompetency": "Database Fundamentals",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "WAL guarantees that changes are committed in an append-only log on non-volatile storage before data buffer flushes, ensuring ACID recovery."
        },
        {
            "question": "Under the Statistical Data and Metadata eXchange (SDMX) standard, what is the role of a Data Structure Definition (DSD)?",
            "options": [
                "It specifies database index cache sizes",
                "It defines dimensions, attributes, and measures specifying the structural metadata of statistical datasets",
                "It encrypts network packets using RSA keys",
                "It schedules daily automated database backups"
            ],
            "correct_option": 1,
            "competency": "Data Management",
            "subcompetency": "Metadata Standards",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "A DSD defines the formal multidimensional schema (dimensions, primary measure, and descriptive attributes) of an SDMX statistical dataset."
        },
        {
            "question": "In database transaction management, what phenomenon does the 'Serializable' isolation level prevent that 'Repeatable Read' permits?",
            "options": ["Dirty reads", "Non-repeatable reads", "Phantom reads", "Lost updates"],
            "correct_option": 2,
            "competency": "Data Management",
            "subcompetency": "Database Fundamentals",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Serializable isolation guarantees transactions execute as if strictly serial, preventing phantom rows from appearing during range queries."
        },
        {
            "question": "In enterprise data lake architectures, how does the Delta Lake / Apache Iceberg table format provide ACID guarantees over cloud object storage?",
            "options": [
                "By maintaining a serialized transaction log that tracks atomic version commits and snapshot isolation over immutable parquet files",
                "By converting all parquet files into a single sqlite database",
                "By disabling concurrent read access permanently",
                "By storing all tables in RAM memory buffers"
            ],
            "correct_option": 0,
            "competency": "Data Management",
            "subcompetency": "Database Fundamentals",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Table formats like Iceberg and Delta use JSON/Avro transaction logs and manifests to provide snapshot isolation, rollbacks, and atomic writes."
        },
        {
            "question": "Under MoSPI's Data Quality Assessment Framework (NDQAF), what are the core dimensions evaluated for statistical product quality?",
            "options": [
                "Font size, page count, binding material, and printer model",
                "Relevance, accuracy, reliability, timeliness, punctuality, accessibility, clarity, and comparability",
                "CPU clock speed, network bandwidth, disk revolutions, and RAM latency",
                "Number of staff members, office square footage, and budget allocation"
            ],
            "correct_option": 1,
            "competency": "Data Management",
            "subcompetency": "Data Quality Frameworks",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "NDQAF aligns with UN National Quality Assurance Frameworks, assessing statistical outputs across accuracy, timeliness, accessibility, and coherence."
        },
        {
            "question": "When designing a Slowly Changing Dimension Type 2 (SCD2) table in a statistical data warehouse, how are historical attribute changes tracked?",
            "options": [
                "By overwriting previous values in place",
                "By inserting a new record with effective start date, end date, and current flag while preserving the historical row unchanged",
                "By appending changes as a JSON array into a single text cell",
                "By creating a completely new database table every time a value changes"
            ],
            "correct_option": 1,
            "competency": "Data Management",
            "subcompetency": "Database Fundamentals",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "SCD2 retains full history by inserting a new version record with validity date ranges (start_date, end_date) and an is_current indicator."
        }
    ],

    # =========================================================================
    # STATISTICAL ANALYSIS (18 questions: 6 easy, 6 medium, 6 hard)
    # =========================================================================
    ("Statistical Analysis", "easy"): [
        {
            "question": "In a sample survey with a highly skewed household income distribution, which measure of central tendency provides the most robust typical value?",
            "options": ["Arithmetic Mean", "Median", "Geometric Mean", "Range"],
            "correct_option": 1,
            "competency": "Statistical Analysis",
            "subcompetency": "Descriptive Statistics",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "The median is robust against extreme outliers and severe skewness, making it preferable to the mean for income and expenditure data."
        },
        {
            "question": "Which metric measures the spread of survey observations around the sample mean in the same units as the original data?",
            "options": ["Variance", "Standard Deviation", "Coefficient of Variation", "Skewness"],
            "correct_option": 1,
            "competency": "Statistical Analysis",
            "subcompetency": "Descriptive Statistics",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "Standard deviation is the square root of variance, returning the dispersion measure to the original scale and units."
        },
        {
            "question": "What is the probability of an impossible event in statistical probability theory?",
            "options": ["1.0 (Certain event)", "0.0 (Impossible event)", "-1.0 (Invalid probability)", "0.5 (Equally likely event)"],
            "correct_option": 1,
            "competency": "Statistical Analysis",
            "subcompetency": "Descriptive Statistics",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "In Kolmogorov probability axioms, the probability of an impossible event is strictly 0."
        },
        {
            "question": "Which sampling technique gives every household in a defined sampling frame an equal, non-zero chance of selection?",
            "options": ["Convenience sampling", "Simple Random Sampling (SRS)", "Purposive quota sampling", "Snowball sampling"],
            "correct_option": 1,
            "competency": "Statistical Analysis",
            "subcompetency": "Sampling",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "Simple Random Sampling without or with replacement ensures every population element has an identical probability of inclusion."
        },
        {
            "question": "In a normal distribution, approximately what percentage of observations fall within plus or minus two standard deviations from the mean?",
            "options": ["68.2%", "95.4%", "99.7%", "50.0%"],
            "correct_option": 1,
            "competency": "Statistical Analysis",
            "subcompetency": "Descriptive Statistics",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "Under the empirical rule for normal distributions, ~68.2% fall within 1 SD, ~95.4% within 2 SDs, and ~99.7% within 3 SDs."
        },
        {
            "question": "What does a Pearson correlation coefficient (r) of -0.85 indicate between two socioeconomic indicators?",
            "options": [
                "A strong positive linear association",
                "A strong negative linear association",
                "No relationship whatsoever",
                "A calculation error because correlation cannot be negative"
            ],
            "correct_option": 1,
            "competency": "Statistical Analysis",
            "subcompetency": "Descriptive Statistics",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "Correlation ranges between -1 and +1; a value of -0.85 indicates a strong inverse linear relationship."
        }
    ],

    ("Statistical Analysis", "medium"): [
        {
            "question": "In hypothesis testing, if an empirical p-value of 0.012 is obtained against a chosen alpha level of 0.05, what is the proper conclusion?",
            "options": [
                "Accept the null hypothesis as proven true",
                "Reject the null hypothesis as evidence indicates statistically significant effect at 5% level",
                "Increase sample size until p exceeds 0.05",
                "Discard the dataset as corrupted"
            ],
            "correct_option": 1,
            "competency": "Statistical Analysis",
            "subcompetency": "Hypothesis Testing",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "When p < alpha, the observed sample result is unlikely under the null hypothesis, warranting rejection of H0."
        },
        {
            "question": "What type of statistical error is committed when a testing procedure rejects a null hypothesis that is actually true?",
            "options": ["Type I error (False Positive)", "Type II error (False Negative)", "Standard Error", "Sampling bias"],
            "correct_option": 0,
            "competency": "Statistical Analysis",
            "subcompetency": "Hypothesis Testing",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "A Type I error occurs when the researcher falsely rejects a true null hypothesis (probability denoted by alpha)."
        },
        {
            "question": "When estimating parameters from a stratified sample, why is Neyman optimum allocation applied across strata?",
            "options": [
                "To allocate larger sample shares to strata with larger sizes and greater internal variance to minimize overall estimator variance",
                "To assign an identical sample size to every stratum regardless of size",
                "To eliminate all non-response in rural strata",
                "To restrict data collection exclusively to urban zones"
            ],
            "correct_option": 0,
            "competency": "Statistical Analysis",
            "subcompetency": "Sampling",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "Neyman allocation distributes sample size proportional to stratum size multiplied by stratum standard deviation (N_h * S_h)."
        },
        {
            "question": "In ordinary least squares (OLS) linear regression, what does the R-squared (coefficient of determination) quantify?",
            "options": [
                "The proportion of variation in the dependent variable explained by the explanatory variables in the model",
                "The statistical significance of the y-intercept",
                "The standard error of measurement in survey collection",
                "The probability that the slope coefficient is equal to zero"
            ],
            "correct_option": 0,
            "competency": "Statistical Analysis",
            "subcompetency": "Descriptive Statistics",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "R-squared measures the percentage of total variance in the response variable accounted for by the linear model."
        },
        {
            "question": "What is the primary assumption underlying Student's two-sample independent t-test for comparing average wages?",
            "options": [
                "The populations are normally distributed and samples are independently drawn",
                "All wage values must be positive integers without decimals",
                "The sample size must be greater than one million records",
                "Both groups must have identical sample sizes"
            ],
            "correct_option": 0,
            "competency": "Statistical Analysis",
            "subcompetency": "Hypothesis Testing",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "Two-sample t-test assumes independent observations, approximately normal distributions within groups, and continuous measurement scale."
        },
        {
            "question": "In official price statistics, what formula computes the Consumer Price Index (CPI) using base-period expenditure weights?",
            "options": [
                "Laspeyres Price Index formula",
                "Paasche Price Index formula",
                "Fisher Ideal Index formula",
                "Marshall-Edgeworth Index formula"
            ],
            "correct_option": 0,
            "competency": "Statistical Analysis",
            "subcompetency": "Price Statistics",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "The Laspeyres index uses fixed base-period quantities/weights: sum(P_t * Q_0) / sum(P_0 * Q_0) * 100."
        }
    ],

    ("Statistical Analysis", "hard"): [
        {
            "question": "In complex multi-stage cluster surveys, what does the Design Effect (DEFF) quantify?",
            "options": [
                "The total monetary cost per completed schedule",
                "The ratio of the variance of an estimator under the complex design to the variance under simple random sampling of the same size",
                "The proportion of non-respondents in rural enumeration blocks",
                "The software execution speed of survey tabulation"
            ],
            "correct_option": 1,
            "competency": "Statistical Analysis",
            "subcompetency": "Sampling",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "DEFF = Var_complex / Var_srs, measuring the inflation of variance due to clustering and unequal weighting relative to simple random sampling."
        },
        {
            "question": "When adjusting quarterly National Accounts time series for calendar and seasonal variation, what is the core objective of the X-13ARIMA-SEATS algorithm?",
            "options": [
                "To extrapolate future annual tax revenues",
                "To decompose the series into trend-cycle, seasonal, and irregular components to reveal underlying economic momentum",
                "To eliminate all zero values from accounting ledgers",
                "To convert quarterly nominal GVA into USD equivalents"
            ],
            "correct_option": 1,
            "competency": "Statistical Analysis",
            "subcompetency": "National Accounts",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Seasonal adjustment decomposes observed time series to remove recurring calendar/seasonal noise, exposing genuine trend-cycle movements."
        },
        {
            "question": "When multi-stage sample weights require adjustment for differential non-response and alignment with external census demographic margins, which method is applied?",
            "options": [
                "Calibration / Generalized Raking Ratio weighting",
                "Simple unweighted sample pooling",
                "Random deletion of non-responding households",
                "Replacing weights with respondents' telephone numbers"
            ],
            "correct_option": 0,
            "competency": "Statistical Analysis",
            "subcompetency": "Sampling",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Calibration / raking adjusts sampling weights by minimizing distance to base weights subject to matching known population marginal totals."
        },
        {
            "question": "In econometric time-series modeling of official macro-indicators, why must unit root non-stationarity be tested using Augmented Dickey-Fuller (ADF)?",
            "options": [
                "To prevent spurious regression where independent non-stationary series exhibit artificially high R-squared and t-statistics",
                "To convert annual figures into weekly figures",
                "To eliminate negative GDP growth numbers",
                "To avoid rounding errors in spreadsheet calculations"
            ],
            "correct_option": 0,
            "competency": "Statistical Analysis",
            "subcompetency": "National Accounts",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Regressing non-stationary series on each other can yield spurious correlations and invalid standard inference unless cointegrated."
        },
        {
            "question": "In Small Area Estimation (SAE) for official district-level poverty mapping, what is the structure of the Fay-Herriot area-level model?",
            "options": [
                "A linear mixed model combining direct survey estimates with area-level census covariates using area-specific random effects",
                "A simple linear regression ignoring survey sampling variance",
                "A deterministic rule assigning state averages to all constituent districts",
                "A k-means clustering model with three clusters"
            ],
            "correct_option": 0,
            "competency": "Statistical Analysis",
            "subcompetency": "Sampling",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "The Fay-Herriot model links direct survey estimates to auxiliary administrative data via fixed effects and area random effects, shrinking noisy estimates toward the model mean."
        },
        {
            "question": "Under Generalized Linear Models (GLM), which distribution and link function are appropriate for modeling discrete count data with severe overdispersion?",
            "options": [
                "Negative Binomial distribution with log link function",
                "Standard Poisson distribution with identity link function",
                "Gaussian distribution with logit link function",
                "Bernoulli distribution with probit link function"
            ],
            "correct_option": 0,
            "competency": "Statistical Analysis",
            "subcompetency": "Hypothesis Testing",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Negative Binomial models include an extra dispersion parameter that accommodates variance exceeding the mean, common in event counts."
        }
    ],

    # =========================================================================
    # COMMUNICATION (15 questions: 5 easy, 5 medium, 5 hard)
    # =========================================================================
    ("Communication", "easy"): [
        {
            "question": "What is the primary objective of an Executive Summary in an official statistical release?",
            "options": [
                "To display every raw survey table in full detail",
                "To communicate core findings, trends, and implications concisely to non-technical decision-makers",
                "To list full names of all field enumerators",
                "To provide computer code used in compilation"
            ],
            "correct_option": 1,
            "competency": "Communication",
            "subcompetency": "Report Writing",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "The executive summary distills key indicators and insights for high-level officials who require rapid understanding."
        },
        {
            "question": "When drafting an official statistical press bulletin, where should the most vital headline finding be positioned?",
            "options": [
                "In the final footnote on the last page",
                "In the very first paragraph following the inverted pyramid journalism principle",
                "In an encrypted appendix attachment",
                "In the table of contents"
            ],
            "correct_option": 1,
            "competency": "Communication",
            "subcompetency": "Report Writing",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "The inverted pyramid structure places essential findings first, followed by supporting context and detailed methodology."
        },
        {
            "question": "What is the recommended practice when presenting large numbers (e.g., population or expenditure in billions) to the public?",
            "options": [
                "Round sensibly to one or two decimal places in readable units (e.g. '1.42 billion') with definitions",
                "Print numbers to 12 decimal places without separators",
                "Omit all numbers and use only adjectives",
                "Convert all figures into Roman numerals"
            ],
            "correct_option": 0,
            "competency": "Communication",
            "subcompetency": "Briefing Note Preparation",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "Sensible rounding and clear units (crores, millions, billions) make large quantitative estimates digestible without sacrificing accuracy."
        },
        {
            "question": "Why must an official statistical release always include explicit citation of data sources and collection dates?",
            "options": [
                "To ensure transparency, traceability, and institutional credibility for public users",
                "To consume mandatory empty white space on the document",
                "To prevent other agencies from ever reading the report",
                "To comply with copyright laws of commercial publishers"
            ],
            "correct_option": 0,
            "competency": "Communication",
            "subcompetency": "Report Writing",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "Clear attribution of sources, survey rounds, and reference periods allows users to evaluate freshness, methodology, and reliability."
        },
        {
            "question": "In official correspondence, what tone should be maintained when addressing statistical discrepancies raised by state departments?",
            "options": [
                "Defensive and dismissive of state feedback",
                "Objective, professional, evidence-based, and collaborative",
                "Aggressive and confrontational",
                "Informal and colloquial"
            ],
            "correct_option": 1,
            "competency": "Communication",
            "subcompetency": "Stakeholder Consultation",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "Professional civil service communication requires objective, courteous, and methodologically sound engagement with state partners."
        }
    ],

    ("Communication", "medium"): [
        {
            "question": "When presenting statistical survey results to non-technical executive policymakers, what is the best practice for communicating statistical uncertainty?",
            "options": [
                "Omit all references to margin of error or sample limitations",
                "Present concise confidence intervals or qualitative confidence tiers alongside plain-language implications",
                "Include full LaTeX derivation equations in the executive summary",
                "Declare all sample estimates to be absolute census counts"
            ],
            "correct_option": 1,
            "competency": "Communication",
            "subcompetency": "Briefing Note Preparation",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "Communicating uncertainty through plain-language ranges or qualitative reliability bands enables sound evidence-based decision-making without technical obfuscation."
        },
        {
            "question": "When preparing a ministerial briefing note on fluctuating inflation figures, what structure maximizes impact?",
            "options": [
                "Issue Summary, Current Status & Trends, Contributing Factors, and Policy Implications",
                "Raw SAS log outputs without narrative explanation",
                "A chronological diary of meetings held by the committee",
                "An alphabetical list of all consumer goods priced in the market"
            ],
            "correct_option": 0,
            "competency": "Communication",
            "subcompetency": "Briefing Note Preparation",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "Structured briefing notes present the issue, current data, causative analysis, and actionable policy context clearly for ministers."
        },
        {
            "question": "How should statistical officers handle media inquiries regarding preliminary estimates subject to subsequent revision?",
            "options": [
                "Refuse to answer any calls from the press",
                "Clearly state the provisional status, explain standard revision policies, and highlight upcoming final release schedules",
                "Guarantee that preliminary figures will never change under any circumstances",
                "Provide alternative personal estimates not cleared by the ministry"
            ],
            "correct_option": 1,
            "competency": "Communication",
            "subcompetency": "Stakeholder Consultation",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "Transparently communicating revision policies builds public trust and manages expectations about provisional statistical updates."
        },
        {
            "question": "In inter-agency statistical committees, what is the most effective approach to resolve conflicting domain terminology across ministries?",
            "options": [
                "Adopt an internationally recognized standard (e.g. UN / MoSPI metadata standard) and document crosswalk concordance tables",
                "Demand that all other ministries stop collecting statistics",
                "Ignore the terminology divergence and publish conflicting figures",
                "Select terms randomly using lottery draws"
            ],
            "correct_option": 0,
            "competency": "Communication",
            "subcompetency": "Stakeholder Consultation",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "Developing standardized glossaries and concordance tables harmonizes operational definitions across administrative departments."
        },
        {
            "question": "When disseminating microdata to academic researchers, what accompanying documentation is critical for responsible usage?",
            "options": [
                "Full survey design metadata, anonymization protocols, codebooks, and sample weighting instructions",
                "Only the raw data file with no headers or explanation",
                "The source code of the database server operating system",
                "A list of confidential respondent contact numbers"
            ],
            "correct_option": 0,
            "competency": "Communication",
            "subcompetency": "Report Writing",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "Comprehensive codebooks, weighting documentation, and sampling descriptions enable researchers to analyze microdata accurately without misinterpretation."
        }
    ],

    ("Communication", "hard"): [
        {
            "question": "When parliamentary committees question diverging growth figures between quarterly GVA and annual ASI estimates, what is the methodologically sound response?",
            "options": [
                "Admit that one of the surveys is completely fabricated",
                "Explain the difference in scope, coverage (enterprise vs establishment), price deflators, and data source timeliness between indicators",
                "Alter the numbers to match immediately",
                "Refuse to disclose compilation metadata"
            ],
            "correct_option": 1,
            "competency": "Communication",
            "subcompetency": "Stakeholder Consultation",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Statistical integrity demands transparent methodological explanation of differences in coverage, timing, and deflators across official sources."
        },
        {
            "question": "In high-stakes public controversies regarding survey methodology, what communication strategy protects official statistical credibility?",
            "options": [
                "Releasing detailed technical methodology papers, inviting independent expert peer review, and maintaining open public release schedules",
                "Suing critics and suppressing academic discourse",
                "Cancelling all future survey rounds indefinitely",
                "Deleting past releases from official portals"
            ],
            "correct_option": 0,
            "competency": "Communication",
            "subcompetency": "Stakeholder Consultation",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Under the UN Fundamental Principles of Official Statistics, professional independence and transparent methodological disclosure safeguard trust."
        },
        {
            "question": "When communicating statistical revision policies across international bodies (IMF/World Bank), what standard governance documentation is required?",
            "options": [
                "A formal National Summary Data Page (NSDP) under the Special Data Dissemination Standard (SDDS) detailing advance release calendars and revision cycles",
                "Informal personal email exchanges with embassy representatives",
                "Unpublished internal memos without public timestamps",
                "Quarterly press conferences held without release materials"
            ],
            "correct_option": 0,
            "competency": "Communication",
            "subcompetency": "Report Writing",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "SDDS compliance requires countries to publish standardized Advance Release Calendars (ARC) and explicit metadata outlining revision policies."
        },
        {
            "question": "How should statistical leaders synthesize complex econometric model forecasts for cabinet ministers under tight decision-making windows?",
            "options": [
                "Provide a 1-page visual executive dashboard highlighting baseline, optimistic, and conservative scenarios with key policy triggers",
                "Submit 500 pages of unformatted R code outputs",
                "Deliver oral opinions without any supporting empirical documentation",
                "Decline to provide forecasts until all future data is observed"
            ],
            "correct_option": 0,
            "competency": "Communication",
            "subcompetency": "Briefing Note Preparation",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Cabinet-level decision makers need scenario analysis framed around explicit policy levers and confidence bounds rather than technical equations."
        },
        {
            "question": "When presenting sensitive demographic or poverty survey statistics that may be politicized in elections, what ethical boundary must official statisticians uphold?",
            "options": [
                "Adhere strictly to pre-announced release calendars regardless of political cycles, presenting objective evidence without partisanship",
                "Delay releases until after elections to avoid political debate",
                "Re-weight the sample to achieve politically favorable outcomes",
                "Alter headline definitions to soften negative economic indicators"
            ],
            "correct_option": 0,
            "competency": "Communication",
            "subcompetency": "Stakeholder Consultation",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Fundamental Principle 2 of Official Statistics mandates impartiality and equal access: statistics must be released according to objective professional schedules without political interference."
        }
    ],

    # =========================================================================
    # SURVEY DESIGN (12 questions: 4 easy, 4 medium, 4 hard)
    # =========================================================================
    ("Survey Design", "easy"): [
        {
            "question": "What is the primary document containing the questions administered to respondents during a field statistical survey?",
            "options": ["Survey Schedule or Questionnaire", "Cadre Ledger", "Sampling Frame", "Budget Statement"],
            "correct_option": 0,
            "competency": "Survey Design",
            "subcompetency": "Questionnaire Design",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "The questionnaire or survey schedule contains structured items, instructions, and skip logic administered to respondents."
        },
        {
            "question": "What is the complete list of all eligible sampling units from which a statistical sample is drawn called?",
            "options": ["Sampling Frame", "Census Registry", "Quota Roster", "Cluster Matrix"],
            "correct_option": 0,
            "competency": "Survey Design",
            "subcompetency": "Sampling Design",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "A sampling frame is the actual list or operational representation of the target population from which units are sampled."
        },
        {
            "question": "Why is a pilot survey (pre-test) conducted before deploying a large-scale nationwide survey?",
            "options": [
                "To test questionnaire clarity, skip logic, interview duration, and field logistical feasibility",
                "To publish early national estimates to the media",
                "To award promotions to field enumerators",
                "To exhaust the annual survey operational budget"
            ],
            "correct_option": 0,
            "competency": "Survey Design",
            "subcompetency": "Pilot Testing",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "Pre-testing identifies ambiguous questions, timing issues, translation errors, and logistical bottlenecks prior to main fieldwork."
        },
        {
            "question": "What is Computer-Assisted Personal Interviewing (CAPI)?",
            "options": [
                "Data collection using digital tablets or mobile devices with built-in validation checks during face-to-face interviews",
                "Interviews conducted entirely by telephone without human involvement",
                "Postal mail questionnaires scanned by optical character readers",
                "Autonomous drone surveillance of agricultural fields"
            ],
            "correct_option": 0,
            "competency": "Survey Design",
            "subcompetency": "Data Collection Methods",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "CAPI replaces paper schedules with digital devices, enabling real-time validation checks, GPS tagging, and immediate data transmission."
        }
    ],

    ("Survey Design", "medium"): [
        {
            "question": "In multi-stage sampling designs, what are Primary Sampling Units (PSUs) in rural surveys typically defined as in India?",
            "options": [
                "Census Villages or Gram Panchayats",
                "Individual households",
                "Individual agricultural labourers",
                "Entire state boundaries"
            ],
            "correct_option": 0,
            "competency": "Survey Design",
            "subcompetency": "Sampling Design",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "In NSSO surveys, rural PSUs are typically census villages, while urban PSUs are Urban Frame Survey (UFS) blocks."
        },
        {
            "question": "What questionnaire design hazard occurs when a question inadvertently suggests or nudges the respondent toward a particular answer?",
            "options": ["Leading question bias", "Double-barreled question", "Acquiescence bias", "Recall error"],
            "correct_option": 0,
            "competency": "Survey Design",
            "subcompetency": "Questionnaire Design",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "Leading questions contain biased wording that prompts respondents to favor one response over others."
        },
        {
            "question": "What is a 'double-barreled' question in survey questionnaire design?",
            "options": [
                "A question that asks two distinct things simultaneously while permitting only a single response",
                "A question asked twice at the beginning and end of the interview",
                "A question that offers binary yes/no choices",
                "A question translated into two official languages"
            ],
            "correct_option": 0,
            "competency": "Survey Design",
            "subcompetency": "Questionnaire Design",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "Double-barreled questions combine two separate issues (e.g., 'Are you satisfied with pay and working hours?'), confounding interpretation."
        },
        {
            "question": "In household consumption surveys, why are different recall periods (e.g., 7-day, 30-day, 365-day) assigned to different expenditure categories?",
            "options": [
                "To balance memory recall decay for frequent perishables with consumption lumping for infrequent durable goods",
                "To artificially double the reported expenditure values across households",
                "To reduce the number of interviewers required in the field",
                "To align with monthly bank interest calculation cycles"
            ],
            "correct_option": 0,
            "competency": "Survey Design",
            "subcompetency": "Questionnaire Design",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "Short recall periods minimize memory loss for frequent daily foods, whereas long 365-day recall captures lumpy capital purchases like clothing and durables."
        }
    ],

    ("Survey Design", "hard"): [
        {
            "question": "In probability proportional to size (PPS) sampling, why are sampling units selected with probability proportional to a measure of size (e.g. population)?",
            "options": [
                "To ensure self-weighting samples at the ultimate stage and reduce estimator variance when cluster sizes vary widely",
                "To over-represent tiny unpopulated villages",
                "To eliminate the need for census listing operations",
                "To minimize travel allowances paid to supervisors"
            ],
            "correct_option": 0,
            "competency": "Survey Design",
            "subcompetency": "Sampling Design",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Selecting clusters via PPS followed by equal-size household sampling yields approximately equal overall inclusion probabilities across households."
        },
        {
            "question": "In sensitive survey inquiries (e.g. tax evasion or illicit activity), how does the Randomized Response Technique (RRT) protect respondent privacy while enabling population estimation?",
            "options": [
                "It uses a random device (like a coin flip) known only to the respondent to determine whether they answer the sensitive or a neutral question",
                "It encrypts respondent names using blockchain hashes",
                "It conducts interviews in complete darkness",
                "It deletes 50% of the collected schedules randomly"
            ],
            "correct_option": 0,
            "competency": "Survey Design",
            "subcompetency": "Data Collection Methods",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Warner's RRT provides plausible deniability to respondents while allowing statisticians to calculate the true population proportion mathematically using known randomization probabilities."
        },
        {
            "question": "What is the primary trade-off when deciding between a cross-sectional survey design and a longitudinal panel survey design?",
            "options": [
                "Cross-sectional designs provide fresh representative snapshots without panel attrition, while panel designs measure individual-level dynamics but suffer from panel conditioning and cumulative non-response",
                "Panel designs cost zero rupees to conduct",
                "Cross-sectional surveys cannot calculate sample means",
                "Panel surveys require no sampling frame"
            ],
            "correct_option": 0,
            "competency": "Survey Design",
            "subcompetency": "Sampling Design",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Panels track gross flows and individual transitions over time but suffer from attrition bias, respondent fatigue, and high tracking costs compared to repeated cross-sections."
        },
        {
            "question": "In total survey error (TSE) frameworks, what distinction separates sampling error from non-sampling error?",
            "options": [
                "Sampling error arises purely from observing a sample rather than the full population, whereas non-sampling error encompasses coverage, measurement, non-response, and processing errors",
                "Sampling error only happens on Fridays",
                "Non-sampling error can be completely eliminated by doubling sample size",
                "Sampling error is illegal under statistical legislation"
            ],
            "correct_option": 0,
            "competency": "Survey Design",
            "subcompetency": "Sampling Design",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Sampling error diminishes predictably as sample size n increases (as 1/sqrt(n)), while non-sampling errors (bias, poor phrasing, non-response) can persist or worsen regardless of n."
        }
    ],

    # =========================================================================
    # NATIONAL ACCOUNTS (9 questions: 3 easy, 3 medium, 3 hard)
    # =========================================================================
    ("National Accounts", "easy"): [
        {
            "question": "What is Gross Domestic Product (GDP) by definition in National Accounts?",
            "options": [
                "The total monetary value of all final goods and services produced within the economic territory of a country during a specified period",
                "The total amount of money printed by the Central Bank",
                "The total value of all exports excluding imports",
                "The total tax revenues collected by the Central Government"
            ],
            "correct_option": 0,
            "competency": "National Accounts",
            "subcompetency": "Macroeconomic Aggregates",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "GDP measures the total gross value added of all resident institutional units engaged in production, avoiding double counting of intermediate consumption."
        },
        {
            "question": "What is the relationship between Gross Value Added (GVA) at basic prices and GDP at market prices?",
            "options": [
                "GDP at market prices equals GVA at basic prices plus Product Taxes minus Product Subsidies",
                "GDP at market prices equals GVA at basic prices minus Product Taxes plus Product Subsidies",
                "GDP at market prices equals GVA at basic prices divided by 2",
                "GDP at market prices equals GVA at basic prices plus Corporate Profits"
            ],
            "correct_option": 0,
            "competency": "National Accounts",
            "subcompetency": "Macroeconomic Aggregates",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "Under the System of National Accounts (SNA 2008), GDP at market prices includes net product taxes (taxes minus subsidies) added to GVA at basic prices."
        },
        {
            "question": "What is the primary difference between nominal GDP and real GDP?",
            "options": [
                "Real GDP is adjusted for price changes (inflation) using base-year constant prices, whereas nominal GDP uses current market prices",
                "Nominal GDP includes agricultural production while real GDP excludes it",
                "Real GDP is measured in US dollars and nominal GDP in Indian Rupees",
                "Nominal GDP is calculated by private banks and real GDP by the government"
            ],
            "correct_option": 0,
            "competency": "National Accounts",
            "subcompetency": "Macroeconomic Aggregates",
            "difficulty": "easy",
            "weight": 1.0,
            "explanation": "Real GDP isolates physical volume growth by holding prices constant at base-year levels, eliminating the distorting impact of inflation."
        }
    ],

    ("National Accounts", "medium"): [
        {
            "question": "In the System of National Accounts (SNA 2008), how are Research and Development (R&D) expenditures treated?",
            "options": [
                "As Gross Fixed Capital Formation (intellectual property assets) rather than intermediate consumption",
                "As household final consumption expenditure",
                "As import duties",
                "As transfer payments without economic value"
            ],
            "correct_option": 0,
            "competency": "National Accounts",
            "subcompetency": "Macroeconomic Aggregates",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "SNA 2008 capitalizes R&D expenditure as intellectual property products yielding future economic benefits, rather than expensing it as intermediate consumption."
        },
        {
            "question": "What is the role of the GDP Deflator in national accounting?",
            "options": [
                "A comprehensive measure of price inflation calculated as (Nominal GDP / Real GDP) * 100",
                "A government tool to reduce the fiscal deficit directly",
                "An interest rate set by the monetary policy committee",
                "A foreign exchange conversion multiplier"
            ],
            "correct_option": 0,
            "competency": "National Accounts",
            "subcompetency": "Macroeconomic Aggregates",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "The GDP deflator reflects price changes across all domestically produced goods and services, derived implicitly from nominal and real GDP ratios."
        },
        {
            "question": "What does Financial Intermediation Services Indirectly Measured (FISIM) represent in national accounts?",
            "options": [
                "The value of banking services provided through interest rate margins (spread between lending and borrowing rates) rather than direct fees",
                "Illegal shadow banking transactions",
                "Stock market trading commissions",
                "Government subsidies to public sector banks"
            ],
            "correct_option": 0,
            "competency": "National Accounts",
            "subcompetency": "Macroeconomic Aggregates",
            "difficulty": "medium",
            "weight": 1.0,
            "explanation": "FISIM imputes the output of financial intermediaries when they do not charge explicit fees but earn income through net interest margins."
        }
    ],

    ("National Accounts", "hard"): [
        {
            "question": "In Supply and Use Tables (SUT), what fundamental economic identity must be satisfied for each commodity at purchasers' prices?",
            "options": [
                "Total Supply (Output + Imports) must equal Total Use (Intermediate Consumption + Final Consumption + Capital Formation + Exports)",
                "Total Output must equal Government Tax Revenue",
                "Imports must equal Exports exactly",
                "Household consumption must equal zero"
            ],
            "correct_option": 0,
            "competency": "National Accounts",
            "subcompetency": "Macroeconomic Aggregates",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "The SUT framework ensures macroeconomic accounting consistency: for every product group, total resources (supply) must balance total uses."
        },
        {
            "question": "When rebasing National Accounts from an old base year to a new base year, what is the primary statistical motivation?",
            "options": [
                "To capture structural changes in the economy, update relative price weights, and incorporate new economic activities and survey data",
                "To artificially inflate the reported GDP growth rate for political announcements",
                "To eliminate past historical data permanently",
                "To switch the national currency unit"
            ],
            "correct_option": 0,
            "competency": "National Accounts",
            "subcompetency": "Macroeconomic Aggregates",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "Rebasing refreshes the weighting structure to reflect new industries, technological shifts, altered consumption patterns, and upgraded source datasets."
        },
        {
            "question": "In the compilation of Indian National Accounts, how is corporate sector GVA estimated since the 2011-12 base revision?",
            "options": [
                "Using MCA-21 electronic financial filing data from the Ministry of Corporate Affairs covering active enterprises",
                "By multiplying the index of industrial production by a fixed factor of 10",
                "By surveying 100 private company executives by phone",
                "By using bank loan sanction records alone"
            ],
            "correct_option": 0,
            "competency": "National Accounts",
            "subcompetency": "Macroeconomic Aggregates",
            "difficulty": "hard",
            "weight": 1.0,
            "explanation": "The 2011-12 revision introduced MCA-21 financial microdata, replacing sample blow-up methods with enterprise-level balance sheets and profit & loss statements."
        }
    ]
}
