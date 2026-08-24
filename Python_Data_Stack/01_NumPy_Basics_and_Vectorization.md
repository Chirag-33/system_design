# 🟢 NumPy Basics, Memory Layout & Vectorized Computation

NumPy (Numerical Python) is the foundational package for scientific computing in Python. It provides the **`ndarray`** (N-dimensional array) data structure, which stores homogeneous data in contiguous memory blocks. This enables vectorization, C-level speed, and memory efficiency compared to standard Python lists.

---

## 🗺️ What This Guide Covers

```
    NumPy Core Concepts
    ─────────────────────────────────────────────────────────────────────
     1. Python Lists vs NumPy ndarray → Contiguous memory & performance
     2. Array Creation & Attributes   → shape, dtype, ndim, itemsize
     3. Indexing, Slicing & Strides   → Views vs. Copies, Boolean masking
     4. Vectorization & Ufuncs        → Fast element-wise arithmetic
     5. Broadcasting Rules            → Operations across different dimensions
     6. Linear Algebra & Reshaping    → Matrix multiplication, dot, transpose
    ─────────────────────────────────────────────────────────────────────
```

---

## 1. Python Lists vs. NumPy `ndarray`

Standard Python lists store **pointers** to objects scattered in memory. A NumPy array stores raw, unboxed data in **contiguous memory blocks**.

```
    PYTHON LIST OF INTEGERS (Pointers to PyObject wrappers):
    ┌───────┐   ┌───────┐   ┌───────┐
    │ Ptr 0 │──►│ Int 1 │   │ Ptr 1 │──►│ Int 2 │ ... (Non-contiguous memory)
    └───────┘   └───────┘   └───────┘

    NUMPY NDARRAY (Contiguous Memory Buffer):
    ┌───────┬───────┬───────┬───────┐
    │   1   │   2   │   3   │   4   │  (Pure C-style contiguous buffer of int64)
    └───────┴───────┴───────┴───────┘
```

### Performance Comparison Benchmark

```python
import numpy as np
import time

# Create a list and array of 10 million elements
size = 10_000_000
python_list = list(range(size))
numpy_array = np.arange(size)

# Python List multiplication (element-wise)
start = time.time()
python_result = [x * 2 for x in python_list]
py_time = time.time() - start

# NumPy Array multiplication (vectorized)
start = time.time()
numpy_result = numpy_array * 2
np_time = time.time() - start

print(f"Python List Time: {py_time:.4f} seconds")
print(f"NumPy Array Time: {np_time:.4f} seconds")
print(f"Speedup: {py_time / np_time:.1f}x faster")
# Output: NumPy is typically 30x to 100x faster!
```

---

## 2. Array Creation & Attributes

### Creating Arrays

```python
import numpy as np

# 1. From Python Lists
a1 = np.array([1, 2, 3, 4, 5])                  # 1D Array
a2 = np.array([[1.0, 2.5, 3.0], [4.0, 5.5, 6.0]]) # 2D Array (float)

# 2. Built-in Constructors
zeros = np.zeros((3, 4))             # 3x4 matrix of zeros (float64 default)
ones = np.ones((2, 3), dtype=int)    # 2x3 matrix of ones
full = np.full((2, 2), 7)            # 2x2 matrix filled with 7
identity = np.eye(3)                # 3x3 Identity matrix

# 3. Range & Sequences
seq = np.arange(0, 10, 2)           # array([0, 2, 4, 6, 8]) — start, stop, step
lines = np.linspace(0, 1, 5)        # array([0.  , 0.25, 0.5 , 0.75, 1.  ]) — 5 linear points

# 4. Random Sampling
rand_uniform = np.random.rand(3, 3) # Uniform distribution [0, 1)
rand_normal  = np.random.randn(3, 3)# Standard normal distribution (mean=0, std=1)
rand_ints    = np.random.randint(1, 100, size=(4, 4)) # Random integers
```

---

### Array Attributes

```python
arr = np.array([[1, 2, 3], [4, 5, 6]], dtype=np.int32)

print("Shape:", arr.shape)       # Output: (2, 3) -> 2 rows, 3 columns
print("Dimensions:", arr.ndim)   # Output: 2
print("Data Type:", arr.dtype)   # Output: int32
print("Total Elements:", arr.size) # Output: 6
print("Item Size (bytes):", arr.itemsize) # Output: 4 bytes (32-bit int)
print("Total Bytes:", arr.nbytes) # Output: 24 bytes (6 * 4)
```

---

## 3. Indexing, Slicing & Memory Views

### Slicing & Views vs. Copies

> [!IMPORTANT]
> NumPy slicing creates a **VIEW**, not a copy! Modifying a slice modifies the original array unless `.copy()` is explicitly called.

```python
arr = np.array([10, 20, 30, 40, 50])

# Slice array
slice_view = arr[1:4]  # array([20, 30, 40])
slice_view[0] = 999     # Modify view element

print(arr)  # Output: [ 10, 999,  30,  40,  50] — Original array modified!

# To create an independent copy:
arr_copy = arr[1:4].copy()
arr_copy[0] = 777
print(arr[1])  # Output: 999 (Unchanged)
```

---

### Multi-Dimensional Indexing

```python
grid = np.array([
    [10, 20, 30],
    [40, 50, 60],
    [70, 80, 90]
])

# Single Element: [row, col]
print(grid[1, 2])     # Output: 60 (row index 1, col index 2)

# Slicing: [row_start:row_end, col_start:col_end]
print(grid[0:2, 1:3]) # Rows 0..1, Cols 1..2 -> [[20, 30], [50, 60]]

# Extracting a whole column
print(grid[:, 1])     # Output: [20, 50, 80]
```

---

### Fancy Indexing & Boolean Masking

```python
arr = np.array([12, 45, 67, 89, 23, 56])

# 1. Fancy Indexing (passing an array of indices)
indices = [0, 3, 4]
print(arr[indices])   # Output: [12, 89, 23]

# 2. Boolean Masking (filtering by condition)
mask = arr > 40
print(mask)           # Output: [False,  True,  True,  True, False,  True]
print(arr[mask])      # Output: [45, 67, 89, 56]

# Multiple conditions (use & for AND, | for OR, ~ for NOT)
filtered = arr[(arr > 20) & (arr < 60)]  # Output: [45, 23, 56]
```

---

## 4. Vectorization & Universal Functions (Ufuncs)

**Vectorization** means replacing explicit Python `for` loops with compiled NumPy C-loops operating on entire arrays at once.

```python
# Element-wise Operations
x = np.array([1, 2, 3, 4])
y = np.array([10, 20, 30, 40])

print(x + y)         # array([11, 22, 33, 44])
print(x * y)         # array([ 10,  40,  90, 160])
print(x ** 2)        # array([ 1,  4,  9, 16])

# Mathematical Ufuncs
print(np.sin(x))     # Trigonometric sine element-wise
print(np.exp(x))     # Exponential e^x
print(np.log(x))     # Natural logarithm

# Statistical Aggregations
data = np.array([[1, 2, 3], [4, 5, 6]])
print(np.sum(data))          # Output: 21 (all elements)
print(np.sum(data, axis=0))  # Output: [5, 7, 9] (column-wise sum)
print(np.sum(data, axis=1))  # Output: [6, 15] (row-wise sum)
print(np.mean(data))         # Mean
print(np.std(data))          # Standard deviation
print(np.argmax(data))       # Index of maximum value
```

---

## 5. Broadcasting Rules

**Broadcasting** allows arithmetic operations between arrays of different shapes without making unneeded copies of data in memory.

```
    BROADCASTING EXAMPLE: (3, 3) + (1, 3)
    ┌───┬───┬───┐     ┌───┬───┬───┐     ┌───┬───┬───┐
    │ 1 │ 2 │ 3 │     │10 │20 │30 │     │11 │22 │33 │
    ├───┼───┼───┤  +  ├───┼───┼───┤  =  ├───┼───┼───┤
    │ 4 │ 5 │ 6 │     │10 │20 │30 │     │14 │25 │36 │
    ├───┼───┼───┤     ├───┼───┼───┤     ├───┼───┼───┤
    │ 7 │ 8 │ 9 │     │10 │20 │30 │     │17 │28 │39 │
    └───┴───┴───┘     └───┴───┴───┘     └───┴───┴───┘
```

### The 2 Rules of Broadcasting

When operating on two arrays, NumPy compares their shapes element-wise from **right to left**:
1. The dimensions are **equal**, OR
2. One of the dimensions is **1**.

If neither condition is met, NumPy raises `ValueError: operands could not be broadcast together`.

```python
A = np.ones((3, 3))    # Shape (3, 3)
B = np.array([10, 20, 30]) # Shape (3,) -> treated as (1, 3)

result = A + B         # Valid broadcasting! Output shape: (3, 3)

# Reshaping for broadcasting along columns
col_vec = np.array([[10], [20], [30]]) # Shape (3, 1)
print(A + col_vec)     # Broadcasts across columns!
```

---

## 6. Linear Algebra & Reshaping

### Reshaping & Transposing

```python
arr = np.arange(12) # [0, 1, 2, ..., 11]

# Reshape into 3x4 matrix
matrix = arr.reshape(3, 4)
print(matrix.shape)  # (3, 4)

# Transpose (swap rows and columns)
transposed = matrix.T
print(transposed.shape) # (4, 3)

# Flatten back to 1D
flat = matrix.flatten() # Returns a copy
ravel = matrix.ravel()  # Returns a view if possible
```

---

### Matrix Operations (`np.linalg`)

```python
A = np.array([[1, 2], [3, 4]])
B = np.array([[5, 6], [7, 8]])

# Element-wise multiplication
print(A * B)

# Matrix Multiplication (Dot Product)
print(np.dot(A, B))    # Method 1
print(A @ B)           # Method 2 (Python 3.5+ @ operator)

# Inverse & Determinant
A_inv = np.linalg.inv(A)
det_A = np.linalg.det(A)
print("Inverse:\n", A_inv)
print("Determinant:", det_A)

# Solving Linear Equations (Ax = b)
# 1x + 2y = 5
# 3x + 4y = 11
b = np.array([5, 11])
x = np.linalg.solve(A, b)
print("Solution (x, y):", x)  # Output: [1., 2.]
```

---

## 📝 NumPy Cheat Sheet & Summary

| Function | Description |
| :--- | :--- |
| `np.array(list)` | Create array from list |
| `np.zeros(shape)` / `np.ones(shape)` | Initialize array of 0s or 1s |
| `np.arange(start, stop, step)` | Range of values |
| `np.linspace(start, stop, num)` | Evenly spaced numbers |
| `arr.reshape(r, c)` | Change dimensions |
| `arr[arr > val]` | Boolean filter / mask |
| `A @ B` or `np.dot(A, B)` | Matrix multiplication |
| `np.sum(arr, axis=0)` | Sum along columns (axis 0) or rows (axis 1) |
