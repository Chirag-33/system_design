# 🎨 Data Visualization: Matplotlib & Seaborn

Data visualization converts raw numbers into intuitive, actionable insights. In Python, **Matplotlib** provides low-level control over every graphic element (Figure & Axes API), while **Seaborn** sits on top of Matplotlib to provide high-level, beautiful statistical graphics with minimal code.

---

## 🗺️ What This Guide Covers

```
    Data Visualization Architecture
    ─────────────────────────────────────────────────────────────────────
     1. Matplotlib Architecture   → Figure vs. Axes, Pyplot vs. OO API
     2. Core Chart Types          → Line, Bar, Scatter, Histogram, Boxplot
     3. Seaborn Statistical Plots → Histplot, Boxplot, Violinplot, Pairplot
     4. Heatmaps & Matrices       → Correlation heatmaps with annotations
     5. Customization & Styling   → Themes, Palette, Titles, Labels, Legend
     6. Subplots & Exporting      → Multi-panel figures & high-res saves
    ─────────────────────────────────────────────────────────────────────
```

---

## 1. Matplotlib Architecture: Figure vs. Axes

Understanding the distinction between the **Figure** container and individual **Axes** subplots is the key to mastering Matplotlib.

```
    ┌──────────────────────────────────────────────────────────┐
    │  FIGURE (The overall Canvas / Window)                    │
    │                                                          │
    │   ┌───────────────────────┐   ┌───────────────────────┐  │
    │   │ AXES 1 (Subplot 1)    │   │ AXES 2 (Subplot 2)    │  │
    │   │  • X-Axis & Y-Axis    │   │  • X-Axis & Y-Axis    │  │
    │   │  • Title & Legend     │   │  • Title & Legend     │  │
    │   │  • Line / Bar plot    │   │  • Scatter plot       │  │
    │   └───────────────────────┘   └───────────────────────┘  │
    └──────────────────────────────────────────────────────────┘
```

### The Object-Oriented (OO) API (Best Practice)

Always use `fig, ax = plt.subplots()` instead of global state `plt.plot()`.

```python
import matplotlib.pyplot as plt
import numpy as np

# Generate sample data
x = np.linspace(0, 10, 100)
y = np.sin(x)

# Create Figure and Axes objects explicitly
fig, ax = plt.subplots(figsize=(8, 4), dpi=100)

# Plot data on the Axes
ax.plot(x, y, label='Sine Wave', color='tab:blue', linewidth=2, linestyle='--')

# Customize the Axes
ax.set_title('Sine Wave Demonstration', fontsize=14, fontweight='bold')
ax.set_xlabel('X Values', fontsize=12)
ax.set_ylabel('Sin(X)', fontsize=12)
ax.grid(True, linestyle=':', alpha=0.6)
ax.legend(loc='upper right')

# Render or save
plt.tight_layout()
# plt.show()
plt.savefig('sine_wave.png', dpi=300)
```

---

## 2. Core Chart Types in Matplotlib

```python
import matplotlib.pyplot as plt
import numpy as np

categories = ['Group A', 'Group B', 'Group C', 'Group D']
values = [45, 78, 88, 62]
x_scatter = np.random.randn(100)
y_scatter = np.random.randn(100)

fig, axes = plt.subplots(2, 2, figsize=(10, 8))

# 1. Bar Chart
axes[0, 0].bar(categories, values, color='skyblue', edgecolor='black')
axes[0, 0].set_title('Bar Chart')

# 2. Scatter Plot
axes[0, 1].scatter(x_scatter, y_scatter, alpha=0.7, color='purple')
axes[0, 1].set_title('Scatter Plot')

# 3. Histogram (Distribution)
axes[1, 0].hist(x_scatter, bins=15, color='teal', edgecolor='white')
axes[1, 0].set_title('Histogram')

# 4. Boxplot (Outliers & Quartiles)
axes[1, 1].boxplot([x_scatter, y_scatter], labels=['X', 'Y'])
axes[1, 1].set_title('Box Plot')

plt.tight_layout()
plt.savefig('chart_types.png')
```

---

## 3. Seaborn: Statistical Data Visualization

Seaborn integrates natively with Pandas DataFrames and automatically handles grouping, hue splitting, and statistical estimation.

```python
import seaborn as sns
import pandas as pd
import matplotlib.pyplot as plt

# Set aesthetic theme
sns.set_theme(style='whitegrid', palette='muted')

# Sample DataFrame
df = pd.DataFrame({
    'Department': ['Sales', 'Sales', 'IT', 'IT', 'Sales', 'IT', 'HR', 'HR'],
    'Salary': [70000, 85000, 95000, 105000, 65000, 110000, 60000, 58000],
    'Experience_Years': [2, 5, 4, 8, 1, 9, 3, 2],
    'Gender': ['F', 'M', 'M', 'F', 'F', 'M', 'F', 'M']
})

# 1. Categorical Bar Plot with Hue (Grouped bars + Error bars)
fig, ax = plt.subplots(figsize=(7, 4))
sns.barplot(data=df, x='Department', y='Salary', hue='Gender', ax=ax)
ax.set_title('Average Salary by Department & Gender')
plt.savefig('seaborn_barplot.png')
plt.close()

# 2. Violin Plot (Combines Boxplot + Kernel Density Estimate)
fig, ax = plt.subplots(figsize=(7, 4))
sns.violinplot(data=df, x='Department', y='Salary', inner='quartile', ax=ax)
ax.set_title('Salary Distribution per Department')
plt.savefig('seaborn_violin.png')
plt.close()
```

---

## 4. Heatmaps & Correlation Matrices

Correlation heatmaps are one of the most effective tools for Exploratory Data Analysis (EDA) to detect feature relationships before building Machine Learning models.

```python
# Sample numeric dataset
df_numeric = pd.DataFrame({
    'Age': [25, 30, 35, 40, 45],
    'Salary': [50000, 65000, 80000, 110000, 125000],
    'Spending_Score': [80, 70, 50, 30, 20],
    'Years_Edu': [12, 14, 16, 18, 20]
})

# Compute Pearson Correlation Matrix (-1.0 to +1.0)
corr_matrix = df_numeric.corr()

fig, ax = plt.subplots(figsize=(6, 5))
sns.heatmap(
    corr_matrix,
    annot=True,        # Annotate numbers inside cells
    fmt='.2f',         # Format to 2 decimal places
    cmap='coolwarm',   # Red (positive) to Blue (negative) color map
    vmin=-1, vmax=1,
    linewidths=0.5,
    ax=ax
)
ax.set_title('Feature Correlation Heatmap', fontsize=12, fontweight='bold')
plt.tight_layout()
plt.savefig('correlation_heatmap.png')
```

---

## 5. Pairplots (Multi-Feature Exploration)

`sns.pairplot()` plots pairwise relationships across an entire DataFrame in a single grid call.

```python
# Pairplot colored by category column
# Plots scatter plots off-diagonal, and KDE / Histograms on the diagonal
g = sns.pairplot(df_numeric)
g.fig.suptitle('Pairwise Feature Matrix', y=1.02)
plt.savefig('pairplot.png')
```

---

## 6. Customization, Layouts & Exporting

### Customizing Colors & Styling

```python
# 1. Seaborn Built-in Palettes: 'viridis', 'magma', 'coolwarm', 'Set2', 'husl'
sns.set_palette('Set2')

# 2. Custom Color Palette list
custom_colors = ['#1f77b4', '#ff7f0e', '#2ca02c']
```

### High-Resolution Image Export

```python
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot([1, 2, 3], [10, 20, 30])

# Export for reports / publications
plt.savefig(
    'publication_quality_plot.png',
    dpi=300,              # High DPI for crisp printing
    bbox_inches='tight',  # Remove whitespace around figure
    transparent=False
)
```

---

## 📝 Data Visualization Cheat Sheet

| Task | Matplotlib / Seaborn Syntax | Use Case |
| :--- | :--- | :--- |
| **Line Plot** | `ax.plot(x, y)` | Time-series / continuous trends |
| **Scatter Plot**| `ax.scatter(x, y)` or `sns.scatterplot()` | Relationship between 2 continuous variables |
| **Bar Chart** | `ax.bar(x, h)` or `sns.barplot()` | Categorical comparisons |
| **Histogram** | `ax.hist(data)` or `sns.histplot()` | Frequency distribution |
| **Boxplot** | `sns.boxplot(data=df, x='cat', y='val')` | Outlier detection & quartile summary |
| **Heatmap** | `sns.heatmap(corr_matrix, annot=True)` | Matrix correlation visualization |
| **Pairplot** | `sns.pairplot(df)` | Multi-variable EDA grid |
| **Save Image** | `plt.savefig('file.png', dpi=300)` | Export plot to file |
