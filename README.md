# Interactive Data Dashboard

Upload a sales file to see how revenue, profit and order volume change as you filter the data. The dashboard runs in Streamlit and uses pandas for cleaning and Plotly for interactive charts.

## Try it locally

Use a Python virtual environment. From the repository root, run

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed by Streamlit and upload [Dataset.csv](Dataset.csv). The uploader also accepts Excel and JSON files.

1. Check the row count, column types, duplicate records and missing values.
2. Apply a filter and compare total sales, profit, orders, quantity and profit margin.
3. Look for high-sales orders with low profit in the scatter plot. Use the quantity breakdown and sales trend to investigate further.

## How the data is handled

| Step | What happens |
| --- | --- |
| Validation | The app shows the original data quality before cleaning. |
| Preparation | It drops exact duplicates, normalizes text and fills missing values in selected numeric fields with the median. |
| Analysis | It recalculates summaries and charts for the filtered rows. |

For the fullest view, include sales, profit, quantity, an order ID, a date and a category such as region. The app recognizes common column aliases, including `revenue` for sales and `qty` for quantity. Available charts depend on the fields in your file.

See [app.py](app.py) for column matching, cleaning and calculations, and [requirements.txt](requirements.txt) for the Python dependencies.
