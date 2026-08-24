# 🟡 Pandas Core: DataFrames, Data Cleaning & Selection

Pandas is built on top of NumPy and provides high-performance, easy-to-use data structures: **Series** (1D labeled arrays) and **DataFrames** (2D tabular datasets with labeled axes). It is the standard tool for data manipulation, cleaning, and preprocessing.

---

## 🗺️ What This Guide Covers

```
    Pandas Core & Data Cleaning
    ─────────────────────────────────────────────────────────────────────
     1. Series & DataFrame Foundations → Creation, Index, Columns
     2. File I/O                       → CSV, Excel, JSON, Parquet
     3. Data Selection & Indexing      → .loc[], .iloc[], Boolean Filtering
     4. Handling Missing Data          → isnull(), dropna(), fillna()
     5. Data Transformation            → String methods, apply(), astype()
     6. Duplicates & Renaming          → drop_duplicates(), rename()
    ─────────────────────────────────────────────────────────────────────
```

---

## 1. Series & DataFrames

### Series (1D Labeled Array)

A Series is a one-dimensional array holding data of any type with an associated **index**.

```python
import pandas as pd
import numpy as np

# Creating a Series
s = pd.Series([100, 200, 300], index=['a', 'b', 'c'], name="Revenue")
print(s)
# Output:
# a    100
# b    200
# c    300
# Name: Revenue, dtype: int64

print(s['b'])  # Output: 200 (Access by label)
print(s.iloc[1]) # Output: 200 (Access by integer position)
```

---

### DataFrame (2D Tabular Structure)

A DataFrame represents a table with rows and columns.

```python
# Creating a DataFrame from a dictionary
data = {
    'Name': ['Alice', 'Bob', 'Charlie', 'David'],
    'Age': [25, 30, 35, 40],
    'City': ['New York', 'London', 'Tokyo', 'Paris'],
    'Salary': [70000.0, 85000.0, 95000.0, 62000.0]
}

df = pd.DataFrame(data)
print(df)
```

### Essential DataFrame Attributes & Methods

```python
print(df.shape)       # (4, 4) -> 4 rows, 4 columns
print(df.columns)     # Index(['Name', 'Age', 'City', 'Salary'], dtype='object')
print(df.dtypes)      # Column data types
print(df.head(2))     # First 2 rows
print(df.tail(2))     # Last 2 rows
print(df.info())      # Summary of memory, non-null counts, and dtypes
print(df.describe())  # Summary statistics (mean, std, min, max, quartiles)
```

---

## 2. File I/O: Reading & Writing Data

Pandas can read and write to multiple file formats seamlessly:

```python
# 1. CSV Files
df = pd.read_csv('data.csv', parse_dates=['date_column'])
df.to_csv('output.csv', index=False) # index=False prevents writing row numbers

# 2. Excel Files
df = pd.read_excel('sales.xlsx', sheet_name='2026')
df.to_excel('output.xlsx', sheet_name='Summary', index=False)

# 3. JSON Files
df = pd.read_json('users.json')
df.to_json('output.json', orient='records')

# 4. Parquet Files (Fast, compressed binary format for Big Data)
df = pd.read_parquet('dataset.parquet')
df.to_parquet('output.parquet', compression='snappy')
```

---

## 3. Data Selection & Indexing: `.loc[]` vs. `.iloc[]`

> [!IMPORTANT]
> - **`.loc[]`** uses **Labels** (Column names and Index labels). End range is **INCLUSIVE**.
> - **`.iloc[]`** uses **Integer Positions** (0-indexed). End range is **EXCLUSIVE** (like standard Python lists).

```python
# Sample DataFrame with custom index
df = pd.DataFrame({
    'Score': [88, 92, 95],
    'Grade': ['B', 'A', 'A+']
}, index=['student_1', 'student_2', 'student_3'])

# ── 1. Label-Based Selection (.loc) ───────────────────────────────────────────
print(df.loc['student_1', 'Score'])       # Output: 88
print(df.loc['student_1':'student_2', :]) # Rows 'student_1' AND 'student_2' (inclusive!)

# ── 2. Position-Based Selection (.iloc) ────────────────────────────────────────
print(df.iloc[0, 0])     # Output: 88 (Row 0, Col 0)
print(df.iloc[0:2, 0:1]) # Rows 0..1 (exclusive of 2!), Col 0

# ── 3. Column Selection ───────────────────────────────────────────────────────
scores = df['Score']               # Returns a Series
sub_df = df[['Score', 'Grade']]    # Returns a DataFrame
```

---

### Boolean Filtering (Masking)

```python
df = pd.DataFrame({
    'Name': ['Alice', 'Bob', 'Charlie', 'David'],
    'Age': [25, 30, 35, 22],
    'Salary': [70000, 85000, 95000, 45000]
})

# Single Condition: High earners (> $80,000)
high_earners = df[df['Salary'] > 80000]

# Multiple Conditions (AND: &, OR: |, NOT: ~)
# Note: Use parentheses around each condition!
target_group = df[(df['Age'] >= 25) & (df['Salary'] < 90000)]

# Filter using isin()
cities = ['New York', 'London']
filtered = df[df['City'].isin(cities)] if 'City' in df else df
```

---

## 4. Handling Missing Data (`NaN` / `None`)

Missing data in Pandas is represented as `NaN` (Not a Number) or `None`.

```python
df = pd.DataFrame({
    'A': [1, 2, np.nan, 4],
    'B': [5, np.nan, np.nan, 8],
    'C': ['X', 'Y', 'Z', None]
})

# 1. Detect Missing Values
print(df.isna())         # Boolean DataFrame of missing values
print(df.isna().sum())   # Count of missing values per column

# 2. Drop Missing Values (dropna)
df_clean = df.dropna()              # Drops any row with AT LEAST ONE NaN
df_cols  = df.dropna(axis=1)        # Drops any COLUMN with a NaN
df_thresh= df.dropna(thresh=2)      # Keep rows with at least 2 non-NaN values

# 3. Fill Missing Values (fillna)
df_filled = df.fillna(0)            # Replace all NaNs with 0

# Fill specific columns with custom strategy (e.g., Mean or Median)
df['A'] = df['A'].fillna(df['A'].mean())

# Forward fill (ffill) or Backward fill (bfill)
df['B'] = df['B'].ffill()           # Propagates last valid observation forward
```

---

## 5. Data Transformation & Cleaning

### Type Conversion (`astype`)

```python
df = pd.DataFrame({'Age': ['25', '30', '35'], 'Price': ['19.99', '29.99', '39.99']})

# Convert object (string) to numeric dtypes
df['Age']   = df['Age'].astype(int)
df['Price'] = df['Price'].astype(float)
# Safely parse numeric data with errors='coerce' (turns invalid strings to NaN)
df['Price'] = pd.to_numeric(df['Price'], errors='coerce')
```

---

### String Operations (`.str`)

Pandas provides vectorised string operations under the `.str` accessor.

```python
df = pd.DataFrame({'Email': [' ALICE@Example.com ', 'bob@domain.org', 'charlie@test.com ']})

# Clean whitespace and convert to lower case
df['Email_Clean'] = df['Email'].str.strip().str.lower()

# Search / Contains
df['Is_Org'] = df['Email_Clean'].str.contains('@domain.org')

# Replace substring
df['Email_Clean'] = df['Email_Clean'].str.replace('example.com', 'newdomain.com')

# Split string into multiple columns
df[['Username', 'Domain']] = df['Email_Clean'].str.split('@', expand=True)
```

---

### Applying Custom Functions (`.apply` & `.map`)

```python
df = pd.DataFrame({'Score': [45, 78, 92, 60]})

# 1. Map (Element-wise substitution on Series)
df['Pass_Fail'] = df['Score'].map(lambda x: 'Pass' if x >= 60 else 'Fail')

# 2. Apply on Series
def categorize_score(s):
    if s >= 90: return 'A'
    elif s >= 75: return 'B'
    else: return 'C'

df['Grade'] = df['Score'].apply(categorize_score)

# 3. Apply on DataFrame (Row-wise using axis=1)
df['Bonus_Score'] = df.apply(lambda row: row['Score'] + 5 if row['Grade'] == 'B' else row['Score'], axis=1)
```

---

## 6. Managing Duplicates & Renaming

```python
df = pd.DataFrame({
    'ID': [101, 102, 102, 103],
    'User': ['Alice', 'Bob', 'Bob', 'Charlie']
})

# Check for duplicated rows
print(df.duplicated())                  # Returns boolean series

# Drop duplicates
df_unique = df.drop_duplicates(subset=['ID'], keep='first') # keeps first occurrence

# Rename Columns
df = df.rename(columns={'ID': 'User_ID', 'User': 'Full_Name'})
```

---

## 📝 Pandas Core Cheat Sheet

| Operation | Syntax | Description |
| :--- | :--- | :--- |
| **Read CSV** | `pd.read_csv('file.csv')` | Load CSV data into DataFrame |
| **Inspect** | `df.info()`, `df.describe()` | Dataset structure & statistics |
| **Label Filter** | `df.loc[rows, cols]` | Inclusive selection by label |
| **Pos Filter** | `df.iloc[rows, cols]` | Exclusive selection by index position |
| **Drop Missing**| `df.dropna(subset=['col'])` | Remove rows with NaN |
| **Fill Missing**| `df['col'].fillna(val)` | Replace NaN with constant/mean |
| **String Op** | `df['col'].str.lower()` | Vectorized string manipulation |
| **Apply** | `df['col'].apply(func)` | Apply custom Python function |
