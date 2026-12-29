# 🗃️ DaGet

Simple utility to download datasets from data respositories.

The goal of this project is to explore machine readable metadata and learn more about writing python packages.

⚠️ __script is in early development and needs testing__ ⚠️ 

## Installation

![PyPI](https://img.shields.io/pypi/v/daget)

to install daget using pip: 

```
pip install daget
```

## Usage

Download dataset via DOI or landing page url:

`daget https://doi.org/10.5878/10.5878/z8wq-5q93 ./destination`

or short form doi:

`daget 10.5878/10.5878/z8wq-5q93 ./destination`

### Reusing a download directory

Run the same command again to download missing files. DaGet skips a file if
its relative path and known byte count match. Equal sizes do not guarantee
identical contents. Use a dedicated directory for each dataset.

If an existing file has a different size or the repository reports no size,
DaGet stops and keeps the file. Use `--overwrite` to download all files again
and replace matching paths after each successful transfer. Files unrelated to
the dataset are left alone. When a byte count is available, the downloaded
size must match before a file is put in place. On non-Windows systems, the
default mode requires a filesystem that supports hard links.
Use `--list-only` to list without downloading.

### Example
```text
$ daget 10.7910/DVN/LFH4H8 ./test
destination:   /home/user/test
landing page:  https://dataverse.harvard.edu/dataset.xhtml?persistentId=doi:10.7910/DVN/LFH4H8
 355.4KiB  Annex.pdf
 115.6KiB  List of items for measuring conceptions of democracy.csv
 81.1KiB  List of items for measuring conceptions of democracy.xlsx
 11.5KiB  Script - Part 1 Conceptions of democracy.R
 3.0KiB  Script - Part 2 Analyze items used to measure conceptions of democracy.R
 73.3KiB  Spreadsheet - Conceptions of democracy 10-2021.csv
 64.9KiB  Spreadsheet - Conceptions of democracy 10-2021.xlsx
 704.8KiB  downloaded 
```

### Use in a python script

```python
import daget

# Returns the file list with a local 'path' and a 'skipped' flag per file.
# Pass overwrite=True to replace existing files.
files = daget.download("10.7910/DVN/LFH4H8", "./destination")

# only list the files, nothing is downloaded
files = daget.list_files("10.7910/DVN/LFH4H8")  # [{'name', 'url', 'size'}, ...]
```

## Supported data respositories with file metadata
* schema.org/Dataset
  * https://dataverse.harvard.edu
  * https://dataverse.no
  * https://researchdata.se/catalogue
* figshare
  * https://su.figshare.com
  * https://figshare.scilifelab.se
* zenodo 
  * https://zenodo.org

## Alternatives

* [datahugger](https://github.com/J535D165/datahugger/) - wider repository suport

## Improve the script

Adding suport for additional repositories requires test cases and investigation arround how to get file metadata from the landing page.

Please help by testing and reporting [issues](https://github.com/borsna/daget/issues)

## Development

* Check out this repository and open a terminal in this directory
* Install dependecies: `pip install pyproject.toml`
* Run the module without installing it: `python3 -m daget`

## TODO

- [ ] Add error handling
- [x] Skip existing files with matching sizes
- [ ] Improve documentation
- [x] Package script for pip
