from setuptools import setup, find_packages

setup(
    name="doc2md",
    version="1.0.0",
    packages=find_packages(),
    entry_points={"console_scripts": ["doc2md=doc2md.cli:main"]},
)
