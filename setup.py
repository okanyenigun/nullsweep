from setuptools import setup, find_packages


with open("Readme.md", "r") as f:
    long_description = f.read()


PANDAS_DEPS = ['pandas==2.2.2']
POLARS_DEPS = ['polars==1.23.0', 'pyarrow==19.0.1']
DASK_DEPS = [
    'dask==2025.4.1',
    'fsspec==2025.3.2',
    'locket==1.0.0',
    'partd==1.4.2',
    'pyyaml==6.0.2',
    'toolz==1.0.0',
    'jinja2==3.1.6',
    'dask-ml==2025.1.0',
]
SPARK_DEPS = ['pyspark>=3.5.0']
ML_DEPS = ['scikit-learn==1.6.1']
STATS_DEPS = ['statsmodels==0.14.2']
VIZ_DEPS = [
    'matplotlib',
    'seaborn==0.13.2',
    'missingno==0.5.2',
    'upsetplot==0.9.0',
    'wordcloud==1.9.4',
]
ALL_DEPS = sorted(set(POLARS_DEPS + DASK_DEPS + SPARK_DEPS + ML_DEPS + STATS_DEPS + VIZ_DEPS))


setup(
    name="nullsweep",
    version="0.6.0",
    description="A comprehensive Python package for managing and analyzing missing data in pandas DataFrames, starting with detection and expanding to complete handling.",
    packages=find_packages(),
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/okanyenigun/nullsweep",
    author="Okan Yenigün",
    author_email="okanyenigun@gmail.com",
    license="MIT",
    classifiers=[
    'Development Status :: 3 - Alpha',  
    'Intended Audience :: Developers',
    'Intended Audience :: Science/Research',
    'Topic :: Software Development :: Libraries :: Python Modules',
    'Topic :: Scientific/Engineering :: Mathematics',
    'License :: OSI Approved :: MIT License', 
    'Programming Language :: Python :: 3',
    'Programming Language :: Python :: 3.7',
    'Programming Language :: Python :: 3.8',
    'Programming Language :: Python :: 3.9',
    'Programming Language :: Python :: 3.10',
    'Programming Language :: Python :: 3.11',
    'Operating System :: OS Independent'
    ],
    install_requires=PANDAS_DEPS,
    extras_require={
        'polars': POLARS_DEPS,
        'dask': DASK_DEPS,
        'spark': SPARK_DEPS,
        'ml': ML_DEPS,
        'stats': STATS_DEPS,
        'viz': VIZ_DEPS,
        'all': ALL_DEPS,
        'dev': ['twine==5.1.1'],
        'test': ['pytest==8.2.2']
    },
    python_requires='>=3.7',
)
