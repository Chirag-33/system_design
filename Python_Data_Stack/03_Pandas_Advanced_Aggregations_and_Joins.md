# 🔴 Pandas Advanced: GroupBy, Merges, Time-Series & Performance

Building on Pandas core concepts, this guide covers advanced data manipulation techniques used in production analytical pipelines: split-apply-combine (`groupby`), reshaping (pivot tables/melt), merging/joining datasets, time-series analysis, and memory optimization techniques.

---

## 🗺️ What This Guide Covers

```
    Pandas Advanced Operations
    ─────────────────────────────────────────────────────────────────────
     1. The GroupBy Pipeline        → Split-Apply-Combine pattern
     2. Advanced Aggregations       → agg(), transform(), filter()
     3. Reshaping Data              → pivot_table(), melt(), stack/unstack
     4. Merging & Combining         → merge() (SQL Joins), concat()
     5. Time-Series Analysis        → DateTimeIndex, resampling, rolling windows
     6. Memory Optimization         → Category dtype, Chunking large datasets
    ─────────────────────────────────────────────────────────────────────
```

---

## 1. The GroupBy Pipeline (Split-Apply-Combine)

The `groupby()` method splits data into groups based on key values, applies a function to each group independently, and combines the results back into a DataFrame.

```
    ORIGINAL DATAFRAME               SPLIT GROUPS                   COMBINED RESULT
    ┌──────────┬────────┐           ┌──────────────────┐           ┌──────────┬────────────┐
    │ Category │ Sales  │           │ Group "A": 100, 200          │ Category │ Total      │
    ├──────────┼────────┤  ──────►  ├──────────────────┤  ──────►  ├──────────┼────────────┤
    │ A        │ 100    │           │ Group "B": 300, 400          │ A        │ 300        │
    │ B        │ 300    │           └──────────────────┘           │ B        │ 700        │
    │ A        │ 200    │                                          └──────────┴────────────┘
    │ B        │ 400    │
    └──────────┴────────┘
```

```python
import pandas as pd
import numpy as np

df = pd.DataFrame({
    'Department': ['Sales', 'Sales', 'IT', 'IT', 'HR'],
    'Employee': ['Alice', 'Bob', 'Charlie', 'David', 'Eve'],
    'Salary': [70000, 85000, 95000, 105000, 60000],
    'Bonus': [5000, 8000, 12000, 15000, 4000]
})

# Single aggregation
dept_salary = df.groupby('Department')['Salary'].mean()
print(dept_salary)
```

---

## 2. Advanced Aggregations & Transformations

### Multiple Aggregations (`.agg()`)

You can apply multiple functions to different columns simultaneously using a dictionary.

```python
summary = df.groupby('Department').agg({
    'Salary': ['mean', 'median', 'std'],
    'Bonus': ['sum', 'max'],
    'Employee': 'count'
})
print(summary)
```

---

### Group Transformation (`.transform()`)

`.transform()` applies a function to each group and returns an object that has the **same shape as the original input**. Perfect for calculating group-level metrics (like relative percentage or group mean subtraction) without shrinking the DataFrame.

```python
# Calculate the difference between each employee's salary and their department mean
df['Dept_Avg_Salary'] = df.groupby('Department')['Salary'].transform('mean')
df['Salary_Diff_From_Avg'] = df['Salary'] - df['Dept_Avg_Salary']

print(df[['Employee', 'Department', 'Salary', 'Dept_Avg_Salary', 'Salary_Diff_From_Avg']])
```

---

### Group Filtering (`.filter()`)

Filters out entire groups based on a condition applied to the group's aggregate statistics.

```python
# Keep only departments with a total payroll greater than $180,000
high_budget_depts = df.groupby('Department').filter(lambda group: group['Salary'].sum() > 180000)
print(high_budget_depts)
```

---

## 3. Reshaping Data: Pivoting & Melting

### `pivot_table()` (Wide Format)

Converts long-format data into a tabular summary format (like Excel Pivot Tables).

```python
sales_data = pd.DataFrame({
    'Year': [2025, 2025, 2026, 2026],
    'Region': ['East', 'West', 'East', 'West'],
    'Revenue': [100, 150, 120, 180]
})

pivot = sales_data.pivot_table(
    index='Year',
    columns='Region',
    values='Revenue',
    aggfunc='sum',
    fill_value=0
)
print(pivot)
# Output:
# Region  East  West
# Year              
# 2025     100   150
# 2026     120   180
```

---

### `melt()` (Unpivoting to Long Format)

Converts wide-format data back into long key-value format.

```python
# Melt pivot back to long format
long_df = pivot.reset_index().melt(
    id_vars=['Year'],
    value_vars=['East', 'West'],
    var_name='Region',
    value_name='Revenue'
)
print(long_df)
```

---

## 4. Merging & Combining Datasets

### `pd.merge()` (SQL-style Joins)

Merges DataFrames based on common key columns (`inner`, `left`, `right`, `outer`).

```python
users = pd.DataFrame({
    'user_id': [1, 2, 3, 4],
    'name': ['Alice', 'Bob', 'Charlie', 'David']
})

orders = pd.DataFrame({
    'order_id': [101, 102, 103],
    'user_id': [1, 2, 1],
    'amount': [250.0, 150.0, 300.0]
})

# Inner Join (Default): Only users with orders
inner_df = pd.merge(users, orders, on='user_id', how='inner')

# Left Join: All users, including those without orders (NaN for missing orders)
left_df = pd.merge(users, orders, on='user_id', how='left')

# Join on differently named columns
# pd.merge(df1, df2, left_on='id', right_on='user_id')
```

---

### `pd.concat()` (Stacking DataFrames)

Combines DataFrames along an axis (row-wise or column-wise).

```python
q1_sales = pd.DataFrame({'Item': ['A', 'B'], 'Sales': [100, 200]})
q2_sales = pd.DataFrame({'Item': ['C', 'D'], 'Sales': [300, 400]})

# Stack vertically (Row-wise: axis=0)
full_year = pd.concat([q1_sales, q2_sales], ignore_index=True)
print(full_year)

# Concatenate horizontally (Column-wise: axis=1)
# pd.concat([df1, df2], axis=1)
```

---

## 5. Time-Series Analysis

Pandas was originally created for quantitative financial time-series analysis and offers built-in date range generation, resampling, and window operations.

### Datetime Parsing & Indexing

```python
df = pd.DataFrame({
    'Date': ['2026-01-01', '2026-01-02', '2026-01-03', '2026-01-04'],
    'Sales': [100, 120, 90, 150]
})

# Convert string to datetime
df['Date'] = pd.to_datetime(df['Date'])

# Set datetime as index
df = df.set_index('Date')

# Extract date properties
print(df.index.year)
print(df.index.day_name()) # Output: ['Thursday', 'Friday', 'Saturday', 'Sunday']
```

---

### Resampling & Rolling Windows

```python
# Resample to weekly frequency and calculate total weekly sales
weekly_sales = df.resampling('W') if hasattr(df, 'resampling') else df.resample('W').sum()

# 3-Day Moving / Rolling Average
df['3Day_Moving_Avg'] = df['Sales'].rolling(window=3).mean()
print(df)
```

---

## 6. Memory Optimization & Large Datasets

### Using `category` Dtype for Low Cardinality Strings

Converting string columns with repeated values (e.g., country, gender, status) to `category` dtype can reduce memory consumption by up to **80%**.

```python
df = pd.DataFrame({
    'Status': ['Pending', 'Completed', 'Completed', 'Pending'] * 250000 # 1 Million rows
})

print("Memory before:", df.memory_usage(deep=True).sum() / (1024**2), "MB")

# Convert to category
df['Status'] = df['Status'].astype('category')

print("Memory after:", df.memory_usage(deep=True).sum() / (1024**2), "MB")
```

---

### Processing Large CSVs in Chunks

When dataset size exceeds RAM, read in batches using `chunksize`.

```python
chunk_size = 50_000 # 50k rows per batch
total_revenue = 0

for chunk in pd.read_csv('huge_dataset.csv', chunksize=chunk_size):
    # Filter and process chunk in memory
    filtered_chunk = chunk[chunk['Status'] == 'Completed']
    total_revenue += filtered_chunk['Revenue'].sum()

print("Total Revenue across huge dataset:", total_revenue)
```

---

## 📝 Pandas Advanced Cheat Sheet

| Operation | Syntax | Purpose |
| :--- | :--- | :--- |
| **GroupBy Agg** | `df.groupby('col').agg({'val': 'sum'})` | Aggregate per group |
| **Transform** | `df.groupby('col')['val'].transform('mean')` | Group metric preserving row shape |
| **Pivot Table** | `df.pivot_table(index='r', columns='c', values='v')` | Cross-tabulation summary |
| **Merge / Join**| `pd.merge(df1, df2, on='key', how='left')` | SQL-like table join |
| **Concat** | `pd.concat([df1, df2], axis=0)` | Vertical or horizontal append |
| **Rolling Window**| `df['col'].rolling(3).mean()` | Moving average calculation |
| **Optimize Dtype**| `df['col'] = df['col'].astype('category')` | Reduce memory footprint |
