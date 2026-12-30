# SheetSleuth AI
### Explainable Spreadsheet Anomaly Detection Using IQR and Isolation Forest

SheetSleuth AI is a Python-based web application that helps users identify unusual records, suspicious numerical values, and data-quality issues in spreadsheet files.

The application uses statistical analysis and machine learning techniques to detect anomalies in uploaded Excel and CSV files. It also provides explanations and supporting evidence for flagged records, helping users understand why a particular record has been identified as unusual.

## Key Features

- **Spreadsheet Upload:** Upload Excel and CSV files for analysis.
- **Data Profiling:** Examine spreadsheet structure, numerical columns, and data characteristics.
- **Statistical Anomaly Detection:** Use the Interquartile Range (IQR) method to identify unusual numerical values.
- **Machine Learning Detection:** Apply Isolation Forest to identify potentially unusual records.
- **Hybrid Analysis:** Compare results from statistical and machine learning approaches.
- **Explainable Results:** Display evidence and reasons behind detected anomalies.
- **Record Review:** Examine flagged records and review the detection results.
- **Result Export:** Export analysis results for further examination.

## Technologies Used

- Python
- Streamlit
- Pandas
- NumPy
- Scikit-learn
- Statistical Analysis
- Isolation Forest
- IQR Method

## How It Works

1. The user uploads an Excel or CSV spreadsheet.
2. The application examines the dataset and profiles its columns.
3. The IQR method identifies unusual numerical values.
4. Isolation Forest analyses records using machine learning.
5. The application compares the detection results.
6. Flagged records are displayed with supporting explanations.
7. Users can review and export the results.

## Anomaly Detection Methods

**1. Interquartile Range (IQR)**

IQR is a statistical method used to identify values that fall unusually far from the middle range of a dataset.

**2. Isolation Forest**

Isolation Forest is an unsupervised machine learning algorithm that identifies unusual records by isolating observations that differ from the general data pattern.

Using both methods provides two different perspectives for identifying unusual data.

## Project Structure

```text
SheetSleuthAI/
│
├── .streamlit/
│   └── config.toml
│
├── sample_data/
│
├── app.py
├── detection.py
├── exporting.py
├── profiling.py
├── ui_theme.py
│
├── logo_dark.png
├── logo_light.png
│
├── requirements.txt
├── README.md
└── .gitignore
```

## Installation and Setup

**Prerequisites:** Python and Git installed on your system.

1. Clone the repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

2. Open the project directory:

```bash
cd SheetSleuthAI
```

3. Install the required dependencies:

```bash
pip install -r requirements.txt
```

4. Run the application:

```bash
streamlit run app.py
```

5. Open the local URL displayed in the terminal to access SheetSleuth AI.

## Sample Dataset

The `sample_data` folder contains sample spreadsheets used for testing and demonstrating the application's anomaly detection capabilities.

## Project Objective

The main objective of SheetSleuth AI is to make spreadsheet analysis more understandable by combining statistical methods with machine learning. Instead of simply identifying unusual records, the application also provides supporting evidence to help users understand the detection results.

## Future Scope

- Support for additional spreadsheet formats.
- Improved anomaly detection techniques.
- More advanced data-quality checks.
- Interactive visualizations and analytical reports.
- Additional explainability features.

## Author

**Kumari Shobha**

B.Tech Computer Science and Engineering

Meerut Institute of Technology

---

*SheetSleuth AI — Making Spreadsheet Anomalies Easier to Detect and Understand.*
