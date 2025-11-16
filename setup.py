"""
Configuration du package Chaos Engine.
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="chaos-engine",
    version="0.1.0",
    author="Chaos Engineering Team",
    description="Solution de chaos engineering multi-providers",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/chaos-engine",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Testing",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.9",
    install_requires=[
        "pydantic>=2.0.0",
        "python-dotenv>=1.0.0",
    ],
    extras_require={
        "aws": ["boto3>=1.28.0"],
        "azure": ["azure-identity>=1.15.0", "azure-mgmt-compute>=30.0.0"],
        "gcp": ["google-cloud-compute>=1.14.0"],
        "digitalocean": ["digitalocean>=1.17.0"],
        "outscale": ["osc-sdk-python>=1.0.0"],
        "kubernetes": ["kubernetes>=28.0.0"],
        "vmware": ["pyvmomi>=8.0.0"],
        "hyperv": ["pywinrm>=0.4.3"],
        "api": ["fastapi>=0.104.0", "uvicorn[standard]>=0.24.0"],
        "gui": ["streamlit>=1.28.0"],
        "all": [
            "boto3>=1.28.0",
            "azure-identity>=1.15.0",
            "azure-mgmt-compute>=30.0.0",
            "google-cloud-compute>=1.14.0",
            "digitalocean>=1.17.0",
            "osc-sdk-python>=1.0.0",
            "kubernetes>=28.0.0",
            "pyvmomi>=8.0.0",
            "pywinrm>=0.4.3",
            "fastapi>=0.104.0",
            "uvicorn[standard]>=0.24.0",
            "streamlit>=1.28.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "chaos-engine=chaos_engine.cli:cli_main",
        ],
    },
)

