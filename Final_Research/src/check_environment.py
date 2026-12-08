"""Check project dependencies without changing research outputs."""
import sys

from runtime_setup import configure_runtime

configure_runtime()

import numpy
import pandas
import torch
import sklearn
import matplotlib
import docx
import reportlab
import pymupdf
import joblib

print("Python:", sys.executable)
print("NumPy:", numpy.__version__, numpy.__file__)
print("Dependency check passed.")
